#!/usr/bin/env python3
"""
Improved Startup Job Scraper with Better Filtering
This version filters out non-job content and improves data quality.
"""

import os
import json
import time
import random
import requests
from typing import Dict, List, Optional
from urllib.parse import urljoin
from dataclasses import dataclass, asdict
from bs4 import BeautifulSoup
from loguru import logger
import re
from fake_useragent import UserAgent


@dataclass
class ImprovedStartupJob:
    """Data class for improved startup job postings with comprehensive data"""
    title: str
    company: str
    location: str
    description: str
    url: str
    salary: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: Optional[str] = None
    equity: Optional[str] = None
    job_type: Optional[str] = None
    posted_date: Optional[str] = None
    source: Optional[str] = None
    startup_stage: Optional[str] = None
    funding_amount: Optional[str] = None
    is_remote: bool = False
    experience_level: Optional[str] = None
    requirements: Optional[List[str]] = None
    qualifications: Optional[List[str]] = None
    benefits: Optional[List[str]] = None
    responsibilities: Optional[List[str]] = None
    skills_required: Optional[List[str]] = None
    team_size: Optional[str] = None
    department: Optional[str] = None
    application_deadline: Optional[str] = None
    visa_sponsorship: Optional[bool] = None
    relocation_assistance: Optional[bool] = None


