#!/usr/bin/env python3
"""
Startup Job Scraper - Scrapes job postings from startup companies
This script scrapes job postings from curated startup companies using multiple techniques
to avoid captcha and Cloudflare protection.
"""

import os
import json
import time
import random
import requests
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse, quote
from dataclasses import dataclass, asdict
from bs4 import BeautifulSoup
from loguru import logger
import re
from fake_useragent import UserAgent


@dataclass
class StartupJobPost:
    """Data class to represent a startup job posting"""
    title: str
    company: str
    location: str
    description: str
    url: str
    salary: Optional[str] = None
    job_type: Optional[str] = None
    posted_date: Optional[str] = None
    source: Optional[str] = None
    startup_stage: Optional[str] = None  # Series A, B, C, etc.
    funding_amount: Optional[str] = None


class StartupJobScraper:
    """Job scraper specifically designed for startup companies"""

    def __init__(self, use_proxy: bool = False, proxy_list: List[str] = None):
        """
        Initialize the startup scraper

        Args:
            use_proxy: Whether to use proxy rotation
            proxy_list: List of proxy servers to use
        """
        self.use_proxy = use_proxy
        self.proxy_list = proxy_list or []
        self.current_proxy_index = 0
        self.session_data = []
        self.ua = UserAgent()

        # Curated list of 20 startups with their careers pages
        self.startup_companies = [
            {
                "name": "OpenAI",
                "careers_url": "https://openai.com/careers/",
                "job_board_url": "https://openai.com/careers/",
                "stage": "Series C",
                "funding": "$10B+",
                "industry": "AI"
            },
            {
                "name": "Anthropic",
                "careers_url": "https://www.anthropic.com/careers",
                "job_board_url": "https://www.anthropic.com/careers",
                "stage": "Series C",
                "funding": "$4B+",
                "industry": "AI"
            },
            {
                "name": "Stripe",
                "careers_url": "https://stripe.com/jobs",
                "job_board_url": "https://stripe.com/jobs",
                "stage": "Series H",
                "funding": "$9B+",
                "industry": "Fintech"
            },
            {
                "name": "Notion",
                "careers_url": "https://www.notion.so/careers",
                "job_board_url": "https://www.notion.so/careers",
                "stage": "Series C",
                "funding": "$10B+",
                "industry": "Productivity"
            },
            {
                "name": "Figma",
                "careers_url": "https://www.figma.com/careers/",
                "job_board_url": "https://www.figma.com/careers/",
                "stage": "Acquired",
                "funding": "$20B",
                "industry": "Design"
            },
            {
                "name": "Linear",
                "careers_url": "https://linear.app/careers",
                "job_board_url": "https://linear.app/careers",
                "stage": "Series B",
                "funding": "$35M+",
                "industry": "Productivity"
            },
            {
                "name": "Vercel",
                "careers_url": "https://vercel.com/careers",
                "job_board_url": "https://vercel.com/careers",
                "stage": "Series C",
                "funding": "$250M+",
                "industry": "Developer Tools"
            },
            {
                "name": "Supabase",
                "careers_url": "https://supabase.com/careers",
                "job_board_url": "https://supabase.com/careers",
                "stage": "Series B",
                "funding": "$116M+",
                "industry": "Developer Tools"
            },
            {
                "name": "PlanetScale",
                "careers_url": "https://planetscale.com/careers",
                "job_board_url": "https://planetscale.com/careers",
                "stage": "Series C",
                "funding": "$118M+",
                "industry": "Database"
            },
            {
                "name": "Railway",
                "careers_url": "https://railway.app/careers",
                "job_board_url": "https://railway.app/careers",
                "stage": "Series A",
                "funding": "$20M+",
                "industry": "Developer Tools"
            },
            {
                "name": "Render",
                "careers_url": "https://render.com/careers",
                "job_board_url": "https://render.com/careers",
                "stage": "Series B",
                "funding": "$100M+",
                "industry": "Cloud Infrastructure"
            },
            {
                "name": "Replit",
                "careers_url": "https://replit.com/careers",
                "job_board_url": "https://replit.com/careers",
                "stage": "Series B",
                "funding": "$100M+",
                "industry": "Developer Tools"
            },
            {
                "name": "GitHub",
                "careers_url": "https://github.com/careers",
                "job_board_url": "https://github.com/careers",
                "stage": "Acquired",
                "funding": "$7.5B",
                "industry": "Developer Tools"
            },
            {
                "name": "Discord",
                "careers_url": "https://discord.com/careers",
                "job_board_url": "https://discord.com/careers",
                "stage": "Series H",
                "funding": "$15B+",
                "industry": "Social"
            },
            {
                "name": "Zoom",
                "careers_url": "https://careers.zoom.us/",
                "job_board_url": "https://careers.zoom.us/",
                "stage": "Public",
                "funding": "IPO",
                "industry": "Communication"
            },
            {
                "name": "Slack",
                "careers_url": "https://slack.com/careers",
                "job_board_url": "https://slack.com/careers",
                "stage": "Acquired",
                "funding": "$27.7B",
                "industry": "Communication"
            },
            {
                "name": "Canva",
                "careers_url": "https://www.canva.com/careers/",
                "job_board_url": "https://www.canva.com/careers/",
                "stage": "Series C",
                "funding": "$40B+",
                "industry": "Design"
            },
            {
                "name": "Airtable",
                "careers_url": "https://airtable.com/careers",
                "job_board_url": "https://airtable.com/careers",
                "stage": "Series F",
                "funding": "$1.4B+",
                "industry": "Productivity"
            },
            {
                "name": "Loom",
                "careers_url": "https://www.loom.com/careers",
                "job_board_url": "https://www.loom.com/careers",
                "stage": "Series C",
                "funding": "$1.5B+",
                "industry": "Video"
            },
            {
                "name": "Webflow",
                "careers_url": "https://webflow.com/careers",
                "job_board_url": "https://webflow.com/careers",
                "stage": "Series C",
                "funding": "$4B+",
                "industry": "Web Development"
            }
        ]

    def get_random_headers(self) -> Dict[str, str]:
        """Get random headers to avoid detection"""
        return {
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }

    def get_proxy(self) -> Optional[Dict[str, str]]:
        """Get next proxy from the list"""
        if not self.use_proxy or not self.proxy_list:
            return None

        proxy = self.proxy_list[self.current_proxy_index]
        self.current_proxy_index = (
            self.current_proxy_index + 1) % len(self.proxy_list)

        return {
            'http': proxy,
            'https': proxy
        }

    def scrape_url(self, url: str, max_retries: int = 3) -> Optional[str]:
        """
        Scrape a URL with anti-detection measures

        Args:
            url: URL to scrape
            max_retries: Maximum number of retry attempts

        Returns:
            HTML content as string or None if failed
        """
        for attempt in range(max_retries):
            try:
                logger.info(
                    f"Scraping URL: {url} (attempt {attempt + 1}/{max_retries})")

                # Random delay between requests
                time.sleep(random.uniform(1, 3))

                headers = self.get_random_headers()
                proxies = self.get_proxy()

                session = requests.Session()

                # Add some randomness to requests
                response = session.get(
                    url,
                    headers=headers,
                    proxies=proxies,
                    timeout=30,
                    allow_redirects=True
                )

                if response.status_code == 200:
                    logger.success(f"Successfully scraped {url}")
                    return response.text
                elif response.status_code == 403:
                    logger.warning(
                        f"403 Forbidden for {url} - trying different approach")
                    # Try with different user agent
                    headers['User-Agent'] = self.ua.random
                    continue
                elif response.status_code == 429:
                    logger.warning(f"Rate limited for {url} - waiting longer")
                    time.sleep(random.uniform(5, 10))
                    continue
                else:
                    logger.error(
                        f"Failed to scrape {url}. Status code: {response.status_code}")

            except requests.exceptions.RequestException as e:
                logger.warning(
                    f"Request error for {url} (attempt {attempt + 1}): {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(random.uniform(2, 5))
                    continue

        logger.error(f"Failed to scrape {url} after {max_retries} attempts")
        return None

    def parse_startup_jobs(self, html: str, company_info: Dict) -> List[StartupJobPost]:
        """
        Parse job postings from startup company pages

        Args:
            html: HTML content to parse
            company_info: Company information dictionary

        Returns:
            List of StartupJobPost objects
        """
        soup = BeautifulSoup(html, 'html.parser')
        jobs = []

        # Common job listing selectors for startup career pages
        job_selectors = [
            'div[class*="job"]',
            'div[class*="position"]',
            'div[class*="opening"]',
            'div[class*="role"]',
            'div[class*="career"]',
            'article[class*="job"]',
            'li[class*="job"]',
            'div[class*="listing"]',
            'div[class*="posting"]',
            'div[data-job]',
            'div[data-position]',
            'div[data-role]'
        ]

        job_elements = []
        for selector in job_selectors:
            elements = soup.select(selector)
            if elements:
                job_elements = elements
                logger.info(
                    f"Found {len(elements)} job elements using selector: {selector}")
                break

        # If no specific selectors work, try generic approach
        if not job_elements:
            # Look for elements containing job-related keywords
            job_elements = soup.find_all(['div', 'article', 'li'],
                                         string=lambda text: text and any(
                keyword in text.lower() for keyword in
                ['engineer', 'developer', 'designer',
                 'manager', 'analyst', 'scientist']
            ))

        # Also try to find job links
        job_links = soup.find_all('a', href=lambda href: href and any(
            keyword in href.lower() for keyword in ['job', 'position', 'role', 'career', 'opening']
        ))

        for element in job_elements + job_links:
            try:
                job = self._extract_job_from_element(element, company_info)
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.warning(f"Error extracting job from element: {str(e)}")
                continue

        # Remove duplicates based on title and company
        unique_jobs = []
        seen_jobs = set()
        for job in jobs:
            job_key = (job.title.lower(), job.company.lower())
            if job_key not in seen_jobs:
                seen_jobs.add(job_key)
                unique_jobs.append(job)

        logger.info(
            f"Parsed {len(unique_jobs)} unique jobs from {company_info['name']}")
        return unique_jobs

    def _extract_job_from_element(self, element, company_info: Dict) -> Optional[StartupJobPost]:
        """
        Extract job information from a single HTML element

        Args:
            element: BeautifulSoup element containing job information
            company_info: Company information dictionary

        Returns:
            StartupJobPost object or None if extraction fails
        """
        try:
            # Extract job title
            title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['title', 'job-title', 'position', 'role', 'heading']
            ))

            if not title_elem:
                title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'])

            title = title_elem.get_text(strip=True) if title_elem else "N/A"

            # Skip if title is too generic or short
            if title == "N/A" or len(title) < 5:
                return None

            # Filter out non-job titles
            non_job_keywords = [
                'claude', 'engineering', 'product managers', 'developers', 'designers',
                'anime club', 'art club', 'book club', 'basketball', 'chess club',
                'esports club', 'volleyball', 'theatre', 'pride', 'women in tech',
                'sign up', 'stay in the know', 'filter job', 'learn more', 'how it started',
                'how it\'s going', 'we\'d love to have you', 'developer api', 'discord hq'
            ]

            if any(keyword in title.lower() for keyword in non_job_keywords):
                return None

            # Extract location
            location_elem = element.find(['span', 'div', 'p'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['location', 'city', 'address', 'place', 'remote']
            ))

            if not location_elem:
                # Try to find location patterns in text
                text = element.get_text()
                location_match = re.search(
                    r'(Remote|San Francisco|New York|London|Berlin|Amsterdam|Singapore|Toronto|Austin|Seattle|Boston|Los Angeles|Chicago|Denver|Portland|Miami|Atlanta|Dallas|Phoenix|Detroit|Minneapolis|Salt Lake City|Nashville|Orlando|Las Vegas|Charlotte|Raleigh|Richmond|Norfolk|Virginia Beach|Tampa|Jacksonville|Tallahassee|Gainesville|Orlando|Miami|Fort Lauderdale|West Palm Beach|Naples|Sarasota|Clearwater|St. Petersburg|Tampa|Orlando|Jacksonville|Tallahassee|Gainesville|Miami|Fort Lauderdale|West Palm Beach|Naples|Sarasota|Clearwater|St. Petersburg)',
                    text, re.IGNORECASE
                )
                location = location_match.group(
                    1) if location_match else "Remote"
            else:
                location = location_elem.get_text(strip=True)

            # Extract description - try multiple approaches
            description = "N/A"

            # First try to find description elements
            desc_elem = element.find(['p', 'div', 'span'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['description', 'summary', 'details', 'snippet', 'about']
            ))

            if desc_elem:
                description = desc_elem.get_text(strip=True)
            else:
                # Get first paragraph or div with substantial text
                desc_elem = element.find(
                    ['p', 'div'], string=lambda x: x and len(x.strip()) > 50)
                if desc_elem:
                    description = desc_elem.get_text(strip=True)
                else:
                    # Try to extract meaningful text from the element
                    text_content = element.get_text(strip=True)
                    if len(text_content) > 100:
                        # Take first 200 characters as description
                        description = text_content[:200] + "..." if len(
                            text_content) > 200 else text_content

            # Extract job URL
            link_elem = element.find('a', href=True)
            if link_elem:
                job_url = urljoin(
                    company_info['careers_url'], link_elem['href'])

                # Filter out non-job URLs
                non_job_url_patterns = [
                    '/product/', '/engineers/', '/product-managers/', '/developers',
                    '/usecases/', '/docs/', '/customers/', '/company/', '/platform/',
                    '/careers/d3bc1ced', '/careers/roles', '/me/settings', '/dreamjobcta'
                ]

                if any(pattern in job_url.lower() for pattern in non_job_url_patterns):
                    return None
            else:
                job_url = company_info['careers_url']

            # Extract salary if available
            salary_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['salary', 'wage', 'pay', 'compensation', 'range']
            ))

            if not salary_elem:
                # Try to find salary patterns in text
                text = element.get_text()
                salary_match = re.search(
                    r'\$[\d,]+(?:\.\d{2})?(?:\s*-\s*\$[\d,]+(?:\.\d{2})?)?(?:\s*(?:k|K|thousand|million))?',
                    text
                )
                salary = salary_match.group(0) if salary_match else None
            else:
                salary = salary_elem.get_text(strip=True)

            # Extract job type if available
            type_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['type', 'employment', 'schedule', 'time', 'full-time', 'part-time']
            ))
            job_type = type_elem.get_text(strip=True) if type_elem else None

            # Extract posted date if available
            date_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['date', 'posted', 'time', 'created']
            ))
            posted_date = date_elem.get_text(strip=True) if date_elem else None

            return StartupJobPost(
                title=title,
                company=company_info['name'],
                location=location,
                description=description,
                url=job_url,
                salary=salary,
                job_type=job_type,
                posted_date=posted_date,
                source=company_info['name'],
                startup_stage=company_info['stage'],
                funding_amount=company_info['funding']
            )

        except Exception as e:
            logger.warning(f"Error extracting job from element: {str(e)}")
            return None

    def scrape_startup_jobs(self, company_info: Dict) -> List[StartupJobPost]:
        """
        Scrape jobs from a specific startup company

        Args:
            company_info: Company information dictionary

        Returns:
            List of StartupJobPost objects
        """
        logger.info(f"Scraping jobs from {company_info['name']}")

        # Try both careers URL and job board URL
        urls_to_try = [
            company_info['careers_url'],
            company_info.get('job_board_url', company_info['careers_url'])
        ]

        all_jobs = []

        for url in urls_to_try:
            if not url:
                continue

            html = self.scrape_url(url)
            if html:
                jobs = self.parse_startup_jobs(html, company_info)
                all_jobs.extend(jobs)

                # Add delay between requests
                time.sleep(random.uniform(2, 4))

        # Remove duplicates
        unique_jobs = []
        seen_jobs = set()
        for job in all_jobs:
            job_key = (job.title.lower(), job.company.lower())
            if job_key not in seen_jobs:
                seen_jobs.add(job_key)
                unique_jobs.append(job)

        self.session_data.extend(unique_jobs)
        logger.success(
            f"Found {len(unique_jobs)} jobs from {company_info['name']}")
        return unique_jobs

    def scrape_all_startups(self) -> List[StartupJobPost]:
        """
        Scrape jobs from all startup companies

        Returns:
            List of all StartupJobPost objects
        """
        logger.info(
            f"Starting to scrape jobs from {len(self.startup_companies)} startup companies")

        all_jobs = []

        for company_info in self.startup_companies:
            try:
                jobs = self.scrape_startup_jobs(company_info)
                all_jobs.extend(jobs)

                # Add delay between companies
                time.sleep(random.uniform(3, 6))

            except Exception as e:
                logger.error(
                    f"Error scraping {company_info['name']}: {str(e)}")
                continue

        logger.success(f"Scraping completed. Found {len(all_jobs)} total jobs")
        return all_jobs

    def save_to_json(self, filename: str = None) -> str:
        """
        Save scraped jobs to JSON file

        Args:
            filename: Output filename (optional)

        Returns:
            Path to saved file
        """
        if not filename:
            timestamp = int(time.time())
            filename = f"startup_jobs_scraped_{timestamp}.json"

        filepath = os.path.join(os.getcwd(), filename)

        # Convert StartupJobPost objects to dictionaries
        jobs_data = [asdict(job) for job in self.session_data]

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(jobs_data, f, indent=2, ensure_ascii=False)

        logger.success(f"Saved {len(jobs_data)} startup jobs to {filepath}")
        return filepath

    def get_session_stats(self) -> Dict:
        """Get statistics about the current scraping session"""
        if not self.session_data:
            return {
                'total_jobs': 0,
                'unique_companies': 0,
                'unique_locations': 0,
                'startup_stages': {},
                'industries': {}
            }

        stages = {}
        industries = {}

        for job in self.session_data:
            stage = job.startup_stage or 'Unknown'
            stages[stage] = stages.get(stage, 0) + 1

            # Map company to industry
            for company_info in self.startup_companies:
                if company_info['name'] == job.company:
                    industry = company_info['industry']
                    industries[industry] = industries.get(industry, 0) + 1
                    break

        return {
            'total_jobs': len(self.session_data),
            'unique_companies': len(set(job.company for job in self.session_data)),
            'unique_locations': len(set(job.location for job in self.session_data)),
            'startup_stages': stages,
            'industries': industries
        }

    def add_startup_company(self, name: str, careers_url: str, stage: str = "Unknown",
                            funding: str = "Unknown", industry: str = "Unknown"):
        """
        Add a new startup company to the list

        Args:
            name: Company name
            careers_url: Careers page URL
            stage: Startup stage (Series A, B, C, etc.)
            funding: Funding amount
            industry: Industry sector
        """
        new_company = {
            "name": name,
            "careers_url": careers_url,
            "job_board_url": careers_url,
            "stage": stage,
            "funding": funding,
            "industry": industry
        }

        self.startup_companies.append(new_company)
        logger.info(f"Added {name} to startup companies list")

    def clear_session(self):
        """Clear the current session data"""
        self.session_data = []
        logger.info("Session data cleared")


def main():
    """Example usage of the startup job scraper"""

    # Initialize scraper
    # Set to True if you have proxies
    scraper = StartupJobScraper(use_proxy=False)

    logger.info("Starting startup job scraping session...")

    try:
        # Scrape jobs from all startup companies
        all_jobs = scraper.scrape_all_startups()

        # Save results
        output_file = scraper.save_to_json()

        # Display session statistics
        stats = scraper.get_session_stats()
        logger.info(f"Session completed. Stats: {stats}")

        print(f"\nStartup job scraping completed!")
        print(f"Results saved to: {output_file}")
        print(f"Total jobs found: {stats['total_jobs']}")
        print(f"Unique companies: {stats['unique_companies']}")
        print(f"Unique locations: {stats['unique_locations']}")
        print(f"Jobs by startup stage: {stats['startup_stages']}")
        print(f"Jobs by industry: {stats['industries']}")

    except Exception as e:
        logger.error(f"Error in main scraping session: {str(e)}")


if __name__ == "__main__":
    main()
