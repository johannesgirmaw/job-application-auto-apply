#!/usr/bin/env python3
"""
Test script to use the automation system with existing job data
"""
from utils import setup_logging, create_directories, print_summary_stats
from job_processor import JobProcessor
from models import UserProfile, JobPosting
import asyncio
import json
import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


async def test_with_existing_data():
    """Test the automation system with existing job data"""

    # Setup logging
    setup_logging("INFO")

    # Create directories
    create_directories()

    # Path to your existing job data
    jobs_file = "../job-scraper/final_startup_jobs_1760384507.json"

    if not os.path.exists(jobs_file):
        print(f"Jobs file not found: {jobs_file}")
        print("Please update the jobs_file path to point to your job data")
        return

    # Create user profile (update with your information)
    user_profile = UserProfile(
        first_name="Your",
        last_name="Name",
        email="your.email@example.com",
        phone="+1-555-123-4567",
        linkedin_url="https://linkedin.com/in/yourprofile",
        portfolio_url="https://yourportfolio.com",
        resume_path="resume.pdf"  # Make sure this file exists
    )

    # Initialize job processor
    processor = JobProcessor(user_profile)

    # Load jobs from your existing data
    jobs = processor.load_jobs_from_json(jobs_file)
    print(f"Loaded {len(jobs)} jobs from {jobs_file}")

    if not jobs:
        print("No jobs loaded. Exiting.")
        return

    # Show sample jobs
    print("\nSample jobs:")
    for i, job in enumerate(jobs[:5]):
        print(f"{i+1}. {job.company} - {job.title}")
        print(f"   URL: {job.url}")
        print(f"   Location: {job.location}")
        print()

    # Define filters for testing (adjust as needed)
    filters = {
        'max_complexity': 'medium',  # Only easy and medium complexity
        'ats_platforms': ['ashbyhq', 'lever'],  # Focus on easier ATS platforms
        'remote_only': False,  # Include both remote and on-site
        # Focus on specific companies
        'companies': ['Notion', 'Stripe', 'Figma']
    }

    # Filter jobs
    filtered_jobs = processor.filter_jobs(jobs, filters)
    print(f"Filtered to {len(filtered_jobs)} jobs matching criteria")

    if not filtered_jobs:
        print("No jobs match the specified filters. Try adjusting the filters.")
        return

    # Show filtered jobs
    print("\nFiltered jobs:")
    for i, job in enumerate(filtered_jobs[:10]):
        print(f"{i+1}. {job.company} - {job.title}")
        print(f"   URL: {job.url}")
        print(f"   Location: {job.location}")
        print()

    # Ask for confirmation
    confirm = input(
        f"Proceed with applying to up to 3 jobs for testing? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Cancelled.")
        return

    # Apply to jobs (limit to 3 for testing)
    print("Starting applications...")
    results = await processor.apply_to_jobs(filtered_jobs, max_applications=3)

    # Print summary
    print_summary_stats([result.to_dict() for result in results])

    # Show detailed results
    print("\nDetailed results:")
    for result in results:
        print(f"Job ID: {result.job_id}")
        print(f"Status: {result.status.value}")
        print(f"ATS Platform: {result.ats_platform}")
        print(
            f"Complexity: {result.complexity_level.value if result.complexity_level else 'Unknown'}")
        print(f"Processing Time: {result.processing_time:.2f}s")
        if result.error_message:
            print(f"Error: {result.error_message}")
        print(f"Fields Detected: {result.form_fields_detected}")
        print(f"Fields Filled: {result.form_fields_filled}")
        print("-" * 50)

if __name__ == "__main__":
    asyncio.run(test_with_existing_data())

