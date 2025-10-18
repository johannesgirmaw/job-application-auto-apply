#!/usr/bin/env python3
"""
Test with a different Notion job
"""
from utils import setup_logging, create_directories
from models import UserProfile, JobPosting
from automation_engine import AutomationEngine
import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


async def test_different_job():
    """Test with a different Notion job"""

    setup_logging("INFO")
    create_directories()

    # Create user profile
    user_profile = UserProfile(
        first_name="Test",
        last_name="User",
        email="test@example.com",
        phone="123-456-7890",
        resume_path="resumes/resume.pdf"
    )

    # Try a different Notion job
    test_job = JobPosting(
        id="different_test",
        title="Business Development Representative",
        company="Notion",
        location="Dublin, Ireland",
        description="Test job for different position",
        url="https://jobs.ashbyhq.com/notion/aec0c8f3-0c6b-4748-bbe6-11dcb88b4867"
    )

    # Initialize automation engine
    engine = AutomationEngine(user_profile)

    try:
        await engine.setup_browser()

        # Apply to job
        print("Testing different Notion job...")
        result = await engine.apply_to_job(test_job)

        print(f"\n=== APPLICATION RESULT ===")
        print(f"Status: {result.status.value}")
        print(f"ATS Platform: {result.ats_platform}")
        print(f"Processing Time: {result.processing_time:.2f}s")
        print(f"Fields Detected: {result.form_fields_detected}")
        print(f"Fields Filled: {result.form_fields_filled}")

        if result.error_message:
            print(f"Error: {result.error_message}")

        if result.status.value == 'applied':
            print("🎉 SUCCESS! Application completed successfully!")
        elif result.status.value == 'failed':
            print("❌ FAILED: Application did not complete successfully")
        else:
            print(f"⚠️ UNKNOWN: Status is {result.status.value}")

        return result.status.value == 'applied'

    except Exception as e:
        print(f"Error during test: {e}")
        return False
    finally:
        await engine.close_browser()

if __name__ == "__main__":
    success = asyncio.run(test_different_job())
    print(f"\nTest result: {'SUCCESS' if success else 'FAILED'}")

