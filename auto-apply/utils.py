"""
Utility functions for job application automation
"""
import os
import json
import time
import random
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from loguru import logger


def setup_logging(log_level: str = "INFO", log_file: str = "automation.log") -> None:
    """
    Setup logging configuration

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Log file path
    """
    # Remove default handler
    logger.remove()

    # Add console handler
    logger.add(
        lambda msg: print(msg, end=""),
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    )

    # Add file handler
    logger.add(
        log_file,
        level=log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="10 MB",
        retention="7 days"
    )


def create_directories() -> None:
    """Create necessary directories"""
    directories = [
        "screenshots",
        "logs",
        "exports",
        "resumes"
    ]

    for directory in directories:
        os.makedirs(directory, exist_ok=True)


def load_user_profile(profile_file: str = "user_profile.json") -> Optional[Dict[str, Any]]:
    """
    Load user profile from JSON file

    Args:
        profile_file: Path to profile file

    Returns:
        User profile dictionary or None if not found
    """
    try:
        with open(profile_file, 'r') as f:
            profile = json.load(f)
        logger.info(f"Loaded user profile from {profile_file}")
        return profile
    except FileNotFoundError:
        logger.warning(f"User profile file {profile_file} not found")
        return None
    except Exception as e:
        logger.error(f"Error loading user profile: {e}")
        return None


def save_user_profile(profile: Dict[str, Any], profile_file: str = "user_profile.json") -> None:
    """
    Save user profile to JSON file

    Args:
        profile: User profile dictionary
        profile_file: Path to profile file
    """
    try:
        with open(profile_file, 'w') as f:
            json.dump(profile, f, indent=2)
        logger.info(f"Saved user profile to {profile_file}")
    except Exception as e:
        logger.error(f"Error saving user profile: {e}")


def create_sample_user_profile() -> Dict[str, Any]:
    """
    Create a sample user profile

    Returns:
        Sample user profile dictionary
    """
    return {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@example.com",
        "phone": "+1-555-123-4567",
        "linkedin_url": "https://linkedin.com/in/johndoe",
        "portfolio_url": "https://johndoe.dev",
        "github_url": "https://github.com/johndoe",
        "resume_path": "resumes/john_doe_resume.pdf",
        "cover_letter_template": "Dear Hiring Manager,\n\nI am writing to express my interest in the {job_title} position at {company}...\n\nSincerely,\n{full_name}"
    }


def validate_resume_file(resume_path: str) -> bool:
    """
    Validate resume file exists and is accessible

    Args:
        resume_path: Path to resume file

    Returns:
        True if valid, False otherwise
    """
    if not resume_path:
        return False

    if not os.path.exists(resume_path):
        logger.error(f"Resume file not found: {resume_path}")
        return False

    if not os.path.isfile(resume_path):
        logger.error(f"Resume path is not a file: {resume_path}")
        return False

    # Check file size (max 10MB)
    file_size = os.path.getsize(resume_path)
    if file_size > 10 * 1024 * 1024:
        logger.error(f"Resume file too large: {file_size} bytes")
        return False

    # Check file extension
    allowed_extensions = ['.pdf', '.doc', '.docx']
    file_extension = os.path.splitext(resume_path)[1].lower()
    if file_extension not in allowed_extensions:
        logger.error(f"Resume file has invalid extension: {file_extension}")
        return False

    return True


def generate_delay(min_seconds: int = 5, max_seconds: int = 15) -> float:
    """
    Generate random delay between actions

    Args:
        min_seconds: Minimum delay in seconds
        max_seconds: Maximum delay in seconds

    Returns:
        Random delay in seconds
    """
    return random.uniform(min_seconds, max_seconds)


def format_duration(seconds: float) -> str:
    """
    Format duration in human-readable format

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted duration string
    """
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"


def clean_filename(filename: str) -> str:
    """
    Clean filename for safe file system usage

    Args:
        filename: Original filename

    Returns:
        Cleaned filename
    """
    # Remove or replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')

    # Remove multiple underscores
    while '__' in filename:
        filename = filename.replace('__', '_')

    # Remove leading/trailing underscores
    filename = filename.strip('_')

    return filename


