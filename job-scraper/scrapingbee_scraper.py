#!/usr/bin/env python3
"""
Simple Job Post Scraper using ScrapingBee API
This script demonstrates how to scrape job postings from various job sites using ScrapingBee.
"""

import os
import json
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse
from dataclasses import dataclass, asdict
from scrapingbee import ScrapingBeeClient
from bs4 import BeautifulSoup
from loguru import logger


@dataclass
class JobPost:
    """Data class to represent a job posting"""
    title: str
    company: str
    location: str
    description: str
    url: str
    salary: Optional[str] = None
    job_type: Optional[str] = None
    posted_date: Optional[str] = None


class ScrapingBeeJobScraper:
    """Job scraper using ScrapingBee API"""

    def __init__(self, api_key: str):
        """
        Initialize the scraper with ScrapingBee API key

        Args:
            api_key: ScrapingBee API key
        """
        self.client = ScrapingBeeClient(api_key=api_key)
        self.session_data = []

    def scrape_url(self, url: str, render_js: bool = False) -> Optional[str]:
        """
        Scrape a single URL using ScrapingBee

        Args:
            url: URL to scrape
            render_js: Whether to render JavaScript (useful for SPA sites)

        Returns:
            HTML content as string or None if failed
        """
        try:
            logger.info(f"Scraping URL: {url}")

            # ScrapingBee parameters
            params = {
                'render_js': render_js,
                'premium_proxy': False,  # Set to True for premium proxies
                'country_code': 'us',   # Set country for proxy
            }

            response = self.client.get(url, params=params)

            if response.status_code == 200:
                logger.success(f"Successfully scraped {url}")
                return response.content.decode('utf-8')
            else:
                logger.error(
                    f"Failed to scrape {url}. Status code: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            return None

    def parse_job_postings(self, html: str, base_url: str) -> List[JobPost]:
        """
        Parse job postings from HTML content
        This is a basic implementation - you'll need to customize based on target site

        Args:
            html: HTML content to parse
            base_url: Base URL for resolving relative links

        Returns:
            List of JobPost objects
        """
        soup = BeautifulSoup(html, 'html.parser')
        jobs = []

        # Check if this is Google Jobs
        if 'google.com' in base_url or 'jobs.google.com' in base_url:
            return self.parse_google_jobs(html, base_url)

        # Generic selectors - customize these based on target site
        job_elements = soup.find_all(['div', 'article', 'li'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['job', 'posting', 'listing', 'position']
        ))

        for element in job_elements:
            try:
                # Extract job title
                title_elem = element.find(['h1', 'h2', 'h3', 'a'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['title', 'job-title', 'position']
                ))
                title = title_elem.get_text(
                    strip=True) if title_elem else "N/A"

                # Extract company name
                company_elem = element.find(['span', 'div', 'p'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['company', 'employer', 'organization']
                ))
                company = company_elem.get_text(
                    strip=True) if company_elem else "N/A"

                # Extract location
                location_elem = element.find(['span', 'div', 'p'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['location', 'city', 'address']
                ))
                location = location_elem.get_text(
                    strip=True) if location_elem else "N/A"

                # Extract description
                desc_elem = element.find(['p', 'div'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['description', 'summary', 'details']
                ))
                description = desc_elem.get_text(
                    strip=True) if desc_elem else "N/A"

                # Extract job URL
                link_elem = element.find('a', href=True)
                job_url = urljoin(
                    base_url, link_elem['href']) if link_elem else base_url

                # Extract salary if available
                salary_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['salary', 'wage', 'pay', 'compensation']
                ))
                salary = salary_elem.get_text(
                    strip=True) if salary_elem else None

                # Extract job type if available
                type_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['type', 'employment', 'schedule']
                ))
                job_type = type_elem.get_text(
                    strip=True) if type_elem else None

                # Create job post object
                job = JobPost(
                    title=title,
                    company=company,
                    location=location,
                    description=description,
                    url=job_url,
                    salary=salary,
                    job_type=job_type
                )

                jobs.append(job)

            except Exception as e:
                logger.warning(f"Error parsing job element: {str(e)}")
                continue

        logger.info(f"Parsed {len(jobs)} job postings")
        return jobs

    def parse_google_jobs(self, html: str, base_url: str) -> List[JobPost]:
        """
        Parse Google Jobs search results

        Args:
            html: HTML content from Google Jobs
            base_url: Base URL for resolving relative links

        Returns:
            List of JobPost objects
        """
        soup = BeautifulSoup(html, 'html.parser')
        jobs = []

        # Google Jobs specific selectors
        # Try multiple selectors as Google frequently changes their structure
        job_selectors = [
            'div[data-ved]',  # Google's data-ved attribute
            'div[jscontroller]',  # Google's JS controller
            'div[role="listitem"]',  # List items
            'div[data-hveid]',  # Google's data-hveid
            'div[data-entityid]',  # Google's data-entityid
            'div[data-jid]',  # Google's job ID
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
            job_elements = soup.find_all('div', class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['job', 'result', 'listing', 'card']
            ))

        for element in job_elements:
            try:
                # Extract job title - Google Jobs titles are usually in h3 or h2
                title_elem = element.find(['h1', 'h2', 'h3', 'h4'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['title', 'job-title', 'position', 'heading']
                )) or element.find('a', class_=lambda x: x and 'title' in x.lower())

                if not title_elem:
                    # Try to find any heading or link with job-like text
                    title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'])

                title = title_elem.get_text(
                    strip=True) if title_elem else "N/A"

                # Extract company name
                company_elem = element.find(['span', 'div', 'p'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['company', 'employer', 'organization', 'name']
                ))

                if not company_elem:
                    # Try to find company in text patterns
                    text = element.get_text()
                    if ' at ' in text:
                        company = text.split(' at ')[1].split('\n')[0].strip()
                    else:
                        company = "N/A"
                else:
                    company = company_elem.get_text(strip=True)

                # Extract location
                location_elem = element.find(['span', 'div', 'p'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['location', 'city', 'address', 'place']
                ))

                if not location_elem:
                    # Try to find location patterns in text
                    text = element.get_text()
                    import re
                    location_match = re.search(
                        r'([A-Z][a-z]+(?:,\s*[A-Z]{2})?)', text)
                    location = location_match.group(
                        1) if location_match else "N/A"
                else:
                    location = location_elem.get_text(strip=True)

                # Extract description
                desc_elem = element.find(['p', 'div', 'span'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['description', 'summary', 'details', 'snippet']
                ))

                if not desc_elem:
                    # Get first paragraph or div with substantial text
                    desc_elem = element.find(
                        ['p', 'div'], string=lambda x: x and len(x.strip()) > 50)

                description = desc_elem.get_text(
                    strip=True) if desc_elem else "N/A"

                # Extract job URL
                link_elem = element.find('a', href=True)
                if link_elem:
                    job_url = urljoin(base_url, link_elem['href'])
                else:
                    job_url = base_url

                # Extract salary if available
                salary_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['salary', 'wage', 'pay', 'compensation']
                ))

                if not salary_elem:
                    # Try to find salary patterns in text
                    text = element.get_text()
                    import re
                    salary_match = re.search(
                        r'\$[\d,]+(?:\.\d{2})?(?:\s*-\s*\$[\d,]+(?:\.\d{2})?)?', text)
                    salary = salary_match.group(0) if salary_match else None
                else:
                    salary = salary_elem.get_text(strip=True)

                # Extract job type if available
                type_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['type', 'employment', 'schedule', 'time']
                ))
                job_type = type_elem.get_text(
                    strip=True) if type_elem else None

                # Only add if we have meaningful data
                if title != "N/A" and len(title) > 3:
                    job = JobPost(
                        title=title,
                        company=company,
                        location=location,
                        description=description,
                        url=job_url,
                        salary=salary,
                        job_type=job_type
                    )

                    jobs.append(job)

            except Exception as e:
                logger.warning(f"Error parsing Google Jobs element: {str(e)}")
                continue

        logger.info(f"Parsed {len(jobs)} Google Jobs postings")
        return jobs

    def scrape_job_site(self, url: str, render_js: bool = False) -> List[JobPost]:
        """
        Scrape job postings from a specific job site

        Args:
            url: URL of the job site to scrape
            render_js: Whether to render JavaScript

        Returns:
            List of JobPost objects
        """
        html = self.scrape_url(url, render_js)
        if not html:
            return []

        jobs = self.parse_job_postings(html, url)
        self.session_data.extend(jobs)
        return jobs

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
            filename = f"jobs_scraped_{timestamp}.json"

        filepath = os.path.join(os.getcwd(), filename)

        # Convert JobPost objects to dictionaries
        jobs_data = [asdict(job) for job in self.session_data]

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(jobs_data, f, indent=2, ensure_ascii=False)

        logger.success(f"Saved {len(jobs_data)} jobs to {filepath}")
        return filepath

    def get_session_stats(self) -> Dict:
        """Get statistics about the current scraping session"""
        return {
            'total_jobs': len(self.session_data),
            'unique_companies': len(set(job.company for job in self.session_data)),
            'unique_locations': len(set(job.location for job in self.session_data))
        }


