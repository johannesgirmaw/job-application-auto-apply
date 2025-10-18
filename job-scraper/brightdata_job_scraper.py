#!/usr/bin/env python3
"""
Job Post Scraper using Bright Data SDK
This script demonstrates how to scrape job postings from various job sites using Bright Data SDK.
Supports LinkedIn job scraping, general web scraping, and search functionality.
"""

import os
import json
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin
from dataclasses import dataclass, asdict
from brightdata import bdclient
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
    source: Optional[str] = None  # Track the source of the job posting


class BrightDataJobScraper:
    """Job scraper using Bright Data SDK"""

    def __init__(self, api_token: str):
        """
        Initialize the scraper with Bright Data API token

        Args:
            api_token: Bright Data API token
        """
        self.client = bdclient(api_token=api_token)
        self.session_data = []

    def search_jobs(self, query: str, search_engine: str = "google", country: str = "us") -> List[JobPost]:
        """
        Search for jobs using Bright Data's search functionality

        Args:
            query: Search query for jobs
            search_engine: Search engine to use ("google", "bing", "yandex")
            country: Country code for search

        Returns:
            List of JobPost objects
        """
        try:
            logger.info(f"Searching for jobs with query: {query}")

            # Use Bright Data's search functionality
            results = self.client.search(
                query=query,
                search_engine=search_engine,
                country=country
            )

            logger.info(f"Raw search results type: {type(results)}")
            logger.info(
                f"Raw search results length: {len(results) if isinstance(results, str) else 'N/A'}")

            # Parse the search results
            parsed_results = self.client.parse_content(results)
            logger.info(f"Parsed results type: {type(parsed_results)}")
            logger.info(f"Parsed results: {parsed_results}")

            # Check if we got meaningful content
            if isinstance(parsed_results, dict):
                if parsed_results.get('raw_length', 0) == 0:
                    logger.warning("Received empty content from search")
                    return []
                elif parsed_results.get('type') == 'html' and parsed_results.get('text'):
                    # Use the text content for parsing
                    jobs = self._extract_jobs_from_search_results(
                        parsed_results['text'], query)
                else:
                    # Use the full parsed results
                    jobs = self._extract_jobs_from_search_results(
                        parsed_results, query)
            else:
                # Use raw results
                jobs = self._extract_jobs_from_search_results(
                    parsed_results, query)

            self.session_data.extend(jobs)
            logger.success(f"Found {len(jobs)} jobs from search")
            return jobs

        except Exception as e:
            logger.error(f"Error searching for jobs: {str(e)}")
            return []

    def scrape_job_site(self, url: str) -> List[JobPost]:
        """
        Scrape job postings from a specific job site

        Args:
            url: URL of the job site to scrape

        Returns:
            List of JobPost objects
        """
        try:
            logger.info(f"Scraping job site: {url}")

            # Use Bright Data's scrape functionality
            results = self.client.scrape(url)

            logger.info(f"Raw scrape results type: {type(results)}")
            logger.info(
                f"Raw scrape results length: {len(results) if isinstance(results, str) else 'N/A'}")

            # Parse the scraped content
            parsed_results = self.client.parse_content(results)
            logger.info(f"Parsed scrape results type: {type(parsed_results)}")
            logger.info(f"Parsed scrape results: {parsed_results}")

            # Check if we got meaningful content
            if isinstance(parsed_results, dict):
                if parsed_results.get('raw_length', 0) == 0:
                    logger.warning("Received empty content from scrape")
                    return []
                elif parsed_results.get('type') == 'html' and parsed_results.get('text'):
                    # Use the text content for parsing
                    jobs = self._extract_jobs_from_html(
                        parsed_results['text'], url)
                else:
                    # Use the full parsed results
                    jobs = self._extract_jobs_from_html(parsed_results, url)
            else:
                # Use raw results
                jobs = self._extract_jobs_from_html(parsed_results, url)

            self.session_data.extend(jobs)
            logger.success(f"Found {len(jobs)} jobs from {url}")
            return jobs

        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            return []

    def scrape_linkedin_jobs(self, keyword: str = None, location: str = None,
                             country: str = "US", time_range: str = "Past month",
                             job_type: str = "Full-time", urls: List[str] = None) -> List[JobPost]:
        """
        Scrape LinkedIn jobs using Bright Data's LinkedIn scraper

        Args:
            keyword: Job keyword to search for
            location: Location to search in
            country: Country code
            time_range: Time range for job postings
            job_type: Type of job (Full-time, Part-time, etc.)
            urls: List of LinkedIn job URLs to scrape

        Returns:
            List of JobPost objects
        """
        try:
            logger.info("Scraping LinkedIn jobs...")

            if urls:
                # Scrape specific LinkedIn job URLs
                results = self.client.search_linkedin.jobs(url=urls)
            else:
                # Search LinkedIn jobs by keyword and location
                results = self.client.search_linkedin.jobs(
                    location=location,
                    keyword=keyword,
                    country=country,
                    time_range=time_range,
                    job_type=job_type
                )

            # Check if we got a snapshot ID and need to download content
            if isinstance(results, dict) and 'snapshot_id' in results:
                logger.info(f"Got snapshot ID: {results['snapshot_id']}")
                jobs = self._download_and_parse_snapshot(
                    results['snapshot_id'])
            else:
                # Parse LinkedIn job results directly
                jobs = self._extract_linkedin_jobs(results)

            self.session_data.extend(jobs)
            logger.success(f"Found {len(jobs)} LinkedIn jobs")
            return jobs

        except Exception as e:
            logger.error(f"Error scraping LinkedIn jobs: {str(e)}")
            return []

    def _download_and_parse_snapshot(self, snapshot_id: str, max_retries: int = 3, retry_delay: int = 30) -> List[JobPost]:
        """
        Download and parse a snapshot with retry logic

        Args:
            snapshot_id: Snapshot ID to download
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds

        Returns:
            List of JobPost objects
        """
        for attempt in range(max_retries):
            try:
                logger.info(
                    f"Attempting to download snapshot {snapshot_id} (attempt {attempt + 1}/{max_retries})")

                # Download the actual content
                content = self.client.download_snapshot(snapshot_id)
                logger.info(f"Downloaded content type: {type(content)}")

                if isinstance(content, dict):
                    if content.get('status') == 'not_ready':
                        logger.info(
                            f"Snapshot not ready yet: {content.get('message', 'Unknown message')}")
                        if attempt < max_retries - 1:
                            logger.info(
                                f"Waiting {retry_delay} seconds before retry...")
                            time.sleep(retry_delay)
                            continue
                        else:
                            logger.warning(
                                "Max retries reached, snapshot still not ready")
                            return []
                    elif content.get('status') == 'ready':
                        # Parse the ready content
                        jobs = self._extract_linkedin_jobs(content)
                        return jobs
                    else:
                        # Try to parse as job data
                        jobs = self._extract_linkedin_jobs(content)
                        return jobs
                else:
                    # Direct content
                    jobs = self._extract_linkedin_jobs(content)
                    return jobs

            except Exception as e:
                logger.warning(
                    f"Error downloading snapshot (attempt {attempt + 1}): {str(e)}")
                if attempt < max_retries - 1:
                    logger.info(
                        f"Waiting {retry_delay} seconds before retry...")
                    time.sleep(retry_delay)
                else:
                    logger.error(
                        "Max retries reached, failed to download snapshot")

        return []

    def _extract_jobs_from_search_results(self, parsed_results, query: str) -> List[JobPost]:
        """
        Extract job information from search results

        Args:
            parsed_results: Parsed search results from Bright Data
            query: Original search query

        Returns:
            List of JobPost objects
        """
        jobs = []

        try:
            # Handle different types of parsed results
            if isinstance(parsed_results, str):
                # Parse the HTML content
                soup = BeautifulSoup(parsed_results, 'html.parser')

                # Look for job-related elements in search results
                job_elements = soup.find_all(['div', 'article', 'li'], class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['job', 'posting', 'listing', 'position', 'result']
                ))

                for element in job_elements:
                    try:
                        job = self._extract_job_from_element(element, query)
                        if job:
                            jobs.append(job)
                    except Exception as e:
                        logger.warning(
                            f"Error extracting job from search result: {str(e)}")
                        continue
            elif isinstance(parsed_results, dict):
                # Handle structured data
                if 'results' in parsed_results:
                    for result in parsed_results['results']:
                        try:
                            job = self._extract_job_from_dict(result, query)
                            if job:
                                jobs.append(job)
                        except Exception as e:
                            logger.warning(
                                f"Error extracting job from dict result: {str(e)}")
                            continue
            elif isinstance(parsed_results, list):
                # Handle list of results
                for result in parsed_results:
                    try:
                        if isinstance(result, dict):
                            job = self._extract_job_from_dict(result, query)
                        else:
                            job = self._extract_job_from_element(result, query)
                        if job:
                            jobs.append(job)
                    except Exception as e:
                        logger.warning(
                            f"Error extracting job from list result: {str(e)}")
                        continue

        except Exception as e:
            logger.error(f"Error parsing search results: {str(e)}")

        return jobs

    def _extract_job_from_dict(self, result_dict: dict, source_url: str) -> Optional[JobPost]:
        """
        Extract job information from a dictionary result

        Args:
            result_dict: Dictionary containing job information
            source_url: Source URL

        Returns:
            JobPost object or None if extraction fails
        """
        try:
            # Extract job information from dictionary
            title = result_dict.get(
                'title', result_dict.get('job_title', 'N/A'))
            company = result_dict.get(
                'company', result_dict.get('employer', 'N/A'))
            location = result_dict.get(
                'location', result_dict.get('city', 'N/A'))
            description = result_dict.get(
                'description', result_dict.get('summary', 'N/A'))
            url = result_dict.get('url', result_dict.get('link', source_url))
            salary = result_dict.get('salary', result_dict.get('wage'))
            job_type = result_dict.get(
                'job_type', result_dict.get('employment_type'))
            posted_date = result_dict.get(
                'posted_date', result_dict.get('date'))

            # Only return if we have meaningful data
            if title != "N/A" and len(title) > 3:
                return JobPost(
                    title=title,
                    company=company,
                    location=location,
                    description=description,
                    url=url,
                    salary=salary,
                    job_type=job_type,
                    posted_date=posted_date,
                    source=self._detect_source(source_url)
                )

        except Exception as e:
            logger.warning(f"Error extracting job from dict: {str(e)}")

        return None

    def _extract_jobs_from_html(self, html_content, source_url: str) -> List[JobPost]:
        """
        Extract job information from HTML content

        Args:
            html_content: HTML content to parse (can be string, dict, or list)
            source_url: Source URL for the content

        Returns:
            List of JobPost objects
        """
        jobs = []

        try:
            # Handle different types of content
            if isinstance(html_content, dict):
                # Handle structured data
                if 'results' in html_content:
                    for result in html_content['results']:
                        try:
                            job = self._extract_job_from_dict(
                                result, source_url)
                            if job:
                                jobs.append(job)
                        except Exception as e:
                            logger.warning(
                                f"Error extracting job from dict: {str(e)}")
                            continue
                else:
                    # Single result
                    job = self._extract_job_from_dict(html_content, source_url)
                    if job:
                        jobs.append(job)
            elif isinstance(html_content, list):
                # Handle list of results
                for result in html_content:
                    try:
                        if isinstance(result, dict):
                            job = self._extract_job_from_dict(
                                result, source_url)
                        else:
                            # Try to parse as HTML
                            soup = BeautifulSoup(str(result), 'html.parser')
                            job = self._extract_job_from_element(
                                soup, source_url)
                        if job:
                            jobs.append(job)
                    except Exception as e:
                        logger.warning(
                            f"Error extracting job from list item: {str(e)}")
                        continue
            elif isinstance(html_content, str):
                # Parse HTML string
                soup = BeautifulSoup(html_content, 'html.parser')

                # Check if this is a specific job site and use appropriate parser
                if 'linkedin.com' in source_url:
                    return self._extract_linkedin_jobs_from_html(soup, source_url)
                elif 'indeed.com' in source_url:
                    return self._extract_indeed_jobs(soup, source_url)
                elif 'glassdoor.com' in source_url:
                    return self._extract_glassdoor_jobs(soup, source_url)
                else:
                    # Generic job extraction
                    return self._extract_generic_jobs(soup, source_url)

        except Exception as e:
            logger.error(f"Error parsing HTML content: {str(e)}")

        return jobs

    def _extract_linkedin_jobs(self, linkedin_results) -> List[JobPost]:
        """
        Extract jobs from LinkedIn search results

        Args:
            linkedin_results: LinkedIn search results from Bright Data

        Returns:
            List of JobPost objects
        """
        jobs = []

        try:
            # LinkedIn results are typically structured data
            if isinstance(linkedin_results, list):
                for result in linkedin_results:
                    try:
                        job = self._extract_job_from_dict(result, 'LinkedIn')
                        if job:
                            job.source = 'LinkedIn'
                            jobs.append(job)
                    except Exception as e:
                        logger.warning(
                            f"Error extracting LinkedIn job: {str(e)}")
                        continue
            elif isinstance(linkedin_results, dict):
                # Single result
                try:
                    job = self._extract_job_from_dict(
                        linkedin_results, 'LinkedIn')
                    if job:
                        job.source = 'LinkedIn'
                        jobs.append(job)
                except Exception as e:
                    logger.warning(f"Error extracting LinkedIn job: {str(e)}")
            elif isinstance(linkedin_results, str):
                # Try to parse as HTML
                soup = BeautifulSoup(linkedin_results, 'html.parser')
                html_jobs = self._extract_linkedin_jobs_from_html(
                    soup, 'LinkedIn')
                jobs.extend(html_jobs)

        except Exception as e:
            logger.error(f"Error processing LinkedIn results: {str(e)}")

        return jobs

    def _extract_linkedin_jobs_from_html(self, soup: BeautifulSoup, source_url: str) -> List[JobPost]:
        """Extract LinkedIn jobs from HTML content"""
        jobs = []

        # LinkedIn specific selectors
        job_elements = soup.find_all(['div', 'li'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['job', 'result', 'listing', 'card', 'posting']
        ))

        for element in job_elements:
            try:
                job = self._extract_job_from_element(
                    element, source_url, 'LinkedIn')
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.warning(
                    f"Error extracting LinkedIn job from HTML: {str(e)}")
                continue

        return jobs

    def _extract_indeed_jobs(self, soup: BeautifulSoup, source_url: str) -> List[JobPost]:
        """Extract Indeed jobs from HTML content"""
        jobs = []

        # Indeed specific selectors
        job_elements = soup.find_all(['div', 'td'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['job', 'result', 'listing', 'row']
        ))

        for element in job_elements:
            try:
                job = self._extract_job_from_element(
                    element, source_url, 'Indeed')
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.warning(f"Error extracting Indeed job: {str(e)}")
                continue

        return jobs

    def _extract_glassdoor_jobs(self, soup: BeautifulSoup, source_url: str) -> List[JobPost]:
        """Extract Glassdoor jobs from HTML content"""
        jobs = []

        # Glassdoor specific selectors
        job_elements = soup.find_all(['div', 'li'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['job', 'result', 'listing', 'card']
        ))

        for element in job_elements:
            try:
                job = self._extract_job_from_element(
                    element, source_url, 'Glassdoor')
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.warning(f"Error extracting Glassdoor job: {str(e)}")
                continue

        return jobs

    def _extract_generic_jobs(self, soup: BeautifulSoup, source_url: str) -> List[JobPost]:
        """Extract jobs using generic selectors"""
        jobs = []

        # Generic job selectors
        job_elements = soup.find_all(['div', 'article', 'li'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['job', 'posting', 'listing', 'position', 'result']
        ))

        for element in job_elements:
            try:
                job = self._extract_job_from_element(element, source_url)
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.warning(f"Error extracting generic job: {str(e)}")
                continue

        return jobs

    def _extract_job_from_element(self, element, source_url: str, source: str = None) -> Optional[JobPost]:
        """
        Extract job information from a single HTML element

        Args:
            element: BeautifulSoup element containing job information
            source_url: Source URL
            source: Source name (LinkedIn, Indeed, etc.)

        Returns:
            JobPost object or None if extraction fails
        """
        try:
            # Extract job title
            title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['title', 'job-title', 'position', 'heading']
            )) or element.find('a', class_=lambda x: x and 'title' in x.lower())

            if not title_elem:
                title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'])

            title = title_elem.get_text(strip=True) if title_elem else "N/A"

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
                location = location_match.group(1) if location_match else "N/A"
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
                job_url = urljoin(source_url, link_elem['href'])
            else:
                job_url = source_url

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
            job_type = type_elem.get_text(strip=True) if type_elem else None

            # Only return if we have meaningful data
            if title != "N/A" and len(title) > 3:
                return JobPost(
                    title=title,
                    company=company,
                    location=location,
                    description=description,
                    url=job_url,
                    salary=salary,
                    job_type=job_type,
                    source=source or self._detect_source(source_url)
                )

        except Exception as e:
            logger.warning(f"Error extracting job from element: {str(e)}")

        return None

    def _detect_source(self, url: str) -> str:
        """Detect the source of a job posting based on URL"""
        if 'linkedin.com' in url:
            return 'LinkedIn'
        elif 'indeed.com' in url:
            return 'Indeed'
        elif 'glassdoor.com' in url:
            return 'Glassdoor'
        elif 'google.com' in url:
            return 'Google Jobs'
        else:
            return 'Other'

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
            filename = f"jobs_scraped_brightdata_{timestamp}.json"

        filepath = os.path.join(os.getcwd(), filename)

        # Convert JobPost objects to dictionaries
        jobs_data = [asdict(job) for job in self.session_data]

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(jobs_data, f, indent=2, ensure_ascii=False)

        logger.success(f"Saved {len(jobs_data)} jobs to {filepath}")
        return filepath

    def get_session_stats(self) -> Dict:
        """Get statistics about the current scraping session"""
        if not self.session_data:
            return {
                'total_jobs': 0,
                'unique_companies': 0,
                'unique_locations': 0,
                'sources': {}
            }

        sources = {}
        for job in self.session_data:
            source = job.source or 'Unknown'
            sources[source] = sources.get(source, 0) + 1

        return {
            'total_jobs': len(self.session_data),
            'unique_companies': len(set(job.company for job in self.session_data)),
            'unique_locations': len(set(job.location for job in self.session_data)),
            'sources': sources
        }

    def clear_session(self):
        """Clear the current session data"""
        self.session_data = []
        logger.info("Session data cleared")


