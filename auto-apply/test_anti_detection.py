#!/usr/bin/env python3
"""
Test anti-detection with a different company
"""
from automation_engine import AutomationEngine
from models import UserProfile, JobPosting
from utils import setup_logging, create_directories
import sys
import os
import asyncio

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


async def test_anti_detection():
    """Test anti-detection with a different company"""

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

    # Test with Color (different ATS - CareerPuck)
    test_job = JobPosting(
        id="color_test",
        title="Full Stack Software Engineer II",
        company="Color",
        location="San Francisco, CA",
        description="Test job for anti-detection",
        url="https://app.careerpuck.com/job-board/color/job/d770b3aa-f5c1-4482-b647-ccb98684889e"
    )

    # Initialize automation engine
    engine = AutomationEngine(user_profile)

    try:
        await engine.setup_browser()

        # Apply to job
        print("Testing anti-detection with Color...")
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
            print("🎉 SUCCESS! Anti-detection working!")
        elif result.status.value == 'failed':
            print("❌ FAILED: Check error message")
        else:
            print(f"⚠️ UNKNOWN: Status is {result.status.value}")

        return result.status.value == 'applied'

    except Exception as e:
        print(f"Error during test: {e}")
        return False
    finally:
        await engine.close_browser()

if __name__ == "__main__":
    success = asyncio.run(test_anti_detection())
    print(f"\nTest result: {'SUCCESS' if success else 'FAILED'}")