def main():
    """Example usage of the ScrapingBee job scraper"""

    # Initialize scraper with API key
    API_KEY = "08LW1EW0RFZTJA7KO46X8F0V8YEWD8V0BBMLEAVPILRZJW067ECYLH55RZ4OY3VF155F5MK3NOOFBOFE"
    scraper = ScrapingBeeJobScraper(API_KEY)

    # Example job sites to scrape (customize these URLs)
    job_sites = [
        # "https://jobs.github.com/",
        # "https://stackoverflow.com/jobs",
        # "https://www.indeed.com/q-python-jobs.html",
        "https://www.google.com/search?q=python+developer+jobs&ibp=htl;jobs",
        "https://www.google.com/search?q=software+engineer+jobs&ibp=htl;jobs",
        "https://www.google.com/search?q=data+scientist+jobs&ibp=htl;jobs",
    ]

    logger.info("Starting job scraping session...")

    for site_url in job_sites:
        try:
            logger.info(f"Scraping {site_url}")
            jobs = scraper.scrape_job_site(site_url, render_js=True)

            if jobs:
                logger.success(f"Found {len(jobs)} jobs from {site_url}")
            else:
                logger.warning(f"No jobs found from {site_url}")

            # Add delay between requests to be respectful
            time.sleep(2)

        except Exception as e:
            logger.error(f"Error scraping {site_url}: {str(e)}")
            continue

    # Save results
    output_file = scraper.save_to_json()

    # Display session statistics
    stats = scraper.get_session_stats()
    logger.info(f"Session completed. Stats: {stats}")

    print(f"\nScraping completed! Results saved to: {output_file}")
    print(f"Total jobs found: {stats['total_jobs']}")
    print(f"Unique companies: {stats['unique_companies']}")
    print(f"Unique locations: {stats['unique_locations']}")


if __name__ == "__main__":
    main()
