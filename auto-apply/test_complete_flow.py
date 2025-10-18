#!/usr/bin/env python3
"""
Test the complete application flow
"""
from utils import setup_logging, create_directories
from models import UserProfile, JobPosting
from automation_engine import AutomationEngine
import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


async def test_complete_flow():
    """Test the complete application flow"""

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

    # Create test job
    test_job = JobPosting(
        id="complete_test",
        title="Test Job",
        company="Notion",
        location="San Francisco, CA",
        description="Test job for complete flow",
        url="https://jobs.ashbyhq.com/notion/86cba9c4-6a8a-4ac3-b43f-baba8f06eb56"
    )

    # Initialize automation engine
    engine = AutomationEngine(user_profile)

    try:
        await engine.setup_browser()

        # Apply to job
        print("Starting complete application flow...")
        result = await engine.apply_to_job(test_job)

        print(f"\n=== APPLICATION RESULT ===")
        print(f"Status: {result.status.value}")
        print(f"ATS Platform: {result.ats_platform}")
        print(
            f"Complexity: {result.complexity_level.value if result.complexity_level else 'Unknown'}")
        print(f"Processing Time: {result.processing_time:.2f}s")
        print(f"Fields Detected: {result.form_fields_detected}")
        print(f"Fields Filled: {result.form_fields_filled}")
        print(f"Screenshots: {len(result.screenshots)}")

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
    success = asyncio.run(test_complete_flow())
    print(f"\nTest result: {'SUCCESS' if success else 'FAILED'}")