def main():
    """Example usage of the Bright Data job scraper"""

    # Initialize scraper with API token
    API_TOKEN = "b569b71f7e801ac3ccf3604c0bfbb80c377978eea686e4c5f5791dd07830d0c3"

    scraper = BrightDataJobScraper(API_TOKEN)

    logger.info("Starting Bright Data job scraping session...")

    try:
        # Example 1: Search for jobs using Bright Data's search functionality
        logger.info("=== Searching for Python Developer jobs ===")
        scraper.search_jobs(
            query="python developer jobs remote",
            search_engine="google",
            country="us"
        )

        # Example 2: Scrape LinkedIn jobs
        logger.info("=== Scraping LinkedIn jobs ===")
        scraper.scrape_linkedin_jobs(
            keyword="software engineer",
            location="San Francisco",
            country="US",
            time_range="Past month",
            job_type="Full-time"
        )

        # Example 3: Scrape specific job sites
        logger.info("=== Scraping specific job sites ===")
        job_sites = [
            "https://www.indeed.com/q-python-jobs.html",
            "https://www.glassdoor.com/Job/python-jobs-SRCH_KO0,6.htm"
        ]

        for site_url in job_sites:
            try:
                site_jobs = scraper.scrape_job_site(site_url)
                if site_jobs:
                    logger.success(
                        f"Found {len(site_jobs)} jobs from {site_url}")
                else:
                    logger.warning(f"No jobs found from {site_url}")

                # Add delay between requests
                time.sleep(2)

            except Exception as e:
                logger.error(f"Error scraping {site_url}: {str(e)}")
                continue

    except Exception as e:
        logger.error(f"Error in main scraping session: {str(e)}")

    # Save results
    output_file = scraper.save_to_json()

    # Display session statistics
    stats = scraper.get_session_stats()
    logger.info(f"Session completed. Stats: {stats}")

    print(f"\nScraping completed! Results saved to: {output_file}")
    print(f"Total jobs found: {stats['total_jobs']}")
    print(f"Unique companies: {stats['unique_companies']}")
    print(f"Unique locations: {stats['unique_locations']}")
    print(f"Jobs by source: {stats['sources']}")


if __name__ == "__main__":
    main()