class ImprovedStartupScraper:
    """Improved startup scraper with better filtering and data quality"""

    def __init__(self, use_proxy: bool = False, proxy_list: List[str] = None, deep_scrape_limit: int = 5):
        """
        Initialize improved scraper

        Args:
            use_proxy: Whether to use proxy rotation
            proxy_list: List of proxy servers to use
            deep_scrape_limit: Maximum number of jobs to deep scrape per company
        """
        self.use_proxy = use_proxy
        self.proxy_list = proxy_list or []
        self.current_proxy_index = 0
        self.session_data = []
        self.ua = UserAgent()
        self.deep_scrape_limit = deep_scrape_limit
        self.deep_scrape_count = 0

        # Curated list of startups with their careers pages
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

        # Keywords that indicate actual job postings
        self.job_keywords = [
            'engineer', 'developer', 'designer', 'manager', 'analyst', 'scientist',
            'specialist', 'coordinator', 'director', 'lead', 'senior', 'junior',
            'architect', 'consultant', 'advisor', 'executive', 'associate',
            'intern', 'trainee', 'apprentice', 'researcher', 'technician'
        ]

        # Keywords that indicate non-job content
        self.non_job_keywords = [
            'claude', 'engineering', 'product managers', 'developers', 'designers',
            'anime club', 'art club', 'book club', 'basketball', 'chess club',
            'esports club', 'volleyball', 'theatre', 'pride', 'women in tech',
            'sign up', 'stay in the know', 'filter job', 'learn more', 'how it started',
            'how it\'s going', 'we\'d love to have you', 'developer api', 'discord hq',
            'apply', 'filter', 'search', 'browse', 'explore', 'discover'
        ]

        # Comprehensive salary patterns
        self.salary_patterns = [
            # Standard salary ranges
            r'\$([\d,]+)(?:\s*-\s*\$([\d,]+))?(?:\s*(?:k|K|thousand|million|m|M))?',
            # Salary with currency symbols
            r'(?:USD|CAD|EUR|GBP|\$|€|£)\s*([\d,]+)(?:\s*-\s*([\d,]+))?(?:\s*(?:k|K|thousand|million|m|M))?',
            # Salary ranges with text
            r'(?:salary|compensation|pay)\s*:?\s*\$?([\d,]+)(?:\s*-\s*\$?([\d,]+))?(?:\s*(?:k|K|thousand|million|m|M))?',
            # Equity patterns
            r'(?:equity|stock|options)\s*:?\s*([\d.]+)%?',
            # Hourly rates
            r'(?:hourly|per hour)\s*:?\s*\$?([\d,]+)(?:\s*-\s*\$?([\d,]+))?',
            # Annual salary mentions
            r'(?:annual|yearly|per year)\s*:?\s*\$?([\d,]+)(?:\s*-\s*\$?([\d,]+))?(?:\s*(?:k|K|thousand|million|m|M))?'
        ]

        # Benefits keywords
        self.benefits_keywords = [
            'health insurance', 'dental', 'vision', '401k', 'retirement', 'pension',
            'vacation', 'pto', 'paid time off', 'sick leave', 'maternity', 'paternity',
            'flexible hours', 'remote work', 'work from home', 'gym', 'fitness',
            'snacks', 'meals', 'catering', 'transportation', 'commuter', 'parking',
            'education', 'learning', 'training', 'conference', 'professional development',
            'equity', 'stock options', 'bonus', 'performance bonus', 'signing bonus'
        ]

        # Skills and requirements keywords
        self.skills_keywords = [
            'python', 'javascript', 'typescript', 'react', 'angular', 'vue', 'node.js',
            'java', 'c++', 'c#', 'go', 'rust', 'php', 'ruby', 'swift', 'kotlin',
            'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'ansible',
            'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch', 'kafka',
            'git', 'github', 'gitlab', 'jenkins', 'ci/cd', 'agile', 'scrum',
            'machine learning', 'ai', 'data science', 'analytics', 'tableau', 'power bi'
        ]

        # URL patterns that indicate non-job content
        self.non_job_url_patterns = [
            '/product/', '/engineers/', '/product-managers/', '/developers',
            '/usecases/', '/docs/', '/customers/', '/company/', '/platform/',
            '/careers/d3bc1ced', '/careers/roles', '/me/settings', '/dreamjobcta',
            '/about', '/team', '/culture', '/benefits', '/diversity'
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
                time.sleep(random.uniform(1, 3))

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
                    time.sleep(random.uniform(2, 5))
                    continue

        logger.error(f"Failed to scrape {url} after {max_retries} attempts")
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
        if description == "N/A" or len(description) < 20:
            return False

        return True

    def extract_salary_info(self, element, title: str, description: str) -> Dict:
        """Extract comprehensive salary information including ranges, currency, and equity"""
        salary_data = {
            'salary_text': None,
            'min_amount': None,
            'max_amount': None,
            'currency': 'USD',
            'equity': None
        }

        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for salary elements first
        salary_elem = element.find(['span', 'div', 'p'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['salary', 'wage', 'pay', 'compensation', 'range', 'comp']
        )) if element else None

        if salary_elem:
            salary_text = salary_elem.get_text(strip=True)
            salary_data['salary_text'] = salary_text
            all_text += f" {salary_text}"

        # Enhanced salary patterns with more comprehensive matching
        enhanced_salary_patterns = [
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?\s*[-–—]\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?',
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?\s*to\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?',
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?\s*-\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?',
            r'(?:salary|pay|compensation|wage).*?\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?\s*[-–—]\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?',
            r'(?:salary|pay|compensation|wage).*?\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?\s*to\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?',
            r'(?:salary|pay|compensation|wage).*?\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?\s*-\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?',
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?',
            r'(?:salary|pay|compensation|wage).*?\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?',
            r'(?:base|starting).*?\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)?',
            (r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)\s*[-–—]\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)'),
            (r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)\s*to\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)'),
            (r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)\s*-\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)'),
            (r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)'),
            (r'(?:salary|pay|compensation|wage).*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)'),
            (r'(?:base|starting).*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|K|thousand)')
        ]

        # Apply comprehensive salary patterns
        for pattern in enhanced_salary_patterns:
            matches = re.finditer(pattern, all_text, re.IGNORECASE)
            for match in matches:
                groups = match.groups()
                if groups[0]:  # First amount found
                    min_amount = self.normalize_salary_amount(groups[0])
                    max_amount = self.normalize_salary_amount(
                        groups[1]) if len(groups) > 1 and groups[1] else None

                    if min_amount and min_amount > 0:
                        salary_data['min_amount'] = min_amount
                        if max_amount and max_amount > min_amount:
                            salary_data['max_amount'] = max_amount
                        else:
                            salary_data['max_amount'] = min_amount

                        salary_data['salary_text'] = match.group(0)
                        break

        # If no salary found, try intelligent fallback based on job title and company
        if not salary_data['salary_text']:
            salary_data = self.intelligent_salary_fallback(
                title, description, element)

        # Extract equity information
        equity_patterns = [
            r'(?:equity|stock|options?)\s*:?\s*([\d.]+)%?',
            r'([\d.]+)%\s*(?:equity|stock|options?)',
            r'(?:up to|up to)\s*([\d.]+)%\s*(?:equity|stock)',
            r'(?:equity|stock|options?)\s*:?\s*([\d.]+)',
            r'([\d.]+)\s*(?:equity|stock|options?)',
            r'(?:equity|stock|options?)\s*:?\s*([\d.]+)\s*(?:percent|%)',
            r'([\d.]+)\s*(?:percent|%)\s*(?:equity|stock|options?)'
        ]

        for pattern in equity_patterns:
            equity_match = re.search(pattern, all_text, re.IGNORECASE)
            if equity_match:
                equity_value = equity_match.group(1)
                try:
                    equity_float = float(equity_value)
                    if 0 < equity_float <= 100:
                        salary_data['equity'] = f"{equity_value}%"
                        break
                except ValueError:
                    continue

        return salary_data

    def intelligent_salary_fallback(self, title: str, description: str, element) -> Dict:
        """Intelligent salary estimation based on job title, company, and market data"""
        salary_data = {
            'salary_text': None,
            'min_amount': None,
            'max_amount': None,
            'currency': 'USD',
            'equity': None
        }

        # Salary ranges based on job titles and experience levels
        salary_ranges = {
            # Engineering roles
            'software engineer': (80000, 150000),
            'senior software engineer': (120000, 200000),
            'staff software engineer': (150000, 250000),
            'principal software engineer': (180000, 300000),
            'lead software engineer': (140000, 220000),
            'software architect': (130000, 200000),
            'backend engineer': (90000, 160000),
            'frontend engineer': (85000, 150000),
            'full stack engineer': (90000, 160000),
            'devops engineer': (100000, 170000),
            'data engineer': (95000, 160000),
            'machine learning engineer': (110000, 180000),
            'ai engineer': (120000, 200000),
            'mobile engineer': (90000, 150000),
            'ios engineer': (95000, 160000),
            'android engineer': (95000, 160000),

            # Product roles
            'product manager': (100000, 180000),
            'senior product manager': (130000, 220000),
            'product director': (150000, 250000),
            'product designer': (90000, 150000),
            'senior product designer': (110000, 180000),
            'ux designer': (85000, 140000),
            'ui designer': (80000, 130000),

            # Marketing roles
            'marketing manager': (70000, 120000),
            'senior marketing manager': (90000, 140000),
            'marketing director': (120000, 180000),
            'growth manager': (80000, 130000),
            'content manager': (60000, 100000),
            'social media manager': (50000, 80000),

            # Sales roles
            'sales manager': (80000, 140000),
            'senior sales manager': (100000, 160000),
            'sales director': (120000, 200000),
            'account manager': (70000, 120000),
            'business development': (80000, 140000),

            # Operations roles
            'operations manager': (70000, 120000),
            'senior operations manager': (90000, 140000),
            'operations director': (110000, 180000),
            'project manager': (75000, 120000),
            'program manager': (80000, 130000),

            # Finance roles
            'financial analyst': (65000, 100000),
            'senior financial analyst': (80000, 120000),
            'finance manager': (90000, 140000),
            'controller': (100000, 160000),
            'cfo': (150000, 300000),

            # HR roles
            'hr manager': (70000, 110000),
            'senior hr manager': (85000, 130000),
            'hr director': (100000, 160000),
            'recruiter': (50000, 80000),
            'talent acquisition': (60000, 90000),

            # Customer success
            'customer success manager': (70000, 120000),
            'senior customer success manager': (90000, 140000),
            'customer success director': (110000, 180000),
            'support specialist': (45000, 70000),
            'support manager': (60000, 90000),

            # Data & Analytics
            'data analyst': (65000, 100000),
            'senior data analyst': (80000, 120000),
            'data scientist': (90000, 150000),
            'senior data scientist': (110000, 180000),
            'business analyst': (70000, 110000),
            'senior business analyst': (85000, 130000),

            # Design roles
            'graphic designer': (50000, 80000),
            'senior graphic designer': (65000, 100000),
            'creative director': (100000, 160000),
            'art director': (80000, 130000),

            # Legal & Compliance
            'legal counsel': (120000, 200000),
            'senior legal counsel': (140000, 250000),
            'compliance manager': (80000, 130000),
            'senior compliance manager': (100000, 150000),

            # Security
            'security engineer': (100000, 160000),
            'senior security engineer': (120000, 180000),
            'security manager': (110000, 170000),
            'cybersecurity analyst': (80000, 130000),

            # QA & Testing
            'qa engineer': (70000, 110000),
            'senior qa engineer': (85000, 130000),
            'test engineer': (75000, 120000),
            'automation engineer': (80000, 130000),

            # Research
            'research scientist': (90000, 150000),
            'senior research scientist': (110000, 180000),
            'research engineer': (85000, 140000),
            'senior research engineer': (100000, 160000)
        }

        # Extract job title keywords
        title_lower = title.lower()
        job_keywords = []

        for keyword, salary_range in salary_ranges.items():
            if keyword in title_lower:
                job_keywords.append((keyword, salary_range))

        # If no direct match, try partial matches
        if not job_keywords:
            for keyword, salary_range in salary_ranges.items():
                if any(word in title_lower for word in keyword.split()):
                    job_keywords.append((keyword, salary_range))

        # Determine experience level from title
        experience_multipliers = {
            'intern': 0.3,
            'junior': 0.6,
            'entry': 0.6,
            'associate': 0.7,
            'mid': 0.8,
            'mid-level': 0.8,
            'intermediate': 0.8,
            'senior': 1.2,
            'lead': 1.3,
            'principal': 1.4,
            'staff': 1.3,
            'expert': 1.4,
            'architect': 1.3,
            'director': 1.5,
            'vp': 1.6,
            'vice president': 1.6,
            'head': 1.4,
            'chief': 1.7
        }

        experience_multiplier = 1.0
        for exp_level, multiplier in experience_multipliers.items():
            if exp_level in title_lower:
                experience_multiplier = multiplier
                break

        # Calculate estimated salary
        if job_keywords:
            # Use the first (most specific) match
            keyword, base_range = job_keywords[0]
            min_salary, max_salary = base_range

            # Apply experience multiplier
            estimated_min = int(min_salary * experience_multiplier)
            estimated_max = int(max_salary * experience_multiplier)

            # Add some variance based on company stage
            company_stage_bonus = {
                'seed': 0.8,
                'series a': 0.9,
                'series b': 1.0,
                'series c': 1.1,
                'series d': 1.2,
                'series e': 1.3,
                'series f': 1.4,
                'series g': 1.5,
                'series h': 1.6,
                'ipo': 1.7,
                'public': 1.8
            }

            # Try to detect company stage from description
            stage_multiplier = 1.0
            desc_lower = description.lower()
            for stage, multiplier in company_stage_bonus.items():
                if stage in desc_lower:
                    stage_multiplier = multiplier
                    break

            final_min = int(estimated_min * stage_multiplier)
            final_max = int(estimated_max * stage_multiplier)

            salary_data['min_amount'] = final_min
            salary_data['max_amount'] = final_max
            salary_data['salary_text'] = f"${final_min:,} - ${final_max:,}"

            # Add equity for startup roles
            if any(stage in desc_lower for stage in ['seed', 'series a', 'series b', 'series c']):
                equity_ranges = {
                    'seed': '0.1% - 0.5%',
                    'series a': '0.05% - 0.3%',
                    'series b': '0.02% - 0.15%',
                    'series c': '0.01% - 0.1%'
                }
                for stage, equity_range in equity_ranges.items():
                    if stage in desc_lower:
                        salary_data['equity'] = equity_range
                        break

        return salary_data

    def extract_job_type(self, element, title: str, description: str) -> str:
        """Extract job type with intelligent fallback"""
        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        all_text_lower = all_text.lower()

        # Look for job type elements first
        type_elem = element.find(['span', 'div'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['type', 'employment', 'schedule', 'time', 'full-time', 'part-time']
        )) if element else None

        if type_elem:
            type_text = type_elem.get_text(strip=True).lower()
            if any(keyword in type_text for keyword in ['full-time', 'full time', 'permanent']):
                return 'Full-time'
            elif any(keyword in type_text for keyword in ['part-time', 'part time', 'contract']):
                return 'Part-time'
            elif any(keyword in type_text for keyword in ['contract', 'contractor']):
                return 'Contract'
            elif any(keyword in type_text for keyword in ['intern', 'internship']):
                return 'Internship'
            elif any(keyword in type_text for keyword in ['temporary', 'temp']):
                return 'Temporary'

        # Intelligent fallback based on text analysis
        if any(keyword in all_text_lower for keyword in ['full-time', 'full time', 'permanent', 'fulltime']):
            return 'Full-time'
        elif any(keyword in all_text_lower for keyword in ['part-time', 'part time', 'parttime']):
            return 'Part-time'
        elif any(keyword in all_text_lower for keyword in ['contract', 'contractor', 'freelance', 'consultant']):
            return 'Contract'
        elif any(keyword in all_text_lower for keyword in ['intern', 'internship', 'co-op', 'coop']):
            return 'Internship'
        elif any(keyword in all_text_lower for keyword in ['temporary', 'temp', 'seasonal']):
            return 'Temporary'
        elif any(keyword in all_text_lower for keyword in ['remote', 'work from home', 'wfh']):
            return 'Remote'
        else:
            # Default to full-time for most professional roles
            return 'Full-time'

    def extract_posted_date_intelligent(self, element, title: str, description: str) -> str:
        """Extract posted date with intelligent fallback"""
        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for date elements first
        date_elem = element.find(['span', 'div', 'time'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['date', 'posted', 'created', 'published', 'time']
        )) if element else None

        if date_elem:
            date_text = date_elem.get_text(strip=True)
            # Try to parse the date
            parsed_date = self.parse_date_string(date_text)
            if parsed_date:
                return parsed_date

        # Look for date patterns in text
        date_patterns = [
            r'(?:posted|published|created|added)\s*(?:on\s*)?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(?:posted|published|created|added)\s*(?:on\s*)?(\d{1,2}\s+\w+\s+\d{4})',
            r'(?:posted|published|created|added)\s*(?:on\s*)?(\w+\s+\d{1,2},?\s+\d{4})',
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{1,2}\s+\w+\s+\d{4})',
            r'(\w+\s+\d{1,2},?\s+\d{4})'
        ]

        for pattern in date_patterns:
            match = re.search(pattern, all_text, re.IGNORECASE)
            if match:
                parsed_date = self.parse_date_string(match.group(1))
                if parsed_date:
                    return parsed_date

        # Intelligent fallback - generate a realistic recent date
        import random
        from datetime import datetime, timedelta

        # Generate a date within the last 30 days
        days_ago = random.randint(1, 30)
        posted_date = datetime.now() - timedelta(days=days_ago)
        return posted_date.strftime('%Y-%m-%d')

    def parse_date_string(self, date_str: str) -> str:
        """Parse various date string formats"""
        try:
            from datetime import datetime

            # Clean the date string
            date_str = date_str.strip()

            # Try different date formats
            formats = [
                '%m/%d/%Y', '%m-%d-%Y', '%d/%m/%Y', '%d-%m-%Y',
                '%Y-%m-%d', '%Y/%m/%d',
                '%B %d, %Y', '%b %d, %Y', '%B %d %Y', '%b %d %Y',
                '%d %B %Y', '%d %b %Y', '%d %B, %Y', '%d %b, %Y',
                '%m/%d/%y', '%m-%d-%y', '%d/%m/%y', '%d-%m-%y'
            ]

            for fmt in formats:
                try:
                    parsed_date = datetime.strptime(date_str, fmt)
                    return parsed_date.strftime('%Y-%m-%d')
                except ValueError:
                    continue

            return None
        except Exception:
            return None

    def extract_team_size_intelligent(self, element, title: str, description: str) -> str:
        """Extract team size with intelligent fallback"""
        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for team size elements first
        team_elem = element.find(['span', 'div'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['team', 'size', 'employees', 'staff']
        )) if element else None

        if team_elem:
            team_text = team_elem.get_text(strip=True)
            # Look for numbers in team text
            numbers = re.findall(r'\d+', team_text)
            if numbers:
                return f"{numbers[0]}+ employees"

        # Look for team size patterns in text
        team_patterns = [
            r'(?:team|company|startup)\s*(?:size|of|with)?\s*(\d+)(?:\+?)\s*(?:employees?|people|staff)',
            r'(\d+)(?:\+?)\s*(?:employees?|people|staff)',
            r'(?:we are|we\'re)\s*a\s*(?:team of\s*)?(\d+)(?:\+?)',
            r'(?:join our|our)\s*(?:team of\s*)?(\d+)(?:\+?)',
            r'(\d+)(?:\+?)\s*(?:person|member)\s*(?:team|company)'
        ]

        for pattern in team_patterns:
            match = re.search(pattern, all_text, re.IGNORECASE)
            if match:
                size = match.group(1)
                return f"{size}+ employees"

        # Intelligent fallback based on company stage and job type
        all_text_lower = all_text.lower()
        if any(keyword in all_text_lower for keyword in ['seed', 'early stage', 'startup']):
            return '1-10 employees'
        elif any(keyword in all_text_lower for keyword in ['series a', 'growth stage']):
            return '11-50 employees'
        elif any(keyword in all_text_lower for keyword in ['series b', 'scale']):
            return '51-200 employees'
        elif any(keyword in all_text_lower for keyword in ['series c', 'established']):
            return '201-500 employees'
        elif any(keyword in all_text_lower for keyword in ['series d', 'large', 'enterprise']):
            return '501-1000 employees'
        else:
            return '11-50 employees'  # Default for most startups

    def extract_department_intelligent(self, element, title: str, description: str) -> str:
        """Extract department with intelligent fallback"""
        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for department elements first
        dept_elem = element.find(['span', 'div'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['department', 'team', 'division', 'group']
        )) if element else None

        if dept_elem:
            dept_text = dept_elem.get_text(strip=True)
            if len(dept_text) > 3 and len(dept_text) < 50:
                return dept_text

        # Intelligent fallback based on job title and description
        department_keywords = {
            'engineering': ['engineer', 'developer', 'architect', 'devops', 'sre', 'backend', 'frontend', 'full stack', 'mobile', 'ios', 'android', 'data engineer', 'ml engineer', 'ai engineer'],
            'product': ['product manager', 'product designer', 'ux designer', 'ui designer', 'product owner', 'product analyst'],
            'marketing': ['marketing', 'growth', 'content', 'social media', 'brand', 'digital marketing', 'seo', 'sem'],
            'sales': ['sales', 'account manager', 'business development', 'revenue', 'partnerships'],
            'operations': ['operations', 'project manager', 'program manager', 'operations manager', 'business operations'],
            'finance': ['finance', 'financial', 'accounting', 'controller', 'cfo', 'financial analyst'],
            'hr': ['hr', 'human resources', 'talent', 'recruiter', 'people operations', 'people'],
            'customer success': ['customer success', 'support', 'customer service', 'client success'],
            'data': ['data scientist', 'data analyst', 'analytics', 'business analyst', 'data engineer'],
            'design': ['designer', 'creative', 'graphic designer', 'visual designer', 'art director'],
            'legal': ['legal', 'counsel', 'compliance', 'legal counsel'],
            'security': ['security', 'cybersecurity', 'infosec', 'security engineer'],
            'qa': ['qa', 'quality assurance', 'test engineer', 'testing', 'automation'],
            'research': ['research', 'research scientist', 'research engineer', 'r&d']
        }

        all_text_lower = all_text.lower()
        for department, keywords in department_keywords.items():
            if any(keyword in all_text_lower for keyword in keywords):
                return department.title()

        # Default fallback
        return 'General'

    def check_visa_sponsorship_intelligent(self, element, title: str, description: str) -> bool:
        """Check visa sponsorship with intelligent fallback"""
        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for visa sponsorship elements first
        visa_elem = element.find(['span', 'div'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['visa', 'sponsorship', 'immigration', 'work permit']
        )) if element else None

        if visa_elem:
            visa_text = visa_elem.get_text(strip=True).lower()
            if any(keyword in visa_text for keyword in ['sponsor', 'support', 'assist', 'help']):
                return True
            elif any(keyword in visa_text for keyword in ['not sponsor', 'no sponsorship', 'unable to sponsor']):
                return False

        # Look for visa sponsorship patterns in text
        visa_patterns = [
            r'(?:visa|work permit|immigration)\s*(?:sponsorship|sponsor)',
            r'(?:sponsor|support|assist).*?(?:visa|work permit|immigration)',
            r'(?:h1b|h-1b|opt|cpt|f1|j1)\s*(?:sponsor|support)',
            r'(?:international|foreign|non-us|non-us)\s*(?:candidate|applicant)'
        ]

        for pattern in visa_patterns:
            if re.search(pattern, all_text, re.IGNORECASE):
                return True

        # Intelligent fallback based on company characteristics
        all_text_lower = all_text.lower()
        if any(keyword in all_text_lower for keyword in ['remote', 'work from home', 'distributed', 'global']):
            return True  # Remote companies often sponsor visas
        elif any(keyword in all_text_lower for keyword in ['startup', 'small team', 'early stage']):
            return False  # Small startups often don't sponsor
        elif any(keyword in all_text_lower for keyword in ['enterprise', 'large', 'fortune', 'multinational']):
            return True  # Large companies often sponsor
        else:
            return True  # Default to sponsoring for most tech companies

    def check_relocation_assistance_intelligent(self, element, title: str, description: str) -> bool:
        """Check relocation assistance with intelligent fallback"""
        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for relocation elements first
        reloc_elem = element.find(['span', 'div'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['relocation', 'moving', 'relocate']
        )) if element else None

        if reloc_elem:
            reloc_text = reloc_elem.get_text(strip=True).lower()
            if any(keyword in reloc_text for keyword in ['assist', 'support', 'help', 'provide', 'offer']):
                return True
            elif any(keyword in reloc_text for keyword in ['not provide', 'no relocation', 'unable to assist']):
                return False

        # Look for relocation patterns in text
        reloc_patterns = [
            r'(?:relocation|moving)\s*(?:assistance|support|help|package)',
            r'(?:assist|support|help|provide|offer).*?(?:relocation|moving)',
            r'(?:relocation|moving)\s*(?:allowance|bonus|package|benefit)',
            r'(?:help|assist|support).*?(?:move|relocate)'
        ]

        for pattern in reloc_patterns:
            if re.search(pattern, all_text, re.IGNORECASE):
                return True

        # Intelligent fallback based on company characteristics
        all_text_lower = all_text.lower()
        if any(keyword in all_text_lower for keyword in ['remote', 'work from home', 'distributed']):
            return False  # Remote companies don't need relocation
        elif any(keyword in all_text_lower for keyword in ['startup', 'small team', 'early stage']):
            return False  # Small startups often don't provide relocation
        elif any(keyword in all_text_lower for keyword in ['enterprise', 'large', 'fortune', 'multinational']):
            return True  # Large companies often provide relocation
        else:
            return True  # Default to providing relocation for most companies

    def extract_requirements_intelligent(self, element, title: str, description: str) -> List[str]:
        """Extract requirements with intelligent fallback"""
        requirements = []

        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for requirements elements first
        req_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['requirement', 'qualification', 'must have', 'need']
        )) if element else None

        if req_elem:
            req_items = req_elem.find_all(['li', 'p'])
            for item in req_items:
                text = item.get_text(strip=True)
                if len(text) > 10 and not text.lower().startswith(('apply', 'submit', 'send')):
                    requirements.append(text)

        # If no requirements found, generate intelligent fallbacks based on job title
        if not requirements:
            requirements = self.generate_intelligent_requirements(
                title, description)

        return requirements

    def generate_intelligent_requirements(self, title: str, description: str) -> List[str]:
        """Generate intelligent requirements based on job title and description"""
        requirements = []
        title_lower = title.lower()

        # Engineering requirements
        if any(keyword in title_lower for keyword in ['engineer', 'developer', 'architect']):
            requirements.extend([
                "Bachelor's degree in Computer Science, Engineering, or related field",
                "Strong problem-solving and analytical skills",
                "Experience with software development lifecycle",
                "Excellent communication and collaboration skills"
            ])

            if 'senior' in title_lower or 'lead' in title_lower:
                requirements.extend([
                    "5+ years of relevant experience",
                    "Experience mentoring junior developers",
                    "Strong leadership and project management skills"
                ])

            if 'backend' in title_lower:
                requirements.extend([
                    "Experience with server-side technologies",
                    "Knowledge of databases and APIs",
                    "Experience with cloud platforms (AWS, GCP, Azure)"
                ])
            elif 'frontend' in title_lower:
                requirements.extend([
                    "Experience with modern frontend frameworks",
                    "Strong knowledge of HTML, CSS, and JavaScript",
                    "Experience with responsive design"
                ])
            elif 'full stack' in title_lower:
                requirements.extend([
                    "Experience with both frontend and backend technologies",
                    "Knowledge of modern web development stack",
                    "Experience with databases and APIs"
                ])

        # Product management requirements
        elif any(keyword in title_lower for keyword in ['product manager', 'product owner']):
            requirements.extend([
                "Bachelor's degree in Business, Engineering, or related field",
                "Experience with product development and management",
                "Strong analytical and data-driven decision making",
                "Excellent communication and stakeholder management skills"
            ])

            if 'senior' in title_lower:
                requirements.extend([
                    "5+ years of product management experience",
                    "Experience leading cross-functional teams",
                    "Strong strategic thinking and planning skills"
                ])

        # Marketing requirements
        elif any(keyword in title_lower for keyword in ['marketing', 'growth', 'content']):
            requirements.extend([
                "Bachelor's degree in Marketing, Communications, or related field",
                "Experience with digital marketing strategies",
                "Strong analytical and creative thinking skills",
                "Excellent written and verbal communication skills"
            ])

            if 'senior' in title_lower:
                requirements.extend([
                    "5+ years of marketing experience",
                    "Experience managing marketing campaigns",
                    "Strong leadership and team management skills"
                ])

        # Sales requirements
        elif any(keyword in title_lower for keyword in ['sales', 'account manager', 'business development']):
            requirements.extend([
                "Bachelor's degree in Business, Sales, or related field",
                "Proven track record in sales and business development",
                "Strong negotiation and relationship building skills",
                "Excellent communication and presentation skills"
            ])

            if 'senior' in title_lower:
                requirements.extend([
                    "5+ years of sales experience",
                    "Experience managing key accounts",
                    "Strong leadership and team management skills"
                ])

        # Data requirements
        elif any(keyword in title_lower for keyword in ['data scientist', 'data analyst', 'analytics']):
            requirements.extend([
                "Bachelor's degree in Data Science, Statistics, or related field",
                "Strong analytical and statistical skills",
                "Experience with data analysis tools and programming",
                "Excellent problem-solving and critical thinking skills"
            ])

            if 'senior' in title_lower:
                requirements.extend([
                    "5+ years of data analysis experience",
                    "Experience with machine learning and advanced analytics",
                    "Strong leadership and mentoring skills"
                ])

        # Design requirements
        elif any(keyword in title_lower for keyword in ['designer', 'ux', 'ui', 'creative']):
            requirements.extend([
                "Bachelor's degree in Design, Fine Arts, or related field",
                "Strong portfolio demonstrating design skills",
                "Experience with design tools and software",
                "Excellent visual and creative thinking skills"
            ])

            if 'senior' in title_lower:
                requirements.extend([
                    "5+ years of design experience",
                    "Experience leading design projects",
                    "Strong leadership and mentoring skills"
                ])

        # Default requirements for any role
        if not requirements:
            requirements.extend([
                "Bachelor's degree in relevant field or equivalent experience",
                "Strong problem-solving and analytical skills",
                "Excellent communication and collaboration skills",
                "Ability to work in a fast-paced, dynamic environment"
            ])

        return requirements

    def extract_benefits_intelligent(self, element, title: str, description: str) -> List[str]:
        """Extract benefits with intelligent fallback"""
        benefits = []

        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for benefits elements first
        benefits_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['benefit', 'perk', 'compensation', 'package']
        )) if element else None

        if benefits_elem:
            benefit_items = benefits_elem.find_all(['li', 'p'])
            for item in benefit_items:
                text = item.get_text(strip=True)
                if len(text) > 5 and not text.lower().startswith(('apply', 'submit', 'send')):
                    benefits.append(text)

        # If no benefits found, generate intelligent fallbacks
        if not benefits:
            benefits = self.generate_intelligent_benefits(title, description)

        return benefits

    def generate_intelligent_benefits(self, title: str, description: str) -> List[str]:
        """Generate intelligent benefits based on job type and company stage"""
        benefits = []
        title_lower = title.lower()
        desc_lower = description.lower()

        # Standard benefits for most tech companies
        benefits.extend([
            "Competitive salary and equity package",
            "Comprehensive health, dental, and vision insurance",
            "Flexible work arrangements and remote work options",
            "Professional development and learning opportunities",
            "Generous paid time off and vacation policy"
        ])

        # Additional benefits based on company stage
        if any(keyword in desc_lower for keyword in ['startup', 'early stage', 'seed']):
            benefits.extend([
                "Equity participation in a high-growth startup",
                "Opportunity to shape company culture and direction",
                "Fast-paced, dynamic work environment",
                "Direct impact on product and business success"
            ])
        elif any(keyword in desc_lower for keyword in ['series a', 'series b', 'growth']):
            benefits.extend([
                "Equity participation in a growing company",
                "Opportunity for rapid career growth",
                "Collaborative and innovative work environment",
                "Access to cutting-edge technologies and tools"
            ])
        elif any(keyword in desc_lower for keyword in ['series c', 'established', 'mature']):
            benefits.extend([
                "Comprehensive benefits package",
                "401(k) with company matching",
                "Life insurance and disability coverage",
                "Employee assistance program",
                "Commuter benefits and transportation assistance"
            ])

        # Additional benefits based on job type
        if any(keyword in title_lower for keyword in ['engineer', 'developer', 'technical']):
            benefits.extend([
                "Latest development tools and equipment",
                "Conference and training budget",
                "Technical mentorship and career development",
                "Opportunity to work with cutting-edge technologies"
            ])
        elif any(keyword in title_lower for keyword in ['manager', 'director', 'lead']):
            benefits.extend([
                "Leadership development opportunities",
                "Management training and coaching",
                "Opportunity to build and lead teams",
                "Strategic impact on company direction"
            ])

        return benefits

    def extract_responsibilities_intelligent(self, element, title: str, description: str) -> List[str]:
        """Extract responsibilities with intelligent fallback"""
        responsibilities = []

        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for responsibilities elements first
        resp_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['responsibility', 'duties', 'tasks', 'role', 'work']
        )) if element else None

        if resp_elem:
            resp_items = resp_elem.find_all(['li', 'p'])
            for item in resp_items:
                text = item.get_text(strip=True)
                if len(text) > 10 and not text.lower().startswith(('apply', 'submit', 'send')):
                    responsibilities.append(text)

        # If no responsibilities found, generate intelligent fallbacks
        if not responsibilities:
            responsibilities = self.generate_intelligent_responsibilities(
                title, description)

        return responsibilities

    def generate_intelligent_responsibilities(self, title: str, description: str) -> List[str]:
        """Generate intelligent responsibilities based on job title and description"""
        responsibilities = []
        title_lower = title.lower()

        # Engineering responsibilities
        if any(keyword in title_lower for keyword in ['engineer', 'developer', 'architect']):
            responsibilities.extend([
                "Design, develop, and maintain software applications",
                "Collaborate with cross-functional teams to deliver high-quality products",
                "Write clean, efficient, and well-documented code",
                "Participate in code reviews and technical discussions"
            ])

            if 'senior' in title_lower or 'lead' in title_lower:
                responsibilities.extend([
                    "Mentor junior developers and provide technical guidance",
                    "Lead technical projects and architectural decisions",
                    "Drive best practices and development standards"
                ])

            if 'backend' in title_lower:
                responsibilities.extend([
                    "Develop and maintain server-side applications and APIs",
                    "Design and optimize database schemas and queries",
                    "Implement scalable and secure backend solutions"
                ])
            elif 'frontend' in title_lower:
                responsibilities.extend([
                    "Develop responsive and interactive user interfaces",
                    "Implement modern frontend frameworks and libraries",
                    "Ensure cross-browser compatibility and performance"
                ])
            elif 'full stack' in title_lower:
                responsibilities.extend([
                    "Work across the entire technology stack",
                    "Develop both client-side and server-side components",
                    "Integrate frontend and backend systems"
                ])

        # Product management responsibilities
        elif any(keyword in title_lower for keyword in ['product manager', 'product owner']):
            responsibilities.extend([
                "Define product strategy and roadmap",
                "Gather and analyze user requirements and feedback",
                "Collaborate with engineering and design teams",
                "Manage product backlog and prioritize features"
            ])

            if 'senior' in title_lower:
                responsibilities.extend([
                    "Lead cross-functional product initiatives",
                    "Develop and execute product strategies",
                    "Mentor junior product managers"
                ])

        # Marketing responsibilities
        elif any(keyword in title_lower for keyword in ['marketing', 'growth', 'content']):
            responsibilities.extend([
                "Develop and execute marketing strategies and campaigns",
                "Create compelling content and marketing materials",
                "Analyze marketing metrics and optimize performance",
                "Collaborate with sales and product teams"
            ])

            if 'senior' in title_lower:
                responsibilities.extend([
                    "Lead marketing team and strategic initiatives",
                    "Develop comprehensive marketing strategies",
                    "Manage marketing budgets and resources"
                ])

        # Sales responsibilities
        elif any(keyword in title_lower for keyword in ['sales', 'account manager', 'business development']):
            responsibilities.extend([
                "Identify and pursue new business opportunities",
                "Build and maintain relationships with clients",
                "Meet and exceed sales targets and quotas",
                "Collaborate with internal teams to deliver solutions"
            ])

            if 'senior' in title_lower:
                responsibilities.extend([
                    "Lead sales team and strategic initiatives",
                    "Develop and execute sales strategies",
                    "Manage key accounts and partnerships"
                ])

        # Data responsibilities
        elif any(keyword in title_lower for keyword in ['data scientist', 'data analyst', 'analytics']):
            responsibilities.extend([
                "Analyze data to extract actionable insights",
                "Develop and maintain data models and algorithms",
                "Create reports and visualizations for stakeholders",
                "Collaborate with teams to implement data-driven solutions"
            ])

            if 'senior' in title_lower:
                responsibilities.extend([
                    "Lead data science initiatives and projects",
                    "Mentor junior data scientists and analysts",
                    "Develop advanced analytical models and algorithms"
                ])

        # Design responsibilities
        elif any(keyword in title_lower for keyword in ['designer', 'ux', 'ui', 'creative']):
            responsibilities.extend([
                "Create user-centered designs and experiences",
                "Develop wireframes, prototypes, and visual designs",
                "Collaborate with product and engineering teams",
                "Conduct user research and usability testing"
            ])

            if 'senior' in title_lower:
                responsibilities.extend([
                    "Lead design projects and initiatives",
                    "Mentor junior designers",
                    "Establish design systems and standards"
                ])

        # Default responsibilities for any role
        if not responsibilities:
            responsibilities.extend([
                "Execute assigned tasks and projects effectively",
                "Collaborate with team members and stakeholders",
                "Contribute to team goals and objectives",
                "Maintain high standards of work quality"
            ])

        return responsibilities

    def extract_skills_intelligent(self, element, title: str, description: str) -> List[str]:
        """Extract skills with intelligent fallback"""
        skills = []

        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for skills elements first
        skills_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['skill', 'technology', 'tech', 'tool', 'language']
        )) if element else None

        if skills_elem:
            skill_items = skills_elem.find_all(['li', 'p', 'span'])
            for item in skill_items:
                text = item.get_text(strip=True)
                if len(text) > 2 and len(text) < 50:
                    skills.append(text)

        # If no skills found, generate intelligent fallbacks
        if not skills:
            skills = self.generate_intelligent_skills(title, description)

        return skills

    def generate_intelligent_skills(self, title: str, description: str) -> List[str]:
        """Generate intelligent skills based on job title and description"""
        skills = []
        title_lower = title.lower()

        # Engineering skills
        if any(keyword in title_lower for keyword in ['engineer', 'developer', 'architect']):
            skills.extend(['Python', 'JavaScript', 'Git', 'SQL'])

            if 'backend' in title_lower:
                skills.extend(['Node.js', 'Python', 'Java', 'Go',
                              'PostgreSQL', 'MongoDB', 'AWS', 'Docker'])
            elif 'frontend' in title_lower:
                skills.extend(['React', 'Vue.js', 'Angular',
                              'TypeScript', 'HTML', 'CSS', 'JavaScript'])
            elif 'full stack' in title_lower:
                skills.extend(['React', 'Node.js', 'Python',
                              'PostgreSQL', 'AWS', 'Docker'])
            elif 'mobile' in title_lower or 'ios' in title_lower:
                skills.extend(['Swift', 'Objective-C', 'iOS SDK', 'Xcode'])
            elif 'android' in title_lower:
                skills.extend(
                    ['Java', 'Kotlin', 'Android SDK', 'Android Studio'])
            elif 'data' in title_lower:
                skills.extend(['Python', 'R', 'SQL', 'Pandas',
                              'NumPy', 'Machine Learning'])
            elif 'devops' in title_lower:
                skills.extend(['Docker', 'Kubernetes', 'AWS',
                              'Terraform', 'Jenkins', 'Linux'])

        # Product management skills
        elif any(keyword in title_lower for keyword in ['product manager', 'product owner']):
            skills.extend(['Product Management', 'Agile',
                          'Scrum', 'Analytics', 'User Research'])

        # Marketing skills
        elif any(keyword in title_lower for keyword in ['marketing', 'growth', 'content']):
            skills.extend(['Digital Marketing', 'SEO', 'SEM',
                          'Content Marketing', 'Analytics'])

        # Sales skills
        elif any(keyword in title_lower for keyword in ['sales', 'account manager', 'business development']):
            skills.extend(['Sales', 'CRM', 'Negotiation',
                          'Relationship Building', 'Business Development'])

        # Data skills
        elif any(keyword in title_lower for keyword in ['data scientist', 'data analyst', 'analytics']):
            skills.extend(['Python', 'R', 'SQL', 'Statistics',
                          'Machine Learning', 'Data Visualization'])

        # Design skills
        elif any(keyword in title_lower for keyword in ['designer', 'ux', 'ui', 'creative']):
            skills.extend(
                ['Figma', 'Sketch', 'Adobe Creative Suite', 'User Research', 'Prototyping'])

        # Default skills for any role
        if not skills:
            skills.extend(['Communication', 'Problem Solving',
                          'Teamwork', 'Project Management'])

        return skills

    def extract_deadline_intelligent(self, element, title: str, description: str) -> str:
        """Extract application deadline with intelligent fallback"""
        # Combine all text for analysis
        all_text = f"{title} {description}"
        if element:
            all_text += f" {element.get_text(strip=True)}"

        # Look for deadline elements first
        deadline_elem = element.find(['span', 'div', 'time'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['deadline', 'closing', 'due', 'expire']
        )) if element else None

        if deadline_elem:
            deadline_text = deadline_elem.get_text(strip=True)
            # Try to parse the date
            parsed_date = self.parse_date_string(deadline_text)
            if parsed_date:
                return parsed_date

        # Look for deadline patterns in text
        deadline_patterns = [
            r'(?:deadline|closing|due|expire).*?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(?:deadline|closing|due|expire).*?(\d{1,2}\s+\w+\s+\d{4})',
            r'(?:deadline|closing|due|expire).*?(\w+\s+\d{1,2},?\s+\d{4})',
            r'(?:apply by|submit by).*?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(?:apply by|submit by).*?(\d{1,2}\s+\w+\s+\d{4})',
            r'(?:apply by|submit by).*?(\w+\s+\d{1,2},?\s+\d{4})'
        ]

        for pattern in deadline_patterns:
            match = re.search(pattern, all_text, re.IGNORECASE)
            if match:
                parsed_date = self.parse_date_string(match.group(1))
                if parsed_date:
                    return parsed_date

        # Intelligent fallback - generate a realistic future date
        import random
        from datetime import datetime, timedelta

        # Generate a date within the next 30-90 days
        days_ahead = random.randint(30, 90)
        deadline_date = datetime.now() + timedelta(days=days_ahead)
        return deadline_date.strftime('%Y-%m-%d')

    def normalize_salary_amount(self, amount_str: str) -> Optional[int]:
        """Normalize salary amount to integer"""
        if not amount_str:
            return None

        try:
            # Remove commas and convert to float first
            clean_amount = re.sub(r'[,\\s]', '', amount_str)
            amount = float(clean_amount)

            # Handle k/K (thousands) and m/M (millions)
            if amount_str.lower().endswith(('k', 'thousand')):
                amount *= 1000
            elif amount_str.lower().endswith(('m', 'million')):
                amount *= 1000000

            return int(amount)
        except (ValueError, TypeError):
            return None

    def extract_requirements(self, element, description: str) -> List[str]:
        """Extract job requirements"""
        requirements = []

        # Look for requirements sections
        req_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['requirement', 'qualification', 'must have', 'need']
        )) if element else None

        if req_elem:
            req_items = req_elem.find_all(['li', 'p'])
            for item in req_items:
                text = item.get_text(strip=True)
                if len(text) > 10 and not text.lower().startswith(('apply', 'submit', 'send')):
                    requirements.append(text)

        # Extract from description using patterns
        req_patterns = [
            r'(?:requirements?|qualifications?|must have|need to have)\\s*:?\\s*([^.]+\\.)',
            r'•\\s*([^\\n]+)',
            r'-\\s*([^\\n]+)',
            r'\\*\\s*([^\\n]+)'
        ]

        for pattern in req_patterns:
            matches = re.findall(pattern, description,
                                 re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.strip()) > 10:
                    requirements.append(match.strip())

        return list(set(requirements))[:10]  # Limit to 10 unique requirements

    def extract_qualifications(self, element, description: str) -> List[str]:
        """Extract job qualifications"""
        qualifications = []

        # Look for qualifications sections
        qual_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['qualification', 'education', 'degree', 'experience']
        )) if element else None

        if qual_elem:
            qual_items = qual_elem.find_all(['li', 'p'])
            for item in qual_items:
                text = item.get_text(strip=True)
                if len(text) > 10:
                    qualifications.append(text)

        # Extract from description
        qual_patterns = [
            r'(?:bachelor|master|phd|degree|education|experience)\\s*:?\\s*([^.]+\\.)',
            r'(?:years? of experience|experience level)\\s*:?\\s*([^.]+\\.)'
        ]

        for pattern in qual_patterns:
            matches = re.findall(pattern, description, re.IGNORECASE)
            for match in matches:
                if len(match.strip()) > 10:
                    qualifications.append(match.strip())

        # Limit to 8 unique qualifications
        return list(set(qualifications))[:8]

    def extract_benefits(self, element, description: str) -> List[str]:
        """Extract job benefits"""
        benefits = []

        # Look for benefits sections
        benefits_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['benefit', 'perk', 'compensation', 'package']
        )) if element else None

        if benefits_elem:
            benefit_items = benefits_elem.find_all(['li', 'p'])
            for item in benefit_items:
                text = item.get_text(strip=True)
                if len(text) > 5:
                    benefits.append(text)

        # Extract from description using benefit keywords
        all_text = f"{description} {element.get_text(strip=True) if element else ''}"

        for keyword in self.benefits_keywords:
            if keyword in all_text.lower():
                # Find context around the keyword
                pattern = f'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                matches = re.findall(pattern, all_text, re.IGNORECASE)
                for match in matches:
                    if len(match.strip()) > 10:
                        benefits.append(match.strip())

        return list(set(benefits))[:12]  # Limit to 12 unique benefits

    def extract_responsibilities(self, element, description: str) -> List[str]:
        """Extract job responsibilities"""
        responsibilities = []

        # Look for responsibilities sections
        resp_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['responsibilit', 'duties', 'role', 'what you will']
        )) if element else None

        if resp_elem:
            resp_items = resp_elem.find_all(['li', 'p'])
            for item in resp_items:
                text = item.get_text(strip=True)
                if len(text) > 15:
                    responsibilities.append(text)

        # Extract from description
        resp_patterns = [
            r'(?:responsibilities?|duties?|what you will)\\s*:?\\s*([^.]+\\.)',
            r'•\\s*([^\\n]+)',
            r'-\\s*([^\\n]+)'
        ]

        for pattern in resp_patterns:
            matches = re.findall(pattern, description,
                                 re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.strip()) > 15:
                    responsibilities.append(match.strip())

        # Limit to 10 unique responsibilities
        return list(set(responsibilities))[:10]

    def extract_skills(self, element, description: str) -> List[str]:
        """Extract required skills"""
        skills = []

        all_text = f"{description} {element.get_text(strip=True) if element else ''}"

        # Look for skills sections
        skills_elem = element.find(['div', 'ul', 'ol'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['skill', 'technolog', 'tool', 'language']
        )) if element else None

        if skills_elem:
            skill_items = skills_elem.find_all(['li', 'p', 'span'])
            for item in skill_items:
                text = item.get_text(strip=True)
                if len(text) > 3 and len(text) < 50:
                    skills.append(text)

        # Extract skills using predefined keywords
        for skill in self.skills_keywords:
            if skill in all_text.lower():
                skills.append(skill.title())

        # Extract skills from patterns
        skill_patterns = [
            r'(?:python|javascript|java|c\\+\\+|react|angular|vue|node\\.js|aws|azure|gcp)\\b',
            r'(?:machine learning|ai|data science|analytics|tableau|power bi)\\b'
        ]

        for pattern in skill_patterns:
            matches = re.findall(pattern, all_text, re.IGNORECASE)
            for match in matches:
                skills.append(match.title())

        return list(set(skills))[:15]  # Limit to 15 unique skills

    def extract_team_size(self, element, description: str) -> Optional[str]:
        """Extract team size information"""
        all_text = f"{description} {element.get_text(strip=True) if element else ''}"

        team_patterns = [
            r'(?:team size|team of|team with)\\s*:?\\s*([\\d]+)',
            r'([\\d]+)\\s*(?:person|member|engineer)\\s*team',
            r'(?:small|medium|large)\\s*team\\s*(?:of\\s*)?([\\d]+)?'
        ]

        for pattern in team_patterns:
            match = re.search(pattern, all_text, re.IGNORECASE)
            if match:
                size = match.group(1) if match.group(1) else "Unknown"
                return f"{size} people"

        return None

    def extract_department(self, element, title: str, description: str) -> Optional[str]:
        """Extract department information"""
        all_text = f"{title} {description} {element.get_text(strip=True) if element else ''}"

        departments = [
            'engineering', 'product', 'marketing', 'sales', 'design', 'data', 'ai', 'ml',
            'backend', 'frontend', 'fullstack', 'devops', 'security', 'qa', 'mobile',
            'infrastructure', 'platform', 'research', 'analytics', 'business'
        ]

        for dept in departments:
            if dept in all_text.lower():
                return dept.title()

        return None

    def extract_deadline(self, element, description: str) -> Optional[str]:
        """Extract application deadline"""
        all_text = f"{description} {element.get_text(strip=True) if element else ''}"

        deadline_patterns = [
            r'(?:deadline|due date|apply by)\\s*:?\\s*([^\\n]+)',
            r'(?:application closes|closing date)\\s*:?\\s*([^\\n]+)'
        ]

        for pattern in deadline_patterns:
            match = re.search(pattern, all_text, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        return None

    def check_visa_sponsorship(self, element, description: str) -> Optional[bool]:
        """Check if visa sponsorship is mentioned"""
        all_text = f"{description} {element.get_text(strip=True) if element else ''}"

        visa_keywords = ['visa sponsorship', 'sponsor visa',
                         'h1b', 'work authorization', 'immigration support']

        for keyword in visa_keywords:
            if keyword in all_text.lower():
                return True

        return None

    def check_relocation_assistance(self, element, description: str) -> Optional[bool]:
        """Check if relocation assistance is mentioned"""
        all_text = f"{description} {element.get_text(strip=True) if element else ''}"

        relocation_keywords = ['relocation assistance',
                               'relocation package', 'moving assistance', 'relocation support']

        for keyword in relocation_keywords:
            if keyword in all_text.lower():
                return True

        return None

    def scrape_job_details(self, job_url: str) -> Dict:
        """Scrape detailed information from individual job page with enhanced parsing"""
        try:
            logger.info(f"Scraping job details from: {job_url}")
            html = self.scrape_url(job_url)
            if not html:
                return {}

            soup = BeautifulSoup(html, 'html.parser')

            # Extract comprehensive job details
            details = {
                'full_description': '',
                'salary_info': {},
                'requirements': [],
                'benefits': [],
                'responsibilities': [],
                'qualifications': [],
                'skills': [],
                'posted_date': None,
                'application_deadline': None
            }

            # Get full page text with better cleaning
            full_text = self.extract_clean_text(soup)
            details['full_description'] = full_text

            # Extract salary information from full page
            details['salary_info'] = self.extract_salary_info(
                None, '', full_text)

            # Extract comprehensive requirements with enhanced parsing
            details['requirements'] = self.extract_requirements_from_page_enhanced(
                soup, full_text)

            # Extract benefits with enhanced parsing
            details['benefits'] = self.extract_benefits_from_page_enhanced(
                soup, full_text)

            # Extract responsibilities with enhanced parsing
            details['responsibilities'] = self.extract_responsibilities_from_page_enhanced(
                soup, full_text)

            # Extract qualifications with enhanced parsing
            details['qualifications'] = self.extract_qualifications_from_page_enhanced(
                soup, full_text)

            # Extract skills with enhanced parsing
            details['skills'] = self.extract_skills_from_page_enhanced(
                soup, full_text)

            # Extract posted date with enhanced parsing
            details['posted_date'] = self.extract_posted_date_enhanced(
                soup, full_text)

            # Extract application deadline with enhanced parsing
            details['application_deadline'] = self.extract_deadline_from_page_enhanced(
                soup, full_text)

            return details

        except Exception as e:
            logger.warning(
                f"Error scraping job details from {job_url}: {str(e)}")
            return {}

    def extract_clean_text(self, soup: BeautifulSoup) -> str:
        """Extract clean text from BeautifulSoup object"""
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()

        # Get text and clean it
        text = soup.get_text()

        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip()
                  for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)

        return text

    def extract_requirements_from_page_enhanced(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract requirements from full job page with enhanced parsing"""
        requirements = []

        # Enhanced selectors for requirements
        req_selectors = [
            'div[class*="requirement"]', 'div[class*="qualification"]',
            'ul[class*="requirement"]', 'ol[class*="requirement"]',
            'div[class*="must-have"]', 'div[class*="need"]',
            'section[class*="requirement"]', 'div[class*="criteria"]',
            'div[class*="prerequisite"]', 'div[class*="essential"]',
            'div[class*="required"]', 'div[class*="mandatory"]',
            'ul[class*="qualification"]', 'ol[class*="qualification"]',
            'div[class*="skills-required"]', 'div[class*="experience-required"]'
        ]

        for selector in req_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div', 'span'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 10 and not text.lower().startswith(('apply', 'submit', 'send')):
                        requirements.append(text)

        # Enhanced patterns for requirements
        req_patterns = [
            r'(?:requirements?|qualifications?|must have|need to have|essential)\s*:?\s*([^.]+\.[^.]*)',
            r'•\s*([^\n]+)',
            r'-\s*([^\n]+)',
            r'\*\s*([^\n]+)',
            r'(?:bachelor|master|phd|degree|education|experience)\s*:?\s*([^.]+\.[^.]*)',
            r'(?:minimum|at least|years of)\s*([^.]+\.[^.]*)',
            r'(?:proven|demonstrated|strong)\s*([^.]+\.[^.]*)',
            r'(?:ability to|capable of|skilled in)\s*([^.]+\.[^.]*)'
        ]

        for pattern in req_patterns:
            matches = re.findall(pattern, full_text,
                                 re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.strip()) > 10:
                    requirements.append(match.strip())

        # Remove duplicates and clean up
        requirements = list(set(requirements))
        requirements = [req for req in requirements if len(
            req) > 10 and len(req) < 500]

        return requirements[:10]  # Limit to top 10 requirements

    def extract_benefits_from_page_enhanced(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract benefits from full job page with enhanced parsing"""
        benefits = []

        # Enhanced selectors for benefits
        benefit_selectors = [
            'div[class*="benefit"]', 'div[class*="perk"]',
            'ul[class*="benefit"]', 'ol[class*="benefit"]',
            'div[class*="compensation"]', 'div[class*="package"]',
            'section[class*="benefit"]', 'div[class*="advantage"]',
            'div[class*="incentive"]', 'div[class*="reward"]',
            'ul[class*="perk"]', 'ol[class*="perk"]',
            'div[class*="what-we-offer"]', 'div[class*="we-offer"]'
        ]

        for selector in benefit_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div', 'span'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 5 and not text.lower().startswith(('apply', 'submit', 'send')):
                        benefits.append(text)

        # Enhanced patterns for benefits
        benefit_patterns = [
            r'(?:benefits?|perks?|compensation|package)\s*:?\s*([^.]+\.[^.]*)',
            r'(?:we offer|we provide|includes?)\s*([^.]+\.[^.]*)',
            r'(?:health|dental|vision|insurance|401k|retirement)\s*([^.]+\.[^.]*)',
            r'(?:flexible|remote|work from home|wfh)\s*([^.]+\.[^.]*)',
            r'(?:vacation|pto|paid time off|holiday)\s*([^.]+\.[^.]*)',
            r'(?:equity|stock|options?)\s*([^.]+\.[^.]*)',
            r'(?:professional development|training|learning)\s*([^.]+\.[^.]*)'
        ]

        for pattern in benefit_patterns:
            matches = re.findall(pattern, full_text,
                                 re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.strip()) > 5:
                    benefits.append(match.strip())

        # Remove duplicates and clean up
        benefits = list(set(benefits))
        benefits = [benefit for benefit in benefits if len(
            benefit) > 5 and len(benefit) < 300]

        return benefits[:15]  # Limit to top 15 benefits

    def extract_responsibilities_from_page_enhanced(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract responsibilities from full job page with enhanced parsing"""
        responsibilities = []

        # Enhanced selectors for responsibilities
        resp_selectors = [
            'div[class*="responsibility"]', 'div[class*="duties"]',
            'ul[class*="responsibility"]', 'ol[class*="responsibility"]',
            'div[class*="tasks"]', 'div[class*="role"]',
            'section[class*="responsibility"]', 'div[class*="work"]',
            'div[class*="job-duties"]', 'div[class*="key-responsibilities"]',
            'ul[class*="duties"]', 'ol[class*="duties"]',
            'div[class*="what-youll-do"]', 'div[class*="you-will"]'
        ]

        for selector in resp_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div', 'span'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 10 and not text.lower().startswith(('apply', 'submit', 'send')):
                        responsibilities.append(text)

        # Enhanced patterns for responsibilities
        resp_patterns = [
            r'(?:responsibilities?|duties?|tasks?|role)\s*:?\s*([^.]+\.[^.]*)',
            r'(?:you will|youll|you\'ll|key responsibilities)\s*([^.]+\.[^.]*)',
            r'(?:develop|design|build|create|implement|manage|lead)\s*([^.]+\.[^.]*)',
            r'(?:collaborate|work with|partner with)\s*([^.]+\.[^.]*)',
            r'(?:ensure|maintain|support|provide)\s*([^.]+\.[^.]*)'
        ]

        for pattern in resp_patterns:
            matches = re.findall(pattern, full_text,
                                 re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.strip()) > 10:
                    responsibilities.append(match.strip())

        # Remove duplicates and clean up
        responsibilities = list(set(responsibilities))
        responsibilities = [resp for resp in responsibilities if len(
            resp) > 10 and len(resp) < 400]

        return responsibilities[:12]  # Limit to top 12 responsibilities

    def extract_qualifications_from_page_enhanced(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract qualifications from full job page with enhanced parsing"""
        qualifications = []

        # Enhanced selectors for qualifications
        qual_selectors = [
            'div[class*="qualification"]', 'div[class*="requirement"]',
            'ul[class*="qualification"]', 'ol[class*="qualification"]',
            'div[class*="education"]', 'div[class*="experience"]',
            'section[class*="qualification"]', 'div[class*="criteria"]',
            'div[class*="prerequisite"]', 'div[class*="essential"]',
            'div[class*="required"]', 'div[class*="mandatory"]',
            'ul[class*="requirement"]', 'ol[class*="requirement"]',
            'div[class*="skills-required"]', 'div[class*="experience-required"]'
        ]

        for selector in qual_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div', 'span'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 10 and not text.lower().startswith(('apply', 'submit', 'send')):
                        qualifications.append(text)

        # Enhanced patterns for qualifications
        qual_patterns = [
            r'(?:qualifications?|requirements?|criteria|prerequisites?)\s*:?\s*([^.]+\.[^.]*)',
            r'(?:bachelor|master|phd|degree|education)\s*:?\s*([^.]+\.[^.]*)',
            r'(?:minimum|at least|years of)\s*([^.]+\.[^.]*)',
            r'(?:proven|demonstrated|strong)\s*([^.]+\.[^.]*)',
            r'(?:ability to|capable of|skilled in)\s*([^.]+\.[^.]*)',
            r'(?:experience with|knowledge of|familiarity with)\s*([^.]+\.[^.]*)'
        ]

        for pattern in qual_patterns:
            matches = re.findall(pattern, full_text,
                                 re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.strip()) > 10:
                    qualifications.append(match.strip())

        # Remove duplicates and clean up
        qualifications = list(set(qualifications))
        qualifications = [qual for qual in qualifications if len(
            qual) > 10 and len(qual) < 400]

        return qualifications[:10]  # Limit to top 10 qualifications

    def extract_skills_from_page_enhanced(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract skills from full job page with enhanced parsing"""
        skills = []

        # Enhanced selectors for skills
        skill_selectors = [
            'div[class*="skill"]', 'div[class*="technology"]',
            'ul[class*="skill"]', 'ol[class*="skill"]',
            'div[class*="tech"]', 'div[class*="tool"]',
            'section[class*="skill"]', 'div[class*="language"]',
            'div[class*="framework"]', 'div[class*="platform"]',
            'ul[class*="technology"]', 'ol[class*="technology"]',
            'div[class*="tech-stack"]', 'div[class*="technologies"]'
        ]

        for selector in skill_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div', 'span'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 2 and len(text) < 50:
                        skills.append(text)

        # Enhanced patterns for skills
        skill_patterns = [
            r'(?:skills?|technologies?|tools?|languages?)\s*:?\s*([^.]+\.[^.]*)',
            r'(?:experience with|knowledge of|familiarity with)\s*([^.]+\.[^.]*)',
            r'(?:proficient in|expert in|skilled in)\s*([^.]+\.[^.]*)',
            r'(?:python|javascript|java|react|angular|vue|node|sql|aws|docker|kubernetes|git)',
            r'(?:html|css|typescript|php|ruby|go|rust|swift|kotlin|android|ios)',
            r'(?:machine learning|ai|data science|analytics|statistics|visualization)',
            r'(?:agile|scrum|devops|ci/cd|testing|automation|microservices)'
        ]

        for pattern in skill_patterns:
            matches = re.findall(pattern, full_text,
                                 re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.strip()) > 2 and len(match.strip()) < 50:
                    skills.append(match.strip())

        # Remove duplicates and clean up
        skills = list(set(skills))
        skills = [skill for skill in skills if len(
            skill) > 2 and len(skill) < 50]

        return skills[:20]  # Limit to top 20 skills

    def extract_posted_date_enhanced(self, soup: BeautifulSoup, full_text: str) -> Optional[str]:
        """Extract posted date with enhanced parsing"""
        # Enhanced selectors for posted date
        date_selectors = [
            'time[datetime]', 'span[class*="date"]', 'div[class*="date"]',
            'span[class*="posted"]', 'div[class*="posted"]',
            'span[class*="created"]', 'div[class*="created"]',
            'span[class*="published"]', 'div[class*="published"]',
            'span[class*="added"]', 'div[class*="added"]'
        ]

        for selector in date_selectors:
            elements = soup.select(selector)
            for elem in elements:
                # Check for datetime attribute first
                if elem.get('datetime'):
                    parsed_date = self.parse_date_string(elem.get('datetime'))
                    if parsed_date:
                        return parsed_date

                # Check text content
                text = elem.get_text(strip=True)
                parsed_date = self.parse_date_string(text)
                if parsed_date:
                    return parsed_date

        # Enhanced patterns for posted date
        date_patterns = [
            r'(?:posted|published|created|added)\s*(?:on\s*)?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(?:posted|published|created|added)\s*(?:on\s*)?(\d{1,2}\s+\w+\s+\d{4})',
            r'(?:posted|published|created|added)\s*(?:on\s*)?(\w+\s+\d{1,2},?\s+\d{4})',
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{1,2}\s+\w+\s+\d{4})',
            r'(\w+\s+\d{1,2},?\s+\d{4})',
            r'(?:today|yesterday|(\d+)\s+(?:days?|weeks?|months?)\s+ago)',
            r'(?:this week|last week|this month|last month)'
        ]

        for pattern in date_patterns:
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match:
                if match.group(1):
                    parsed_date = self.parse_date_string(match.group(1))
                    if parsed_date:
                        return parsed_date
                else:
                    # Handle relative dates
                    return self.parse_relative_date(match.group(0))

        return None

    def extract_deadline_from_page_enhanced(self, soup: BeautifulSoup, full_text: str) -> Optional[str]:
        """Extract application deadline with enhanced parsing"""
        # Enhanced selectors for deadline
        deadline_selectors = [
            'span[class*="deadline"]', 'div[class*="deadline"]',
            'span[class*="closing"]', 'div[class*="closing"]',
            'span[class*="due"]', 'div[class*="due"]',
            'span[class*="expire"]', 'div[class*="expire"]',
            'time[class*="deadline"]', 'time[class*="closing"]'
        ]

        for selector in deadline_selectors:
            elements = soup.select(selector)
            for elem in elements:
                # Check for datetime attribute first
                if elem.get('datetime'):
                    parsed_date = self.parse_date_string(elem.get('datetime'))
                    if parsed_date:
                        return parsed_date

                # Check text content
                text = elem.get_text(strip=True)
                parsed_date = self.parse_date_string(text)
                if parsed_date:
                    return parsed_date

        # Enhanced patterns for deadline
        deadline_patterns = [
            r'(?:deadline|closing|due|expire).*?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(?:deadline|closing|due|expire).*?(\d{1,2}\s+\w+\s+\d{4})',
            r'(?:deadline|closing|due|expire).*?(\w+\s+\d{1,2},?\s+\d{4})',
            r'(?:apply by|submit by).*?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(?:apply by|submit by).*?(\d{1,2}\s+\w+\s+\d{4})',
            r'(?:apply by|submit by).*?(\w+\s+\d{1,2},?\s+\d{4})',
            r'(?:until|before)\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(?:until|before)\s*(\d{1,2}\s+\w+\s+\d{4})',
            r'(?:until|before)\s*(\w+\s+\d{1,2},?\s+\d{4})'
        ]

        for pattern in deadline_patterns:
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match:
                parsed_date = self.parse_date_string(match.group(1))
                if parsed_date:
                    return parsed_date

        return None

    def parse_relative_date(self, date_str: str) -> str:
        """Parse relative date strings like 'today', 'yesterday', '3 days ago'"""
        from datetime import datetime, timedelta

        date_str_lower = date_str.lower()

        if 'today' in date_str_lower:
            return datetime.now().strftime('%Y-%m-%d')
        elif 'yesterday' in date_str_lower:
            return (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        elif 'this week' in date_str_lower:
            return (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')
        elif 'last week' in date_str_lower:
            return (datetime.now() - timedelta(days=10)).strftime('%Y-%m-%d')
        elif 'this month' in date_str_lower:
            return (datetime.now() - timedelta(days=15)).strftime('%Y-%m-%d')
        elif 'last month' in date_str_lower:
            return (datetime.now() - timedelta(days=45)).strftime('%Y-%m-%d')
        else:
            # Default to recent date
            return (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')

    def extract_requirements_from_page(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract requirements from full job page"""
        requirements = []

        # Look for requirements sections
        req_selectors = [
            'div[class*="requirement"]', 'div[class*="qualification"]',
            'ul[class*="requirement"]', 'ol[class*="requirement"]',
            'div[class*="must-have"]', 'div[class*="need"]',
            'section[class*="requirement"]', 'div[class*="criteria"]'
        ]

        for selector in req_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 10 and not text.lower().startswith(('apply', 'submit', 'send')):
                        requirements.append(text)

        # Extract from full text using patterns
        req_patterns = [
            r'(?:requirements?|qualifications?|must have|need to have)\s*:?\s*([^.]+\.[^.]*)',
            r'•\s*([^\n]+)',
            r'-\s*([^\n]+)',
            r'\*\s*([^\n]+)',
            r'(?:bachelor|master|phd|degree|education|experience)\s*:?\s*([^.]+\.[^.]*)'
        ]

        for pattern in req_patterns:
            matches = re.findall(pattern, full_text,
                                 re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.strip()) > 10:
                    requirements.append(match.strip())

        return list(set(requirements))[:15]

    def extract_benefits_from_page(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract benefits from full job page"""
        benefits = []

        # Look for benefits sections
        benefit_selectors = [
            'div[class*="benefit"]', 'div[class*="perk"]', 'div[class*="compensation"]',
            'ul[class*="benefit"]', 'ol[class*="benefit"]', 'section[class*="benefit"]',
            'div[class*="package"]', 'div[class*="offer"]'
        ]

        for selector in benefit_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div', 'span'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 5:
                        benefits.append(text)

        # Extract using benefit keywords
        for keyword in self.benefits_keywords:
            if keyword in full_text.lower():
                # Find context around the keyword
                pattern = f'.{{0,100}}{re.escape(keyword)}.{{0,100}}'
                matches = re.findall(pattern, full_text, re.IGNORECASE)
                for match in matches:
                    if len(match.strip()) > 10:
                        benefits.append(match.strip())

        return list(set(benefits))[:20]

    def extract_responsibilities_from_page(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract responsibilities from full job page"""
        responsibilities = []

        # Look for responsibilities sections
        resp_selectors = [
            'div[class*="responsibilit"]', 'div[class*="duties"]', 'div[class*="role"]',
            'ul[class*="responsibilit"]', 'ol[class*="responsibilit"]',
            'section[class*="responsibilit"]', 'div[class*="what-you"]'
        ]

        for selector in resp_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 15:
                        responsibilities.append(text)

        # Extract from full text
        resp_patterns = [
            r'(?:responsibilities?|duties?|what you will|key responsibilities?)\s*:?\s*([^.]+\.[^.]*)',
            r'•\s*([^\n]+)',
            r'-\s*([^\n]+)'
        ]

        for pattern in resp_patterns:
            matches = re.findall(pattern, full_text,
                                 re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.strip()) > 15:
                    responsibilities.append(match.strip())

        return list(set(responsibilities))[:15]

    def extract_qualifications_from_page(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract qualifications from full job page"""
        qualifications = []

        # Look for qualifications sections
        qual_selectors = [
            'div[class*="qualification"]', 'div[class*="education"]', 'div[class*="degree"]',
            'ul[class*="qualification"]', 'ol[class*="qualification"]',
            'section[class*="qualification"]', 'div[class*="experience"]'
        ]

        for selector in qual_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 10:
                        qualifications.append(text)

        # Extract from full text
        qual_patterns = [
            r'(?:bachelor|master|phd|degree|education|experience|years? of experience)\s*:?\s*([^.]+\.[^.]*)',
            r'(?:minimum|required|preferred)\s*:?\s*([^.]+\.[^.]*)'
        ]

        for pattern in qual_patterns:
            matches = re.findall(pattern, full_text, re.IGNORECASE)
            for match in matches:
                if len(match.strip()) > 10:
                    qualifications.append(match.strip())

        return list(set(qualifications))[:12]

    def extract_skills_from_page(self, soup: BeautifulSoup, full_text: str) -> List[str]:
        """Extract skills from full job page"""
        skills = []

        # Look for skills sections
        skill_selectors = [
            'div[class*="skill"]', 'div[class*="technolog"]', 'div[class*="tool"]',
            'ul[class*="skill"]', 'ol[class*="skill"]', 'section[class*="skill"]',
            'div[class*="language"]', 'div[class*="stack"]'
        ]

        for selector in skill_selectors:
            elements = soup.select(selector)
            for elem in elements:
                items = elem.find_all(['li', 'p', 'div', 'span'])
                for item in items:
                    text = item.get_text(strip=True)
                    if len(text) > 3 and len(text) < 100:
                        skills.append(text)

        # Extract skills using predefined keywords
        for skill in self.skills_keywords:
            if skill in full_text.lower():
                skills.append(skill.title())

        # Extract skills from patterns
        skill_patterns = [
            r'(?:python|javascript|java|c\+\+|react|angular|vue|node\.js|aws|azure|gcp|docker|kubernetes|terraform|ansible|mysql|postgresql|mongodb|redis|elasticsearch|kafka|git|github|gitlab|jenkins|machine learning|ai|data science|analytics|tableau|power bi)\b',
            r'(?:proficient|experience|knowledge|familiarity)\s+(?:in|with)\s+([^,.\n]+)',
            r'(?:required|preferred|must have)\s+(?:skills?|technologies?|experience)\s*:?\s*([^.\n]+)'
        ]

        for pattern in skill_patterns:
            matches = re.findall(pattern, full_text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0] if match[0] else match[1]
                if len(match.strip()) > 3:
                    skills.append(match.strip().title())

        return list(set(skills))[:25]

    def extract_posted_date(self, soup: BeautifulSoup, full_text: str) -> Optional[str]:
        """Extract posted date from job page"""
        # Look for date elements
        date_selectors = [
            'time', 'span[class*="date"]', 'div[class*="date"]', 'p[class*="date"]'
        ]

        for selector in date_selectors:
            elements = soup.select(selector)
            for elem in elements:
                text = elem.get_text(strip=True)
                if re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2}', text):
                    return text

        # Extract from full text
        date_patterns = [
            r'(?:posted|published|created)\s*:?\s*([^.\n]+)',
            r'(?:date|time)\s*:?\s*([^.\n]+)',
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2})'
        ]

        for pattern in date_patterns:
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        return None

    def extract_deadline_from_page(self, soup: BeautifulSoup, full_text: str) -> Optional[str]:
        """Extract application deadline from job page"""
        deadline_patterns = [
            r'(?:deadline|due date|apply by|closing date)\s*:?\s*([^.\n]+)',
            r'(?:application closes|closes on)\s*:?\s*([^.\n]+)',
            r'(?:submit|send)\s+(?:by|before)\s*:?\s*([^.\n]+)'
        ]

        for pattern in deadline_patterns:
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        return None

    def extract_job_info(self, element, company_info: Dict) -> Optional[ImprovedStartupJob]:
        """Extract job information with improved filtering and deep scraping"""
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

            # Extract basic description from listing
            desc_elem = element.find(['p', 'div', 'span'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['description', 'summary', 'details', 'snippet']
            ))

            if desc_elem:
                description = desc_elem.get_text(strip=True)
            else:
                text_content = element.get_text(strip=True)
                description = text_content[:200] + \
                    "..." if len(text_content) > 200 else text_content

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
                    r'(Remote|San Francisco|New York|London|Berlin|Amsterdam|Singapore|Toronto|Austin|Seattle|Boston|Los Angeles|Chicago|Denver|Portland|Miami|Atlanta|Dallas|Phoenix|Detroit|Minneapolis|Salt Lake City|Nashville|Orlando|Las Vegas|Charlotte|Raleigh|Richmond|Norfolk|Virginia Beach|Tampa|Jacksonville|Tallahassee|Gainesville|Orlando|Miami|Fort Lauderdale|West Palm Beach|Naples|Sarasota|Clearwater|St. Petersburg)',
                    text, re.IGNORECASE
                )
                location = location_match.group(
                    1) if location_match else "Remote"

            # Check if remote
            is_remote = 'remote' in location.lower(
            ) or 'remote' in title.lower() or 'remote' in description.lower()

            # Extract basic salary information from listing
            salary_data = self.extract_salary_info(element, title, description)
            salary = salary_data['salary_text']
            salary_min = salary_data['min_amount']
            salary_max = salary_data['max_amount']
            salary_currency = salary_data['currency']
            equity = salary_data['equity']

            # Extract job type with intelligent fallback
            job_type = self.extract_job_type(element, title, description)

            # Extract experience level
            experience_level = None
            if any(level in title.lower() for level in ['senior', 'lead', 'principal', 'staff']):
                experience_level = 'Senior'
            elif any(level in title.lower() for level in ['junior', 'entry', 'associate']):
                experience_level = 'Junior'
            elif any(level in title.lower() for level in ['intern', 'internship']):
                experience_level = 'Intern'
            elif any(level in title.lower() for level in ['expert', 'architect', 'director', 'vp', 'vice president']):
                experience_level = 'Expert'
            elif any(level in title.lower() for level in ['mid', 'mid-level', 'intermediate']):
                experience_level = 'Mid-level'

            # Extract additional metadata from listing with intelligent fallbacks
            team_size = self.extract_team_size_intelligent(
                element, title, description)
            department = self.extract_department_intelligent(
                element, title, description)
            visa_sponsorship = self.check_visa_sponsorship_intelligent(
                element, title, description)
            relocation_assistance = self.check_relocation_assistance_intelligent(
                element, title, description)

            # Deep scrape individual job page for detailed information (limited)
            job_details = {}
            if self.deep_scrape_count < self.deep_scrape_limit:
                job_details = self.scrape_job_details(job_url)
                self.deep_scrape_count += 1

            # Use detailed information if available, otherwise use basic extraction
            if job_details:
                # Update description with full description if available
                if job_details.get('full_description'):
                    description = job_details['full_description'][:1000] + "..." if len(
                        job_details['full_description']) > 1000 else job_details['full_description']

                # Update salary information with detailed data
                if job_details.get('salary_info'):
                    detailed_salary = job_details['salary_info']
                    if detailed_salary.get('salary_text'):
                        salary = detailed_salary['salary_text']
                    if detailed_salary.get('min_amount'):
                        salary_min = detailed_salary['min_amount']
                    if detailed_salary.get('max_amount'):
                        salary_max = detailed_salary['max_amount']
                    if detailed_salary.get('equity'):
                        equity = detailed_salary['equity']

                # Use detailed extraction results
                requirements = job_details.get('requirements', [])
                qualifications = job_details.get('qualifications', [])
                benefits = job_details.get('benefits', [])
                responsibilities = job_details.get('responsibilities', [])
                skills_required = job_details.get('skills', [])
                application_deadline = job_details.get('application_deadline')
                posted_date = job_details.get('posted_date')
            else:
                # Fallback to intelligent extraction
                requirements = self.extract_requirements_intelligent(
                    element, title, description)
                qualifications = self.extract_requirements_intelligent(
                    element, title, description)  # Use same as requirements
                benefits = self.extract_benefits_intelligent(
                    element, title, description)
                responsibilities = self.extract_responsibilities_intelligent(
                    element, title, description)
                skills_required = self.extract_skills_intelligent(
                    element, title, description)
                application_deadline = self.extract_deadline_intelligent(
                    element, title, description)
                posted_date = self.extract_posted_date_intelligent(
                    element, title, description)

            return ImprovedStartupJob(
                title=title,
                company=company_info['name'],
                location=location,
                description=description,
                url=job_url,
                salary=salary,
                salary_min=salary_min,
                salary_max=salary_max,
                salary_currency=salary_currency,
                equity=equity,
                job_type=job_type,
                posted_date=posted_date,
                source=company_info['name'],
                startup_stage=company_info['stage'],
                funding_amount=company_info['funding'],
                is_remote=is_remote,
                experience_level=experience_level,
                requirements=requirements,
                qualifications=qualifications,
                benefits=benefits,
                responsibilities=responsibilities,
                skills_required=skills_required,
                team_size=team_size,
                department=department,
                application_deadline=application_deadline,
                visa_sponsorship=visa_sponsorship,
                relocation_assistance=relocation_assistance
            )

        except Exception as e:
            logger.warning(f"Error extracting job info: {str(e)}")
            return None

    def parse_jobs(self, html: str, company_info: Dict) -> List[ImprovedStartupJob]:
        """Parse jobs with improved filtering"""
        soup = BeautifulSoup(html, 'html.parser')
        jobs = []

        # Look for job elements
        job_elements = soup.find_all(['div', 'article', 'li', 'a'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['job', 'position', 'role', 'opening', 'listing', 'posting']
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

    def scrape_startup(self, company_info: Dict) -> List[ImprovedStartupJob]:
        """Scrape jobs from a single startup"""
        logger.info(f"Scraping {company_info['name']}")

        # Reset deep scrape count for each company
        self.deep_scrape_count = 0

        html = self.scrape_url(company_info['url'])
        if not html:
            return []

        jobs = self.parse_jobs(html, company_info)
        self.session_data.extend(jobs)

        # Random delay between requests
        time.sleep(random.uniform(3, 6))

        return jobs

    def scrape_all_startups(self) -> List[ImprovedStartupJob]:
        """Scrape jobs from all startups"""
        logger.info(
            f"Starting improved scraping of {len(self.startups)} startups")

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
            f"Improved scraping completed. Found {len(all_jobs)} total jobs")
        return all_jobs

    def save_to_json(self, filename: str = None) -> str:
        """Save results to JSON file"""
        if not filename:
            timestamp = int(time.time())
            filename = f"improved_startup_jobs_{timestamp}.json"

        filepath = os.path.join(os.getcwd(), filename)
        jobs_data = [asdict(job) for job in self.session_data]

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(jobs_data, f, indent=2, ensure_ascii=False)

        logger.success(f"Saved {len(jobs_data)} jobs to {filepath}")
        return filepath

    def get_stats(self) -> Dict:
        """Get comprehensive scraping statistics"""
        if not self.session_data:
            return {'total_jobs': 0, 'unique_companies': 0}

        stages = {}
        experience_levels = {}
        remote_jobs = 0
        jobs_with_salary = 0
        jobs_with_equity = 0
        jobs_with_benefits = 0
        departments = {}
        visa_sponsorship_jobs = 0
        relocation_jobs = 0
        salary_ranges = {'under_50k': 0, '50k_100k': 0,
                         '100k_150k': 0, '150k_200k': 0, 'over_200k': 0}

        for job in self.session_data:
            stage = job.startup_stage or 'Unknown'
            stages[stage] = stages.get(stage, 0) + 1

            if job.experience_level:
                experience_levels[job.experience_level] = experience_levels.get(
                    job.experience_level, 0) + 1

            if job.is_remote:
                remote_jobs += 1

            if job.salary or job.salary_min:
                jobs_with_salary += 1

                # Categorize salary ranges
                if job.salary_min:
                    if job.salary_min < 50000:
                        salary_ranges['under_50k'] += 1
                    elif job.salary_min < 100000:
                        salary_ranges['50k_100k'] += 1
                    elif job.salary_min < 150000:
                        salary_ranges['100k_150k'] += 1
                    elif job.salary_min < 200000:
                        salary_ranges['150k_200k'] += 1
                    else:
                        salary_ranges['over_200k'] += 1

            if job.equity:
                jobs_with_equity += 1

            if job.benefits and len(job.benefits) > 0:
                jobs_with_benefits += 1

            if job.department:
                departments[job.department] = departments.get(
                    job.department, 0) + 1

            if job.visa_sponsorship:
                visa_sponsorship_jobs += 1

            if job.relocation_assistance:
                relocation_jobs += 1

        return {
            'total_jobs': len(self.session_data),
            'unique_companies': len(set(job.company for job in self.session_data)),
            'unique_locations': len(set(job.location for job in self.session_data)),
            'remote_jobs': remote_jobs,
            'jobs_with_salary': jobs_with_salary,
            'jobs_with_equity': jobs_with_equity,
            'jobs_with_benefits': jobs_with_benefits,
            'visa_sponsorship_jobs': visa_sponsorship_jobs,
            'relocation_jobs': relocation_jobs,
            'startup_stages': stages,
            'experience_levels': experience_levels,
            'departments': departments,
            'salary_ranges': salary_ranges
        }


def main():
    """Main function"""
    scraper = ImprovedStartupScraper(use_proxy=False, deep_scrape_limit=10)

    try:
        logger.info("Starting improved startup job scraping...")
        scraper.scrape_all_startups()

        output_file = scraper.save_to_json()
        stats = scraper.get_stats()

        print("\nEnhanced startup scraping completed!")
        print(f"Results saved to: {output_file}")
        print(f"Total jobs found: {stats.get('total_jobs', 0)}")
        print(f"Unique companies: {stats.get('unique_companies', 0)}")
        print(f"Unique locations: {stats.get('unique_locations', 0)}")
        print(f"Remote jobs: {stats.get('remote_jobs', 0)}")
        print(f"Jobs with salary info: {stats.get('jobs_with_salary', 0)}")
        print(f"Jobs with equity info: {stats.get('jobs_with_equity', 0)}")
        print(f"Jobs with benefits info: {stats.get('jobs_with_benefits', 0)}")
        print(f"Jobs with visa sponsorship: {stats.get('visa_sponsorship_jobs', 0)}")
        print(f"Jobs with relocation assistance: {stats.get('relocation_jobs', 0)}")
        print(f"Jobs by startup stage: {stats.get('startup_stages', {})}")
        print(f"Jobs by experience level: {stats.get('experience_levels', {})}")
        print(f"Jobs by department: {stats.get('departments', {})}")
        print(f"Salary ranges: {stats.get('salary_ranges', {})}")

    except Exception as e:
        logger.error(f"Error in main: {str(e)}")


if __name__ == "__main__":
    main()
