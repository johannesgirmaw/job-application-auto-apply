#!/usr/bin/env python3
"""
Test the Apply button selector specifically
"""
from utils import setup_logging, create_directories
from models import UserProfile
from automation_engine import AutomationEngine
import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


async def test_apply_button_selector():
    """Test the Apply button selector specifically"""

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

    # Initialize automation engine
    engine = AutomationEngine(user_profile)

    try:
        await engine.setup_browser()

        # Navigate to the page
        print("Navigating to job page...")
        await engine.page.goto("https://jobs.ashbyhq.com/notion/86cba9c4-6a8a-4ac3-b43f-baba8f06eb56", wait_until='domcontentloaded', timeout=30000)
        await asyncio.sleep(3)

        # Test the specific selector from config
        print("Testing Apply button selector...")

        # Get the selector from config
        from config import Config
        config = Config()
        ashby_config = config.ATS_CONFIGS['ashbyhq']
        apply_selector = ashby_config['form_selectors']['apply_button']

        print(f"Using selector: {apply_selector}")

        # Split the selector (it has multiple options)
        selectors = [s.strip() for s in apply_selector.split(',')]

        for i, selector in enumerate(selectors):
            print(f"\nTesting selector {i+1}: {selector}")

            try:
                element = engine.page.locator(selector).first
                is_visible = await element.is_visible()
                count = await engine.page.locator(selector).count()

                print(f"  Count: {count}")
                print(f"  Visible: {is_visible}")

                if is_visible:
                    print(f"  ✅ Found element!")

                    # Try to click it
                    try:
                        await element.click()
                        print(f"  ✅ Successfully clicked!")

                        # Wait a bit and check if we navigated
                        await asyncio.sleep(2)
                        new_url = engine.page.url
                        print(f"  New URL: {new_url}")

                        if 'application' in new_url:
                            print(f"  ✅ Successfully navigated to application page!")
                        else:
                            print(f"  ⚠️ Still on same page")

                        break
                    except Exception as e:
                        print(f"  ❌ Click failed: {e}")
                else:
                    print(f"  ❌ Element not visible")

            except Exception as e:
                print(f"  ❌ Error with selector: {e}")

        # Take final screenshot
        screenshot = await engine.take_screenshot("test_apply_click")
        print(f"\nFinal screenshot: {screenshot}")

    except Exception as e:
        print(f"Error during test: {e}")
    finally:
        await engine.close_browser()

if __name__ == "__main__":
    asyncio.run(test_apply_button_selector())

