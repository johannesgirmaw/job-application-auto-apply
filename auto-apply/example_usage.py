#!/usr/bin/env python3
"""
Example usage of the job application automation system
"""
import asyncio
import json
from models import UserProfile, JobPosting
from job_processor import JobProcessor
from utils import setup_logging, create_directories


async def example_usage():
    """Example of how to use the automation system programmatically"""

    # Setup logging
    setup_logging("INFO")

    # Create directories
    create_directories()

    # Create user profile
    user_profile = UserProfile(
        first_name="John",
        last_name="Doe",
        email="john.doe@example.com",
        phone="+1-555-123-4567",
        linkedin_url="https://linkedin.com/in/johndoe",
        portfolio_url="https://johndoe.dev",
        resume_path="resume.pdf"  # Make sure this file exists
    )

    # Create sample jobs (in real usage, load from JSON file)
    sample_jobs = [
        JobPosting(
            id="notion_1",
            title="Senior Software Engineer",
            company="Notion",
            location="San Francisco, CA",
            description="We are looking for a senior software engineer...",
            url="https://jobs.ashbyhq.com/notion/12345",
            is_remote=False,
            experience_level="Senior",
            department="Engineering"
        ),
        JobPosting(
            id="stripe_1",
            title="Product Manager",
            company="Stripe",
            location="Remote",
            description="We are looking for a product manager...",
            url="https://boards.greenhouse.io/stripe/12345",
            is_remote=True,
            experience_level="Mid-level",
            department="Product"
        )
    ]

    # Initialize job processor
    processor = JobProcessor(user_profile)

    # Define filters
    filters = {
        'max_complexity': 'medium',
        'ats_platforms': ['ashbyhq', 'greenhouse'],
        'remote_only': False
    }

    # Filter jobs
    filtered_jobs = processor.filter_jobs(sample_jobs, filters)
    print(f"Filtered to {len(filtered_jobs)} jobs")

    # Prioritize jobs
    prioritized_jobs = processor.prioritize_jobs(filtered_jobs)

    # Apply to jobs (limit to 2 for example)
    results = await processor.apply_to_jobs(prioritized_jobs, max_applications=2)

    # Print results
    for result in results:
        print(f"Job {result.job_id}: {result.status.value}")
        if result.error_message:
            print(f"  Error: {result.error_message}")

    # Get statistics
    stats = processor.get_application_stats()
    print(f"Success rate: {stats['success_rate']:.1f}%")

if __name__ == "__main__":
    asyncio.run(example_usage())

