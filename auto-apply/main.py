#!/usr/bin/env python3
"""
Main script for job application automation
"""
from utils import (
    setup_logging, create_directories, load_user_profile, save_user_profile,
    create_sample_user_profile, validate_resume_file, print_summary_stats,
    export_results_to_csv, get_timestamp
)
from job_processor import JobProcessor
from models import UserProfile, JobPosting
from config import Config
import asyncio
import argparse
import sys
import os
from typing import List, Dict, Any

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


def create_user_profile_interactively() -> UserProfile:
    """Create user profile interactively"""
    print("\n" + "="*50)
    print("USER PROFILE SETUP")
    print("="*50)

    profile_data = {}

    # Basic information
    profile_data['first_name'] = input("First Name: ").strip()
    profile_data['last_name'] = input("Last Name: ").strip()
    profile_data['email'] = input("Email: ").strip()
    profile_data['phone'] = input("Phone: ").strip()

    # Optional information
    profile_data['linkedin_url'] = input(
        "LinkedIn URL (optional): ").strip() or None
    profile_data['portfolio_url'] = input(
        "Portfolio URL (optional): ").strip() or None
    profile_data['github_url'] = input(
        "GitHub URL (optional): ").strip() or None

    # Resume file
    while True:
        resume_path = input("Resume file path: ").strip()
        if validate_resume_file(resume_path):
            profile_data['resume_path'] = resume_path
            break
        else:
            print("Invalid resume file. Please provide a valid PDF, DOC, or DOCX file.")

    # Cover letter template
    profile_data['cover_letter_template'] = input(
        "Cover letter template (optional): ").strip() or None

    return UserProfile(**profile_data)


def setup_filters_interactively() -> Dict[str, Any]:
    """Setup job filters interactively"""
    print("\n" + "="*50)
    print("JOB FILTERS SETUP")
    print("="*50)

    filters = {}

    # Companies filter
    companies_input = input(
        "Companies to target (comma-separated, optional): ").strip()
    if companies_input:
        filters['companies'] = [c.strip() for c in companies_input.split(',')]

    # Locations filter
    locations_input = input(
        "Locations to target (comma-separated, optional): ").strip()
    if locations_input:
        filters['locations'] = [l.strip() for l in locations_input.split(',')]

    # Remote only
    remote_only = input("Remote jobs only? (y/n): ").strip().lower()
    if remote_only == 'y':
        filters['remote_only'] = True

    # Job title keywords
    keywords_input = input(
        "Job title keywords (comma-separated, optional): ").strip()
    if keywords_input:
        filters['title_keywords'] = [k.strip()
                                     for k in keywords_input.split(',')]

    # Experience levels
    exp_input = input(
        "Experience levels (Junior, Mid-level, Senior, Manager, Director, comma-separated, optional): ").strip()
    if exp_input:
        filters['experience_levels'] = [e.strip()
                                        for e in exp_input.split(',')]

    # Departments
    dept_input = input(
        "Departments (Engineering, Product, Design, Sales, Marketing, comma-separated, optional): ").strip()
    if dept_input:
        filters['departments'] = [d.strip() for d in dept_input.split(',')]

    # ATS platforms
    ats_input = input(
        "ATS platforms (ashbyhq, greenhouse, lever, workday, comma-separated, optional): ").strip()
    if ats_input:
        filters['ats_platforms'] = [a.strip() for a in ats_input.split(',')]

    # Max complexity
    complexity_input = input(
        "Max complexity (easy, medium, hard, manual): ").strip()
    if complexity_input:
        filters['max_complexity'] = complexity_input

    return filters


async def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Job Application Automation')
    parser.add_argument('--jobs-file', type=str, required=True,
                        help='JSON file containing job data')
    parser.add_argument('--profile-file', type=str,
                        default='user_profile.json', help='User profile file')
    parser.add_argument('--max-applications', type=int,
                        default=10, help='Maximum number of applications')
    parser.add_argument('--headless', action='store_true',
                        help='Run browser in headless mode')
    parser.add_argument('--interactive', action='store_true',
                        help='Interactive setup mode')
    parser.add_argument('--export-csv', action='store_true',
                        help='Export results to CSV')
    parser.add_argument('--log-level', type=str, default='INFO',
                        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'])

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.log_level)

    # Create directories
    create_directories()

    # Load or create user profile
    if args.interactive or not os.path.exists(args.profile_file):
        if args.interactive:
            user_profile = create_user_profile_interactively()
        else:
            print("User profile not found. Creating sample profile...")
            profile_data = create_sample_user_profile()
            user_profile = UserProfile(**profile_data)

        save_user_profile(user_profile.to_dict(), args.profile_file)
    else:
        profile_data = load_user_profile(args.profile_file)
        if not profile_data:
            print("Error loading user profile. Exiting.")
            return
        user_profile = UserProfile(**profile_data)

    # Validate resume file
    if not validate_resume_file(user_profile.resume_path):
        print("Invalid resume file. Please update your profile.")
        return

    # Load jobs
    if not os.path.exists(args.jobs_file):
        print(f"Jobs file not found: {args.jobs_file}")
        return

    # Initialize job processor
    processor = JobProcessor(user_profile)

    # Load jobs from JSON
    jobs = processor.load_jobs_from_json(args.jobs_file)
    if not jobs:
        print("No jobs loaded. Exiting.")
        return

    print(f"Loaded {len(jobs)} jobs from {args.jobs_file}")

    # Setup filters
    if args.interactive:
        filters = setup_filters_interactively()
    else:
        # Default filters for non-interactive mode
        filters = {
            'max_complexity': 'medium',
            'ats_platforms': ['ashbyhq', 'lever', 'greenhouse']
        }

    # Filter jobs
    filtered_jobs = processor.filter_jobs(jobs, filters)
    if not filtered_jobs:
        print("No jobs match the specified filters.")
        return

    print(f"Filtered to {len(filtered_jobs)} jobs")

    # Prioritize jobs
    prioritized_jobs = processor.prioritize_jobs(filtered_jobs)

    # Show top jobs
    print("\nTop 10 jobs to apply to:")
    for i, job in enumerate(prioritized_jobs[:10]):
        print(f"{i+1}. {job.company} - {job.title} ({job.location})")

    # Confirm before proceeding
    if args.interactive:
        confirm = input(
            f"\nProceed with applying to up to {args.max_applications} jobs? (y/n): ").strip().lower()
        if confirm != 'y':
            print("Cancelled.")
            return

    # Apply to jobs
    print(f"\nStarting applications...")
    results = await processor.apply_to_jobs(prioritized_jobs, args.max_applications)

    # Print summary
    print_summary_stats([result.to_dict() for result in results])

    # Export results
    timestamp = get_timestamp()
    json_file = processor.export_results(
        f"exports/application_results_{timestamp}.json")
    print(f"\nResults exported to: {json_file}")

    if args.export_csv:
        csv_file = export_results_to_csv([result.to_dict() for result in results],
                                         f"exports/application_results_{timestamp}.csv")
        print(f"Results exported to CSV: {csv_file}")

    # Show stats
    stats = processor.get_application_stats()
    print(f"\nOverall Success Rate: {stats['success_rate']:.1f}%")
    print(f"Total Applications: {stats['stats']['total_applications']}")

if __name__ == "__main__":
    asyncio.run(main())