def get_timestamp() -> str:
    """
    Get current timestamp string

    Returns:
        Timestamp string
    """
    return datetime.now().strftime('%Y%m%d_%H%M%S')


def is_business_hours() -> bool:
    """
    Check if current time is during business hours (9 AM - 5 PM, Monday-Friday)

    Returns:
        True if during business hours, False otherwise
    """
    now = datetime.now()

    # Check if it's a weekday (Monday=0, Sunday=6)
    if now.weekday() >= 5:  # Saturday or Sunday
        return False

    # Check if it's between 9 AM and 5 PM
    if now.hour < 9 or now.hour >= 17:
        return False

    return True


def should_apply_now() -> bool:
    """
    Determine if it's a good time to apply (business hours + random factor)

    Returns:
        True if should apply now, False otherwise
    """
    if not is_business_hours():
        return False

    # Add some randomness to avoid patterns
    return random.random() > 0.3  # 70% chance during business hours


def get_application_window() -> tuple:
    """
    Get the best time window for applications

    Returns:
        Tuple of (start_hour, end_hour)
    """
    # Best times: 10 AM - 12 PM and 2 PM - 4 PM
    return (10, 16)


def calculate_success_rate(results: List[Dict[str, Any]]) -> float:
    """
    Calculate success rate from application results

    Args:
        results: List of application results

    Returns:
        Success rate as percentage
    """
    if not results:
        return 0.0

    successful = sum(
        1 for result in results if result.get('status') == 'applied')
    return (successful / len(results)) * 100


def get_failed_applications(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Get failed applications from results

    Args:
        results: List of application results

    Returns:
        List of failed applications
    """
    return [result for result in results if result.get('status') == 'failed']


def get_ats_breakdown(results: List[Dict[str, Any]]) -> Dict[str, Dict[str, int]]:
    """
    Get ATS platform breakdown from results

    Args:
        results: List of application results

    Returns:
        ATS breakdown dictionary
    """
    breakdown = {}

    for result in results:
        ats = result.get('ats_platform', 'unknown')
        status = result.get('status', 'unknown')

        if ats not in breakdown:
            breakdown[ats] = {'total': 0, 'success': 0, 'failed': 0}

        breakdown[ats]['total'] += 1

        if status == 'applied':
            breakdown[ats]['success'] += 1
        else:
            breakdown[ats]['failed'] += 1

    return breakdown


def export_results_to_csv(results: List[Dict[str, Any]], filename: str = None) -> str:
    """
    Export results to CSV file

    Args:
        results: List of application results
        filename: Output filename

    Returns:
        Path to exported file
    """
    import csv

    if not filename:
        timestamp = get_timestamp()
        filename = f"exports/application_results_{timestamp}.csv"

    # Ensure exports directory exists
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    if not results:
        logger.warning("No results to export")
        return filename

    # Get all possible keys from results
    all_keys = set()
    for result in results:
        all_keys.update(result.keys())

    # Write CSV
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=sorted(all_keys))
        writer.writeheader()
        writer.writerows(results)

    logger.info(f"Results exported to CSV: {filename}")
    return filename


def print_summary_stats(results: List[Dict[str, Any]]) -> None:
    """
    Print summary statistics

    Args:
        results: List of application results
    """
    if not results:
        print("No results to summarize")
        return

    total = len(results)
    successful = sum(1 for r in results if r.get('status') == 'applied')
    failed = sum(1 for r in results if r.get('status') == 'failed')
    success_rate = calculate_success_rate(results)

    print("\n" + "="*50)
    print("APPLICATION SUMMARY")
    print("="*50)
    print(f"Total Applications: {total}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {success_rate:.1f}%")

    # ATS breakdown
    ats_breakdown = get_ats_breakdown(results)
    if ats_breakdown:
        print("\nATS Platform Breakdown:")
        for ats, stats in ats_breakdown.items():
            ats_success_rate = (
                stats['success'] / stats['total']) * 100 if stats['total'] > 0 else 0
            print(
                f"  {ats}: {stats['success']}/{stats['total']} ({ats_success_rate:.1f}%)")

    print("="*50)

