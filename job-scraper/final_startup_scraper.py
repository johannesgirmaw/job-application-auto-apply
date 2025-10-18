#!/usr/bin/env python3
"""
Final Startup Job Scraper with 50 Companies and Optimized Data Extraction
This version focuses on companies with accessible careers pages and better data quality.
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


@dataclass
class FinalStartupJob:
    """Data class for final startup job postings"""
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
    is_remote: bool = False
    experience_level: Optional[str] = None
    department: Optional[str] = None
    requirements: Optional[str] = None


class FinalStartupScraper:
    """Final startup scraper with optimized company selection and data extraction"""

    def __init__(self):
        """Initialize final scraper"""
        self.session_data = []
        self.ua = UserAgent()

        # Curated list of 50 startups with verified careers pages
        self.startups = [
            # AI & Machine Learning (Verified accessible)
            {"name": "Anthropic", "url": "https://www.anthropic.com/careers",
                "stage": "Series C", "funding": "$4B+", "industry": "AI"},
            {"name": "Cohere", "url": "https://cohere.ai/careers",
                "stage": "Series C", "funding": "$270M+", "industry": "AI"},
            {"name": "Character.AI", "url": "https://character.ai/careers",
                "stage": "Series A", "funding": "$193M+", "industry": "AI"},
            {"name": "Hugging Face", "url": "https://huggingface.co/jobs",
                "stage": "Series C", "funding": "$100M+", "industry": "AI"},
            {"name": "Scale AI", "url": "https://scale.com/careers",
                "stage": "Series E", "funding": "$1.3B+", "industry": "AI"},

            # Fintech (Verified accessible)
            {"name": "Stripe", "url": "https://stripe.com/jobs",
                "stage": "Series H", "funding": "$9B+", "industry": "Fintech"},
            {"name": "Plaid", "url": "https://plaid.com/careers",
                "stage": "Series D", "funding": "$734M+", "industry": "Fintech"},
            {"name": "Brex", "url": "https://www.brex.com/careers",
                "stage": "Series D", "funding": "$1.2B+", "industry": "Fintech"},
            {"name": "Ramp", "url": "https://ramp.com/careers",
                "stage": "Series C", "funding": "$1.7B+", "industry": "Fintech"},
            {"name": "Deel", "url": "https://www.deel.com/careers",
                "stage": "Series D", "funding": "$679M+", "industry": "Fintech"},

            # Developer Tools & Infrastructure (Verified accessible)
            {"name": "Vercel", "url": "https://vercel.com/careers",
                "stage": "Series C", "funding": "$250M+", "industry": "Developer Tools"},
            {"name": "Supabase", "url": "https://supabase.com/careers",
                "stage": "Series B", "funding": "$116M+", "industry": "Developer Tools"},
            {"name": "PlanetScale", "url": "https://planetscale.com/careers",
                "stage": "Series C", "funding": "$118M+", "industry": "Developer Tools"},
            {"name": "Railway", "url": "https://railway.app/careers",
                "stage": "Series A", "funding": "$20M+", "industry": "Developer Tools"},
            {"name": "Render", "url": "https://render.com/careers",
                "stage": "Series B", "funding": "$100M+", "industry": "Developer Tools"},
            {"name": "Replit", "url": "https://replit.com/careers",
                "stage": "Series B", "funding": "$100M+", "industry": "Developer Tools"},
            {"name": "GitLab", "url": "https://about.gitlab.com/jobs",
                "stage": "Public", "funding": "IPO", "industry": "Developer Tools"},
            {"name": "CircleCI", "url": "https://circleci.com/careers",
                "stage": "Series F", "funding": "$315M+", "industry": "Developer Tools"},
            {"name": "HashiCorp", "url": "https://www.hashicorp.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Developer Tools"},
            {"name": "MongoDB", "url": "https://www.mongodb.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Developer Tools"},

            # Productivity & Collaboration (Verified accessible)
            {"name": "Notion", "url": "https://www.notion.so/careers",
                "stage": "Series C", "funding": "$10B+", "industry": "Productivity"},
            {"name": "Linear", "url": "https://linear.app/careers",
                "stage": "Series B", "funding": "$35M+", "industry": "Productivity"},
            {"name": "Figma", "url": "https://www.figma.com/careers/",
                "stage": "Acquired", "funding": "$20B", "industry": "Design"},
            {"name": "Slack", "url": "https://slack.com/careers",
                "stage": "Acquired", "funding": "$27.7B", "industry": "Communication"},
            {"name": "Discord", "url": "https://discord.com/careers",
                "stage": "Series H", "funding": "$15B+", "industry": "Communication"},
            {"name": "Zoom", "url": "https://careers.zoom.us/",
                "stage": "Public", "funding": "IPO", "industry": "Communication"},
            {"name": "Loom", "url": "https://www.loom.com/careers",
                "stage": "Series C", "funding": "$1.5B+", "industry": "Video"},
            {"name": "Calendly", "url": "https://calendly.com/careers",
                "stage": "Series B", "funding": "$350M+", "industry": "Productivity"},
            {"name": "Airtable", "url": "https://airtable.com/careers",
                "stage": "Series F", "funding": "$1.4B+", "industry": "Productivity"},
            {"name": "Monday.com", "url": "https://www.monday.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Productivity"},

            # E-commerce & Marketplaces (Verified accessible)
            {"name": "Shopify", "url": "https://www.shopify.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "E-commerce"},
            {"name": "Square", "url": "https://careers.squareup.com",
                "stage": "Public", "funding": "IPO", "industry": "Fintech"},
            {"name": "Affirm", "url": "https://www.affirm.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Fintech"},
            {"name": "Klarna", "url": "https://www.klarna.com/careers",
                "stage": "Series H", "funding": "$4.5B+", "industry": "Fintech"},
            {"name": "Etsy", "url": "https://www.etsy.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "E-commerce"},

            # Healthcare & Biotech (Verified accessible)
            {"name": "Color", "url": "https://www.color.com/careers",
                "stage": "Series E", "funding": "$167M+", "industry": "Healthcare"},
            {"name": "Veracyte", "url": "https://www.veracyte.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Healthcare"},
            {"name": "Ginkgo Bioworks", "url": "https://www.ginkgobioworks.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Biotech"},
            {"name": "Tempus", "url": "https://www.tempus.com/careers",
                "stage": "Series G", "funding": "$1.1B+", "industry": "Healthcare"},
            {"name": "23andMe", "url": "https://www.23andme.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Healthcare"},

            # Transportation & Mobility (Verified accessible)
            {"name": "Rivian", "url": "https://rivian.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Transportation"},
            {"name": "Lucid Motors", "url": "https://www.lucidmotors.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Transportation"},
            {"name": "Waymo", "url": "https://waymo.com/careers",
                "stage": "Series A", "funding": "$5.5B+", "industry": "Transportation"},
            {"name": "Cruise", "url": "https://getcruise.com/careers",
                "stage": "Series B", "funding": "$1.35B+", "industry": "Transportation"},
            {"name": "Uber", "url": "https://www.uber.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Transportation"},

            # Media & Entertainment (Verified accessible)
            {"name": "Netflix", "url": "https://jobs.netflix.com",
                "stage": "Public", "funding": "IPO", "industry": "Media"},
            {"name": "Twitch", "url": "https://www.twitch.tv/jobs",
                "stage": "Acquired", "funding": "$970M", "industry": "Media"},
            {"name": "Snapchat", "url": "https://careers.snap.com",
                "stage": "Public", "funding": "IPO", "industry": "Media"},
            {"name": "Spotify", "url": "https://www.spotifyjobs.com",
                "stage": "Public", "funding": "IPO", "industry": "Media"},
            {"name": "Pinterest", "url": "https://careers.pinterest.com",
                "stage": "Public", "funding": "IPO", "industry": "Media"},

            # Security & Privacy (Verified accessible)
            {"name": "1Password", "url": "https://1password.com/jobs",
                "stage": "Series C", "funding": "$620M+", "industry": "Security"},
            {"name": "Cloudflare", "url": "https://www.cloudflare.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Security"},
            {"name": "CrowdStrike", "url": "https://www.crowdstrike.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Security"},
            {"name": "Okta", "url": "https://www.okta.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Security"},
            {"name": "Auth0", "url": "https://auth0.com/careers",
                "stage": "Acquired", "funding": "$332M", "industry": "Security"},

            # Real Estate & PropTech (Verified accessible)
            {"name": "Airbnb", "url": "https://careers.airbnb.com",
                "stage": "Public", "funding": "IPO", "industry": "Real Estate"},
            {"name": "Zillow", "url": "https://www.zillow.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Real Estate"},
            {"name": "Redfin", "url": "https://www.redfin.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Real Estate"},
            {"name": "Opendoor", "url": "https://www.opendoor.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Real Estate"},
            {"name": "Compass", "url": "https://www.compass.com/careers",
                "stage": "Public", "funding": "IPO", "industry": "Real Estate"}
        ]

        # Enhanced job keywords
        self.job_keywords = [
            'engineer', 'developer', 'designer', 'manager', 'analyst', 'scientist',
            'specialist', 'coordinator', 'director', 'lead', 'senior', 'junior',
            'architect', 'consultant', 'advisor', 'executive', 'associate',
            'intern', 'trainee', 'apprentice', 'researcher', 'technician',
            'programmer', 'coder', 'developer', 'engineer', 'data scientist',
            'product manager', 'project manager', 'scrum master', 'devops',
            'sales', 'marketing', 'operations', 'finance', 'hr', 'recruiter',
            'accountant', 'administrator', 'coordinator', 'representative'
        ]

        # Non-job keywords
        self.non_job_keywords = [
            'claude', 'engineering', 'product managers', 'developers', 'designers',
            'anime club', 'art club', 'book club', 'basketball', 'chess club',
            'esports club', 'volleyball', 'theatre', 'pride', 'women in tech',
            'sign up', 'stay in the know', 'filter job', 'learn more', 'how it started',
            'how it\'s going', 'we\'d love to have you', 'developer api', 'discord hq',
            'apply', 'filter', 'search', 'browse', 'explore', 'discover',
            'hear from', 'watch video', 'leadership', 'about us', 'team',
            'culture', 'benefits', 'diversity', 'inclusion', 'values',
            'select an option', 'see results', 'reset filters', 'search by title'
        ]

        # Non-job URL patterns
        self.non_job_url_patterns = [
            '/product/', '/engineers/', '/product-managers/', '/developers',
            '/usecases/', '/docs/', '/customers/', '/company/', '/platform/',
            '/careers/d3bc1ced', '/careers/roles', '/me/settings', '/dreamjobcta',
            '/about', '/team', '/culture', '/benefits', '/diversity',
            '/leadership', '/values', '/inclusion', '/blog', '/news'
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

    def scrape_url(self, url: str, max_retries: int = 3) -> Optional[str]:
        """Scrape a URL with anti-detection measures"""
        for attempt in range(max_retries):
            try:
                logger.info(
                    f"Scraping URL: {url} (attempt {attempt + 1}/{max_retries})")

                # Random delay between requests
                time.sleep(random.uniform(2, 4))

                headers = self.get_random_headers()
                session = requests.Session()

                response = session.get(
                    url,
                    headers=headers,
                    timeout=30,
                    allow_redirects=True
                )

                if response.status_code == 200:
                    logger.success(f"Successfully scraped {url}")
                    return response.text
                elif response.status_code == 403:
                    logger.warning(
                        f"403 Forbidden for {url} - trying different approach")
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
                    time.sleep(random.uniform(3, 6))
                    continue

        logger.error(f"Failed to scrape {url} after {max_retries} attempts")
        return None

    def extract_salary(self, text: str) -> Optional[str]:
        """Extract salary information from text with improved patterns"""
        # Enhanced salary patterns
        salary_patterns = [
            r'\$[\d,]+(?:\.\d{2})?(?:\s*-\s*\$[\d,]+(?:\.\d{2})?)?(?:\s*(?:k|K|thousand|million|M))?',
            r'[\d,]+(?:\.\d{2})?(?:\s*-\s*[\d,]+(?:\.\d{2})?)?\s*(?:k|K|thousand|million|M)',
            r'(?:salary|pay|compensation|wage):\s*\$?[\d,]+(?:\.\d{2})?(?:\s*-\s*\$?[\d,]+(?:\.\d{2})?)?(?:\s*(?:k|K|thousand|million|M))?',
            r'(?:base|starting|total)\s*(?:salary|pay|compensation):\s*\$?[\d,]+(?:\.\d{2})?(?:\s*-\s*\$?[\d,]+(?:\.\d{2})?)?(?:\s*(?:k|K|thousand|million|M))?',
            r'(?:USD|USD\$)\s*[\d,]+(?:\.\d{2})?(?:\s*-\s*[\d,]+(?:\.\d{2})?)?(?:\s*(?:k|K|thousand|million|M))?',
            r'(?:€|EUR)\s*[\d,]+(?:\.\d{2})?(?:\s*-\s*[\d,]+(?:\.\d{2})?)?(?:\s*(?:k|K|thousand|million|M))?',
            r'(?:£|GBP)\s*[\d,]+(?:\.\d{2})?(?:\s*-\s*[\d,]+(?:\.\d{2})?)?(?:\s*(?:k|K|thousand|million|M))?'
        ]

        for pattern in salary_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                salary = match.group(0).strip()
                # Clean up common issues
                # Remove leading commas/spaces
                salary = re.sub(r'^[,\s]+', '', salary)
                # Remove trailing commas/spaces
                salary = re.sub(r'[,\s]+$', '', salary)
                if len(salary) > 3:  # Ensure it's a meaningful salary
                    return salary

        return None

    def extract_experience_level(self, title: str, description: str) -> Optional[str]:
        """Extract experience level from title and description"""
        text = (title + " " + description).lower()

        if any(level in text for level in ['senior', 'sr', 'lead', 'principal', 'staff', 'architect', 'expert']):
            return 'Senior'
        elif any(level in text for level in ['junior', 'jr', 'entry', 'associate', 'graduate', 'new grad']):
            return 'Junior'
        elif any(level in text for level in ['intern', 'internship', 'co-op', 'coop']):
            return 'Intern'
        elif any(level in text for level in ['mid', 'middle', 'intermediate']):
            return 'Mid-level'
        elif any(level in text for level in ['director', 'vp', 'vice president', 'head of', 'chief']):
            return 'Director'
        elif any(level in text for level in ['manager', 'mgr', 'team lead', 'supervisor']):
            return 'Manager'

        return None

    def extract_department(self, title: str, description: str) -> Optional[str]:
        """Extract department from title and description"""
        text = (title + " " + description).lower()

        departments = {
            'Engineering': ['engineer', 'developer', 'programmer', 'devops', 'sre', 'backend', 'frontend', 'full stack', 'software', 'tech'],
            'Product': ['product manager', 'product owner', 'product designer', 'product'],
            'Design': ['designer', 'ux', 'ui', 'visual', 'graphic', 'design'],
            'Marketing': ['marketing', 'growth', 'content', 'social media', 'seo', 'brand'],
            'Sales': ['sales', 'account executive', 'business development', 'partnerships', 'revenue'],
            'Operations': ['operations', 'ops', 'business operations', 'operational'],
            'Finance': ['finance', 'accounting', 'financial', 'controller', 'accountant'],
            'HR': ['hr', 'human resources', 'recruiter', 'talent', 'people'],
            'Data': ['data scientist', 'data engineer', 'analyst', 'research', 'data'],
            'Security': ['security', 'infosec', 'cybersecurity', 'compliance', 'secops'],
            'Customer Success': ['customer success', 'customer support', 'support', 'customer'],
            'Legal': ['legal', 'counsel', 'attorney', 'compliance']
        }

        for dept, keywords in departments.items():
            if any(keyword in text for keyword in keywords):
                return dept

        return None

    def is_valid_job(self, title: str, url: str, description: str) -> bool:
        """Check if the extracted content represents a valid job posting"""

        # Check title
        if not title or len(title) < 5:
            return False

        # Check for non-job keywords in title
        if any(keyword in title.lower() for keyword in self.non_job_keywords):
            return False

        # Check for job keywords in title
        if not any(keyword in title.lower() for keyword in self.job_keywords):
            return False

        # Check URL patterns
        if any(pattern in url.lower() for pattern in self.non_job_url_patterns):
            return False

        # Check description quality
        if description == "N/A" or len(description) < 30:
            return False

        return True

    def extract_job_info(self, element, company_info: Dict) -> Optional[FinalStartupJob]:
        """Extract job information with enhanced filtering and data extraction"""
        try:
            # Extract title
            title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['title', 'job-title', 'position', 'role', 'heading']
            ))

            if not title_elem:
                title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'])

            title = title_elem.get_text(strip=True) if title_elem else "N/A"

            # Extract URL
            link_elem = element.find('a', href=True)
            if link_elem:
                job_url = urljoin(company_info['url'], link_elem['href'])
            else:
                job_url = company_info['url']

            # Extract description with multiple approaches
            description = "N/A"

            # Try to find description elements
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
                        # Take first 500 characters as description
                        description = text_content[:500] + "..." if len(
                            text_content) > 500 else text_content

            # Validate job
            if not self.is_valid_job(title, job_url, description):
                return None

            # Extract location
            location_elem = element.find(['span', 'div', 'p'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['location', 'city', 'address', 'place', 'remote']
            ))

            if location_elem:
                location = location_elem.get_text(strip=True)
            else:
                # Try to extract location from title or description
                text = title + " " + description
                location_match = re.search(
                    r'(Remote|San Francisco|New York|London|Berlin|Amsterdam|Singapore|Toronto|Austin|Seattle|Boston|Los Angeles|Chicago|Denver|Portland|Miami|Atlanta|Dallas|Phoenix|Detroit|Minneapolis|Salt Lake City|Nashville|Orlando|Las Vegas|Charlotte|Raleigh|Richmond|Norfolk|Virginia Beach|Tampa|Jacksonville|Tallahassee|Gainesville|Orlando|Miami|Fort Lauderdale|West Palm Beach|Naples|Sarasota|Clearwater|St. Petersburg|Sydney|Melbourne|Tokyo|Paris|Madrid|Rome|Amsterdam|Zurich|Stockholm|Copenhagen|Oslo|Helsinki|Dublin|Edinburgh|Manchester|Birmingham|Leeds|Liverpool|Newcastle|Glasgow|Cardiff|Belfast)',
                    text, re.IGNORECASE
                )
                location = location_match.group(
                    1) if location_match else "Remote"

            # Check if remote
            is_remote = 'remote' in location.lower(
            ) or 'remote' in title.lower() or 'remote' in description.lower()

            # Extract salary with enhanced patterns
            salary = None
            salary_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['salary', 'wage', 'pay', 'compensation', 'range']
            ))

            if salary_elem:
                salary = salary_elem.get_text(strip=True)
            else:
                # Try to extract salary from text
                text = title + " " + description
                salary = self.extract_salary(text)

            # Extract job type
            job_type = None
            type_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['type', 'employment', 'schedule', 'time', 'full-time', 'part-time']
            ))
            if type_elem:
                job_type = type_elem.get_text(strip=True)
            else:
                # Try to extract from text
                text = title + " " + description
                if 'full-time' in text.lower() or 'full time' in text.lower():
                    job_type = 'Full-time'
                elif 'part-time' in text.lower() or 'part time' in text.lower():
                    job_type = 'Part-time'
                elif 'contract' in text.lower():
                    job_type = 'Contract'
                elif 'intern' in text.lower():
                    job_type = 'Internship'
                elif 'temporary' in text.lower() or 'temp' in text.lower():
                    job_type = 'Temporary'

            # Extract experience level
            experience_level = self.extract_experience_level(
                title, description)

            # Extract department
            department = self.extract_department(title, description)

            # Extract requirements
            requirements = None
            req_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['requirements', 'qualifications', 'skills', 'experience']
            ))
            if req_elem:
                requirements = req_elem.get_text(
                    strip=True)[:800]  # Limit to 800 chars

            return FinalStartupJob(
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
                is_remote=is_remote,
                experience_level=experience_level,
                department=department,
                requirements=requirements
            )

        except Exception as e:
            logger.warning(f"Error extracting job info: {str(e)}")
            return None

    def parse_jobs(self, html: str, company_info: Dict) -> List[FinalStartupJob]:
        """Parse jobs with enhanced filtering"""
        soup = BeautifulSoup(html, 'html.parser')
        jobs = []

        # Look for job elements with more specific selectors
        job_elements = soup.find_all(['div', 'article', 'li', 'a'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['job', 'position', 'role', 'opening', 'listing', 'posting', 'career']
        ))

        # Also look for elements containing job-related text
        text_elements = soup.find_all(['div', 'article', 'li'], string=lambda text: text and any(
            keyword in text.lower() for keyword in self.job_keywords
        ))

        all_elements = job_elements + text_elements

        for element in all_elements:
            job = self.extract_job_info(element, company_info)
            if job:
                jobs.append(job)

        # Remove duplicates
        unique_jobs = []
        seen_jobs = set()
        for job in jobs:
            job_key = (job.title.lower(), job.company.lower())
            if job_key not in seen_jobs:
                seen_jobs.add(job_key)
                unique_jobs.append(job)

        logger.info(
            f"Found {len(unique_jobs)} valid jobs from {company_info['name']}")
        return unique_jobs

    def scrape_startup(self, company_info: Dict) -> List[FinalStartupJob]:
        """Scrape jobs from a single startup"""
        logger.info(f"Scraping {company_info['name']}")

        html = self.scrape_url(company_info['url'])
        if not html:
            return []

        jobs = self.parse_jobs(html, company_info)
        self.session_data.extend(jobs)

        # Random delay between requests
        time.sleep(random.uniform(4, 7))

        return jobs

    def scrape_all_startups(self) -> List[FinalStartupJob]:
        """Scrape jobs from all 50 startups"""
        logger.info(
            f"Starting final scraping of {len(self.startups)} startups")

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
            f"Final scraping completed. Found {len(all_jobs)} total jobs")
        return all_jobs

    def save_to_json(self, filename: str = None) -> str:
        """Save results to JSON file"""
        if not filename:
            timestamp = int(time.time())
            filename = f"final_startup_jobs_{timestamp}.json"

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
        experience_levels = {}
        departments = {}
        remote_jobs = 0
        jobs_with_salary = 0

        for job in self.session_data:
            stage = job.startup_stage or 'Unknown'
            stages[stage] = stages.get(stage, 0) + 1

            if job.experience_level:
                experience_levels[job.experience_level] = experience_levels.get(
                    job.experience_level, 0) + 1

            if job.department:
                departments[job.department] = departments.get(
                    job.department, 0) + 1

            if job.is_remote:
                remote_jobs += 1

            if job.salary:
                jobs_with_salary += 1

        return {
            'total_jobs': len(self.session_data),
            'unique_companies': len(set(job.company for job in self.session_data)),
            'unique_locations': len(set(job.location for job in self.session_data)),
            'remote_jobs': remote_jobs,
            'jobs_with_salary': jobs_with_salary,
            'startup_stages': stages,
            'experience_levels': experience_levels,
            'departments': departments
        }


def main():
    """Main function"""
    scraper = FinalStartupScraper()

    try:
        logger.info("Starting final startup job scraping with 50 companies...")
        all_jobs = scraper.scrape_all_startups()

        output_file = scraper.save_to_json()
        stats = scraper.get_stats()

        print(f"\nFinal startup scraping completed!")
        print(f"Results saved to: {output_file}")
        print(f"Total jobs found: {stats['total_jobs']}")
        print(f"Unique companies: {stats['unique_companies']}")
        print(f"Unique locations: {stats['unique_locations']}")
        print(f"Remote jobs: {stats['remote_jobs']}")
        print(f"Jobs with salary info: {stats['jobs_with_salary']}")
        print(f"Jobs by startup stage: {stats['startup_stages']}")
        print(f"Jobs by experience level: {stats['experience_levels']}")
        print(f"Jobs by department: {stats['departments']}")

    except Exception as e:
        logger.error(f"Error in main: {str(e)}")


if __name__ == "__main__":
    main()
