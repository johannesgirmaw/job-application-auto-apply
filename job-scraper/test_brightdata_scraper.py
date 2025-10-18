#!/usr/bin/env python3
"""
Test script for Bright Data job scraper
This script demonstrates basic usage of the Bright Data job scraper.
"""

import os
from brightdata_job_scraper import BrightDataJobScraper
from loguru import logger


def test_brightdata_scraper():
    """Test the Bright Data job scraper with sample queries"""

    # Get API token from environment variable or use the provided key
    api_token = os.getenv(
        'BRIGHTDATA_API_TOKEN') or "b569b71f7e801ac3ccf3604c0bfbb80c377978eea686e4c5f5791dd07830d0c3"

    if not api_token:
        logger.warning("No API token found")
        return

    # Initialize scraper
    scraper = BrightDataJobScraper(api_token)

    logger.info("Testing Bright Data job scraper...")

    try:
        # Test 1: Search for jobs
        logger.info("=== Test 1: Searching for jobs ===")
        jobs = scraper.search_jobs(
            query="python developer jobs",
            search_engine="google",
            country="us"
        )

        if jobs:
            logger.success(f"Found {len(jobs)} jobs from search")
            for i, job in enumerate(jobs[:3]):  # Show first 3 jobs
                logger.info(f"Job {i+1}: {job.title} at {job.company}")
        else:
            logger.warning("No jobs found from search")

        # Test 2: Scrape a job site
        logger.info("=== Test 2: Scraping job site ===")
        site_jobs = scraper.scrape_job_site(
            "https://www.indeed.com/q-python-jobs.html")

        if site_jobs:
            logger.success(f"Found {len(site_jobs)} jobs from site scraping")
            for i, job in enumerate(site_jobs[:3]):  # Show first 3 jobs
                logger.info(f"Job {i+1}: {job.title} at {job.company}")
        else:
            logger.warning("No jobs found from site scraping")

        # Test 3: LinkedIn jobs (if available)
        logger.info("=== Test 3: LinkedIn jobs ===")
        try:
            linkedin_jobs = scraper.scrape_linkedin_jobs(
                keyword="software engineer",
                location="New York",
                country="US"
            )

            if linkedin_jobs:
                logger.success(f"Found {len(linkedin_jobs)} LinkedIn jobs")
                # Show first 3 jobs
                for i, job in enumerate(linkedin_jobs[:3]):
                    logger.info(f"Job {i+1}: {job.title} at {job.company}")
            else:
                logger.warning("No LinkedIn jobs found")
        except Exception as e:
            logger.warning(f"LinkedIn scraping not available: {str(e)}")

        # Save results
        output_file = scraper.save_to_json("test_brightdata_results.json")

        # Show statistics
        stats = scraper.get_session_stats()
        logger.info(f"Test completed. Stats: {stats}")

        print(f"\nTest completed! Results saved to: {output_file}")
        print(f"Total jobs found: {stats['total_jobs']}")
        print(f"Unique companies: {stats['unique_companies']}")
        print(f"Unique locations: {stats['unique_locations']}")
        print(f"Jobs by source: {stats['sources']}")

    except Exception as e:
        logger.error(f"Error during testing: {str(e)}")
        logger.info(
            "Make sure your Bright Data API token is valid and you have sufficient credits")


if __name__ == "__main__":
    test_brightdata_scraper()
