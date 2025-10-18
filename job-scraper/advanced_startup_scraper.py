#!/usr/bin/env python3
"""
Advanced Startup Job Scraper with Anti-Captcha and Cloudflare Evasion
This script uses multiple techniques to avoid detection and bypass protection systems.
"""

import os
import json
import time
import random
import requests
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse
from dataclasses import dataclass, asdict
from bs4 import BeautifulSoup
from loguru import logger
import re
from fake_useragent import UserAgent
import cloudscraper
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


@dataclass
class AdvancedStartupJob:
    """Data class for advanced startup job postings"""
    title: str
    company: str
    location: str
    description: str
    url: str
    salary: Optional[str] = None
    job_type: Optional[str] = None
    posted_date: Optional[str] = None
    source: Optional[str] = None
    startup_stage: Optional[str] = None
    funding_amount: Optional[str] = None
    tech_stack: Optional[str] = None
    experience_level: Optional[str] = None


class AdvancedStartupScraper:
    """Advanced startup scraper with multiple evasion techniques"""

    def __init__(self, use_selenium: bool = False, headless: bool = True):
        """
        Initialize advanced scraper

        Args:
            use_selenium: Whether to use Selenium for JS-heavy sites
            headless: Whether to run browser in headless mode
        """
        self.use_selenium = use_selenium
        self.headless = headless
        self.session_data = []
        self.ua = UserAgent()
        self.cloudscraper = cloudscraper.create_scraper()

        # Startup companies list
        self.startups = [
            {"name": "OpenAI", "url": "https://openai.com/careers/",
                "stage": "Series C", "funding": "$10B+"},
            {"name": "Anthropic", "url": "https://www.anthropic.com/careers",
                "stage": "Series C", "funding": "$4B+"},
            {"name": "Stripe", "url": "https://stripe.com/jobs",
                "stage": "Series H", "funding": "$9B+"},
            {"name": "Notion", "url": "https://www.notion.so/careers",
                "stage": "Series C", "funding": "$10B+"},
            {"name": "Figma", "url": "https://www.figma.com/careers/",
                "stage": "Acquired", "funding": "$20B"},
            {"name": "Linear", "url": "https://linear.app/careers",
                "stage": "Series B", "funding": "$35M+"},
            {"name": "Vercel", "url": "https://vercel.com/careers",
                "stage": "Series C", "funding": "$250M+"},
            {"name": "Supabase", "url": "https://supabase.com/careers",
                "stage": "Series B", "funding": "$116M+"},
            {"name": "PlanetScale", "url": "https://planetscale.com/careers",
                "stage": "Series C", "funding": "$118M+"},
            {"name": "Railway", "url": "https://railway.app/careers",
                "stage": "Series A", "funding": "$20M+"},
            {"name": "Render", "url": "https://render.com/careers",
                "stage": "Series B", "funding": "$100M+"},
            {"name": "Replit", "url": "https://replit.com/careers",
                "stage": "Series B", "funding": "$100M+"},
            {"name": "GitHub", "url": "https://github.com/careers",
                "stage": "Acquired", "funding": "$7.5B"},
            {"name": "Discord", "url": "https://discord.com/careers",
                "stage": "Series H", "funding": "$15B+"},
            {"name": "Zoom", "url": "https://careers.zoom.us/",
                "stage": "Public", "funding": "IPO"},
            {"name": "Slack", "url": "https://slack.com/careers",
                "stage": "Acquired", "funding": "$27.7B"},
            {"name": "Canva", "url": "https://www.canva.com/careers/",
                "stage": "Series C", "funding": "$40B+"},
            {"name": "Airtable", "url": "https://airtable.com/careers",
                "stage": "Series F", "funding": "$1.4B+"},
            {"name": "Loom", "url": "https://www.loom.com/careers",
                "stage": "Series C", "funding": "$1.5B+"},
            {"name": "Webflow", "url": "https://webflow.com/careers",
                "stage": "Series C", "funding": "$4B+"}
        ]

        if self.use_selenium:
            self._setup_selenium()

    def _setup_selenium(self):
        """Setup Selenium WebDriver with anti-detection measures"""
        try:
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument("--headless")

            # Anti-detection measures
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument(
                "--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option(
                "excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option(
                'useAutomationExtension', False)
            chrome_options.add_argument("--user-agent=" + self.ua.random)

            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        except Exception as e:
            logger.error(f"Failed to setup Selenium: {str(e)}")
            self.use_selenium = False

    def get_advanced_headers(self) -> Dict[str, str]:
        """Get advanced headers with anti-detection measures"""
        return {
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'DNT': '1'
        }

    def scrape_with_cloudscraper(self, url: str) -> Optional[str]:
        """Scrape using cloudscraper to bypass Cloudflare"""
        try:
            logger.info(f"Scraping with cloudscraper: {url}")

            headers = self.get_advanced_headers()
            response = self.cloudscraper.get(url, headers=headers, timeout=30)

            if response.status_code == 200:
                logger.success(f"Cloudscraper success: {url}")
                return response.text
            else:
                logger.warning(
                    f"Cloudscraper failed: {url} - Status: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"Cloudscraper error for {url}: {str(e)}")
            return None

    def scrape_with_selenium(self, url: str) -> Optional[str]:
        """Scrape using Selenium for JS-heavy sites"""
        if not self.use_selenium:
            return None

        try:
            logger.info(f"Scraping with Selenium: {url}")

            self.driver.get(url)

            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            # Random delay to mimic human behavior
            time.sleep(random.uniform(2, 4))

            # Scroll to load dynamic content
            self.driver.execute_script(
                "window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(random.uniform(1, 2))

            html = self.driver.page_source
            logger.success(f"Selenium success: {url}")
            return html

        except Exception as e:
            logger.error(f"Selenium error for {url}: {str(e)}")
            return None

    def scrape_url(self, url: str) -> Optional[str]:
        """Scrape URL using multiple techniques"""

        # Try cloudscraper first
        html = self.scrape_with_cloudscraper(url)
        if html:
            return html

        # Try Selenium if cloudscraper fails
        if self.use_selenium:
            html = self.scrape_with_selenium(url)
            if html:
                return html

        # Fallback to regular requests
        try:
            logger.info(f"Fallback scraping: {url}")
            headers = self.get_advanced_headers()
            response = requests.get(url, headers=headers, timeout=30)

            if response.status_code == 200:
                return response.text
            else:
                logger.error(
                    f"Fallback failed: {url} - Status: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"Fallback error for {url}: {str(e)}")
            return None

    def parse_jobs(self, html: str, company_info: Dict) -> List[AdvancedStartupJob]:
        """Parse jobs from HTML with advanced selectors"""
        soup = BeautifulSoup(html, 'html.parser')
        jobs = []

        # Advanced job selectors
        selectors = [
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
            'div[data-role]',
            'a[href*="job"]',
            'a[href*="position"]',
            'a[href*="career"]'
        ]

        job_elements = []
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                job_elements = elements
                logger.info(
                    f"Found {len(elements)} elements with selector: {selector}")
                break

        for element in job_elements:
            try:
                job = self._extract_advanced_job(element, company_info)
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.warning(f"Error extracting job: {str(e)}")
                continue

        # Remove duplicates
        unique_jobs = []
        seen = set()
        for job in jobs:
            key = (job.title.lower(), job.company.lower())
            if key not in seen:
                seen.add(key)
                unique_jobs.append(job)

        logger.info(
            f"Parsed {len(unique_jobs)} unique jobs from {company_info['name']}")
        return unique_jobs

    def _extract_advanced_job(self, element, company_info: Dict) -> Optional[AdvancedStartupJob]:
        """Extract job with advanced parsing"""
        try:
            # Title extraction
            title_selectors = ['h1', 'h2', 'h3', 'h4', 'a']
            title = None

            for selector in title_selectors:
                title_elem = element.find(selector)
                if title_elem and title_elem.get_text(strip=True):
                    title = title_elem.get_text(strip=True)
                    break

            if not title or len(title) < 5:
                return None

            # Location extraction
            location = "Remote"  # Default for startups
            location_elem = element.find(['span', 'div', 'p'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['location', 'city', 'address', 'place', 'remote']
            ))

            if location_elem:
                location = location_elem.get_text(strip=True)
            else:
                # Extract from text
                text = element.get_text()
                location_match = re.search(
                    r'(Remote|San Francisco|New York|London|Berlin|Amsterdam|Singapore|Toronto|Austin|Seattle|Boston|Los Angeles|Chicago|Denver|Portland|Miami|Atlanta|Dallas|Phoenix|Detroit|Minneapolis|Salt Lake City|Nashville|Orlando|Las Vegas|Charlotte|Raleigh|Richmond|Norfolk|Virginia Beach|Tampa|Jacksonville|Tallahassee|Gainesville|Orlando|Miami|Fort Lauderdale|West Palm Beach|Naples|Sarasota|Clearwater|St. Petersburg)',
                    text, re.IGNORECASE
                )
                if location_match:
                    location = location_match.group(1)

            # Description extraction
            desc_elem = element.find(['p', 'div', 'span'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['description', 'summary', 'details', 'snippet', 'about']
            ))

            if not desc_elem:
                desc_elem = element.find(
                    ['p', 'div'], string=lambda x: x and len(x.strip()) > 50)

            description = desc_elem.get_text(
                strip=True) if desc_elem else "N/A"

            # URL extraction
            link_elem = element.find('a', href=True)
            job_url = urljoin(
                company_info['url'], link_elem['href']) if link_elem else company_info['url']

            # Salary extraction
            salary = None
            salary_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['salary', 'wage', 'pay', 'compensation', 'range']
            ))

            if salary_elem:
                salary = salary_elem.get_text(strip=True)
            else:
                text = element.get_text()
                salary_match = re.search(
                    r'\$[\d,]+(?:\.\d{2})?(?:\s*-\s*\$[\d,]+(?:\.\d{2})?)?(?:\s*(?:k|K|thousand|million))?',
                    text
                )
                if salary_match:
                    salary = salary_match.group(0)

            # Job type extraction
            job_type = None
            type_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['type', 'employment', 'schedule', 'time', 'full-time', 'part-time']
            ))
            if type_elem:
                job_type = type_elem.get_text(strip=True)

            # Tech stack extraction
            tech_stack = None
            tech_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['tech', 'stack', 'technologies', 'tools', 'skills']
            ))
            if tech_elem:
                tech_stack = tech_elem.get_text(strip=True)

            # Experience level extraction
            experience_level = None
            exp_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['experience', 'level', 'senior', 'junior', 'mid']
            ))
            if exp_elem:
                experience_level = exp_elem.get_text(strip=True)

            return AdvancedStartupJob(
                title=title,
                company=company_info['name'],
                location=location,
                description=description,
                url=job_url,
                salary=salary,
                job_type=job_type,
                source=company_info['name'],
                startup_stage=company_info['stage'],
                funding_amount=company_info['funding'],
                tech_stack=tech_stack,
                experience_level=experience_level
            )

        except Exception as e:
            logger.warning(f"Error extracting advanced job: {str(e)}")
            return None

    def scrape_startup(self, company_info: Dict) -> List[AdvancedStartupJob]:
        """Scrape jobs from a single startup"""
        logger.info(f"Scraping {company_info['name']}")

        html = self.scrape_url(company_info['url'])
        if not html:
            return []

        jobs = self.parse_jobs(html, company_info)
        self.session_data.extend(jobs)

        # Random delay between requests
        time.sleep(random.uniform(3, 6))

        return jobs

    def scrape_all_startups(self) -> List[AdvancedStartupJob]:
        """Scrape jobs from all startups"""
        logger.info(
            f"Starting advanced scraping of {len(self.startups)} startups")

        all_jobs = []

        for company_info in self.startups:
            try:
                jobs = self.scrape_startup(company_info)
                all_jobs.extend(jobs)

            except Exception as e:
                logger.error(
                    f"Error scraping {company_info['name']}: {str(e)}")
                continue

        logger.success(
            f"Advanced scraping completed. Found {len(all_jobs)} total jobs")
        return all_jobs

    def save_to_json(self, filename: str = None) -> str:
        """Save results to JSON file"""
        if not filename:
            timestamp = int(time.time())
            filename = f"advanced_startup_jobs_{timestamp}.json"

        filepath = os.path.join(os.getcwd(), filename)
        jobs_data = [asdict(job) for job in self.session_data]

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(jobs_data, f, indent=2, ensure_ascii=False)

        logger.success(f"Saved {len(jobs_data)} jobs to {filepath}")
        return filepath

    def get_stats(self) -> Dict:
        """Get scraping statistics"""
        if not self.session_data:
            return {'total_jobs': 0, 'unique_companies': 0}

        stages = {}
        for job in self.session_data:
            stage = job.startup_stage or 'Unknown'
            stages[stage] = stages.get(stage, 0) + 1

        return {
            'total_jobs': len(self.session_data),
            'unique_companies': len(set(job.company for job in self.session_data)),
            'unique_locations': len(set(job.location for job in self.session_data)),
            'startup_stages': stages
        }

    def close(self):
        """Clean up resources"""
        if self.use_selenium and hasattr(self, 'driver'):
            self.driver.quit()


def main():
    """Main function"""
    scraper = AdvancedStartupScraper(use_selenium=False, headless=True)

    try:
        logger.info("Starting advanced startup job scraping...")
        all_jobs = scraper.scrape_all_startups()

        output_file = scraper.save_to_json()
        stats = scraper.get_stats()

        print(f"\nAdvanced startup scraping completed!")
        print(f"Results saved to: {output_file}")
        print(f"Total jobs found: {stats['total_jobs']}")
        print(f"Unique companies: {stats['unique_companies']}")
        print(f"Unique locations: {stats['unique_locations']}")
        print(f"Jobs by startup stage: {stats['startup_stages']}")

    except Exception as e:
        logger.error(f"Error in main: {str(e)}")

    finally:
        scraper.close()


if __name__ == "__main__":
    main()
