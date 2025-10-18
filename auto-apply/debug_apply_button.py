#!/usr/bin/env python3
"""
Quick test script to debug the Apply button issue
"""
from utils import setup_logging, create_directories
from models import UserProfile, JobPosting
from automation_engine import AutomationEngine
import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


async def debug_apply_button():
    """Debug the Apply button detection"""

    setup_logging("DEBUG")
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
        id="debug_test",
        title="Test Job",
        company="Notion",
        location="San Francisco, CA",
        description="Test job for debugging",
        url="https://jobs.ashbyhq.com/notion/86cba9c4-6a8a-4ac3-b43f-baba8f06eb56"
    )

    # Initialize automation engine
    engine = AutomationEngine(user_profile)

    try:
        await engine.setup_browser()

        # Navigate to the page
        print("Navigating to job page...")
        await engine.page.goto(test_job.url, wait_until='domcontentloaded', timeout=30000)
        await asyncio.sleep(3)  # Wait for dynamic content

        # Take screenshot
        screenshot = await engine.take_screenshot("debug_page")
        print(f"Screenshot saved: {screenshot}")

        # Try different selectors for Apply button
        apply_selectors = [
            'text=Apply',
            'button:has-text("Apply")',
            'a:has-text("Apply")',
            '[data-testid*="apply"]',
            '.apply-button',
            '#apply-button',
            'button[class*="apply"]',
            'a[class*="apply"]',
            'button:has-text("Apply for this job")',
            'a:has-text("Apply for this job")',
            'button:has-text("Apply Now")',
            'a:has-text("Apply Now")',
            'button:has-text("Submit Application")',
            'a:has-text("Submit Application")',
            'button[type="submit"]',
            'input[type="submit"]'
        ]

        print("\nTesting Apply button selectors:")
        for i, selector in enumerate(apply_selectors):
            try:
                element = engine.page.locator(selector).first
                is_visible = await element.is_visible()
                count = await engine.page.locator(selector).count()
                print(
                    f"{i+1:2d}. {selector:<40} | Visible: {is_visible:<5} | Count: {count}")

                if is_visible:
                    print(
                        f"    ✅ Found Apply button with selector: {selector}")
                    break
            except Exception as e:
                print(f"{i+1:2d}. {selector:<40} | Error: {str(e)[:30]}")

        # Get page title and URL
        title = await engine.page.title()
        url = engine.page.url
        print(f"\nPage Title: {title}")
        print(f"Current URL: {url}")

        # Check if we're on the right page
        if "notion" in url.lower() and "jobs" in url.lower():
            print("✅ Successfully navigated to Notion jobs page")
        else:
            print("❌ May not be on the correct page")

    except Exception as e:
        print(f"Error during debugging: {e}")
    finally:
        await engine.close_browser()

if __name__ == "__main__":
    asyncio.run(debug_apply_button())

