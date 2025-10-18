#!/usr/bin/env python3
"""
Comprehensive test to find the Apply button
"""
from utils import setup_logging, create_directories
from models import UserProfile
from automation_engine import AutomationEngine
import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


async def comprehensive_apply_test():
    """Comprehensive test to find and click Apply button"""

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

        # Wait longer for dynamic content
        print("Waiting for dynamic content to load...")
        await asyncio.sleep(5)

        # Try to wait for the Apply button specifically
        print("Waiting for Apply button to appear...")
        try:
            await engine.page.wait_for_selector('button:has-text("Apply for this Job")', timeout=10000)
            print("✅ Apply button found!")
        except:
            print("⚠️ Apply button not found with wait_for_selector")

        # Take screenshot
        screenshot = await engine.take_screenshot("comprehensive_test")
        print(f"Screenshot: {screenshot}")

        # Test all possible selectors
        selectors_to_test = [
            'button:has-text("Apply for this Job")',
            'text=Apply for this Job',
            'a:has-text("Apply for this Job")',
            'button[class*="apply"]',
            'a[class*="apply"]',
            'button[data-testid*="apply"]',
            'a[data-testid*="apply"]',
            'button',
            'a'
        ]

        print("\n=== TESTING ALL SELECTORS ===")
        for i, selector in enumerate(selectors_to_test):
            try:
                count = await engine.page.locator(selector).count()
                print(f"{i+1:2d}. {selector:<40} | Count: {count}")

                if count > 0:
                    # Check each element
                    for j in range(min(count, 3)):  # Check first 3 elements
                        element = engine.page.locator(selector).nth(j)
                        try:
                            text = await element.text_content()
                            is_visible = await element.is_visible()
                            tag_name = await element.evaluate('el => el.tagName')
                            print(
                                f"    Element {j+1}: '{text}' ({tag_name}, Visible: {is_visible})")

                            if 'apply' in text.lower() and is_visible:
                                print(f"    🎯 FOUND APPLY ELEMENT!")
                                try:
                                    await element.click()
                                    print(f"    ✅ Clicked successfully!")

                                    # Wait and check URL
                                    await asyncio.sleep(2)
                                    new_url = engine.page.url
                                    print(f"    New URL: {new_url}")

                                    if 'application' in new_url:
                                        print(
                                            f"    🎉 SUCCESS! Navigated to application page!")
                                        return True

                                except Exception as e:
                                    print(f"    ❌ Click failed: {e}")
                        except Exception as e:
                            print(f"    Error reading element {j+1}: {e}")

            except Exception as e:
                print(f"{i+1:2d}. {selector:<40} | Error: {e}")

        # Try JavaScript click
        print("\n=== TRYING JAVASCRIPT CLICK ===")
        try:
            result = await engine.page.evaluate("""
                () => {
                    const buttons = document.querySelectorAll('button');
                    for (let button of buttons) {
                        if (button.textContent.includes('Apply for this Job')) {
                            button.click();
                            return 'Clicked Apply button';
                        }
                    }
                    return 'Apply button not found';
                }
            """)
            print(f"JavaScript result: {result}")

            if 'Clicked' in result:
                await asyncio.sleep(2)
                new_url = engine.page.url
                print(f"New URL after JS click: {new_url}")

                if 'application' in new_url:
                    print("🎉 SUCCESS with JavaScript click!")
                    return True

        except Exception as e:
            print(f"JavaScript click failed: {e}")

        return False

    except Exception as e:
        print(f"Error during test: {e}")
        return False
    finally:
        await engine.close_browser()

if __name__ == "__main__":
    success = asyncio.run(comprehensive_apply_test())
    print(f"\nTest result: {'SUCCESS' if success else 'FAILED'}")

