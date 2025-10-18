#!/usr/bin/env python3
"""
Enhanced debug script to analyze the job page content
"""
from utils import setup_logging, create_directories
from models import UserProfile, JobPosting
from automation_engine import AutomationEngine
import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


async def analyze_job_page():
    """Analyze the job page content in detail"""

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

        # Wait for dynamic content to load
        print("Waiting for dynamic content...")
        await asyncio.sleep(5)

        # Take screenshot
        screenshot = await engine.take_screenshot("analyzed_page")
        print(f"Screenshot saved: {screenshot}")

        # Get page content
        print("\n=== PAGE ANALYSIS ===")

        # Page title and URL
        title = await engine.page.title()
        url = engine.page.url
        print(f"Title: {title}")
        print(f"URL: {url}")

        # Check for common elements
        print("\n=== ELEMENT ANALYSIS ===")

        # All buttons on the page
        buttons = await engine.page.locator('button').all()
        print(f"Total buttons found: {len(buttons)}")

        for i, button in enumerate(buttons[:10]):  # Show first 10 buttons
            try:
                text = await button.text_content()
                is_visible = await button.is_visible()
                print(f"Button {i+1}: '{text}' (Visible: {is_visible})")
            except:
                print(f"Button {i+1}: [Error reading button]")

        # All links on the page
        links = await engine.page.locator('a').all()
        print(f"\nTotal links found: {len(links)}")

        apply_links = []
        for i, link in enumerate(links[:20]):  # Show first 20 links
            try:
                text = await link.text_content()
                href = await link.get_attribute('href')
                is_visible = await link.is_visible()
                if 'apply' in text.lower() or 'apply' in (href or '').lower():
                    apply_links.append((text, href, is_visible))
                if i < 10:  # Show first 10 links
                    print(
                        f"Link {i+1}: '{text}' -> {href} (Visible: {is_visible})")
            except:
                print(f"Link {i+1}: [Error reading link]")

        if apply_links:
            print(f"\n=== APPLY LINKS FOUND ===")
            for text, href, visible in apply_links:
                print(f"Apply Link: '{text}' -> {href} (Visible: {visible})")
        else:
            print(f"\n=== NO APPLY LINKS FOUND ===")

        # Check for forms
        forms = await engine.page.locator('form').count()
        print(f"\nTotal forms found: {forms}")

        # Check for input fields
        inputs = await engine.page.locator('input').count()
        print(f"Total input fields found: {inputs}")

        # Check page source for "apply" text
        page_content = await engine.page.content()
        apply_count = page_content.lower().count('apply')
        print(f"\nWord 'apply' appears {apply_count} times in page source")

        # Look for specific AshbyHQ patterns
        print(f"\n=== ASHBYHQ SPECIFIC ANALYSIS ===")

        # Check for AshbyHQ specific elements
        ashby_elements = [
            '[data-testid*="apply"]',
            '[data-testid*="button"]',
            '.ashby-button',
            '.ashby-apply',
            '[class*="ashby"]',
            '[id*="ashby"]'
        ]

        for selector in ashby_elements:
            count = await engine.page.locator(selector).count()
            if count > 0:
                print(f"Found {count} elements matching: {selector}")

        # Check if page has loaded completely
        print(f"\n=== PAGE LOAD STATUS ===")
        try:
            await engine.page.wait_for_load_state('networkidle', timeout=5000)
            print("✅ Page fully loaded (networkidle)")
        except:
            print("⚠️ Page may still be loading")

        # Check for JavaScript errors
        print(f"\n=== JAVASCRIPT STATUS ===")
        try:
            # Try to execute some JavaScript
            result = await engine.page.evaluate("document.readyState")
            print(f"Document ready state: {result}")

            # Check if there are any hidden elements
            hidden_elements = await engine.page.evaluate("""
                () => {
                    const elements = document.querySelectorAll('*');
                    let hidden = 0;
                    elements.forEach(el => {
                        const style = window.getComputedStyle(el);
                        if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') {
                            hidden++;
                        }
                    });
                    return hidden;
                }
            """)
            print(f"Hidden elements on page: {hidden_elements}")

        except Exception as e:
            print(f"JavaScript evaluation error: {e}")

    except Exception as e:
        print(f"Error during analysis: {e}")
    finally:
        await engine.close_browser()

if __name__ == "__main__":
    asyncio.run(analyze_job_page())

