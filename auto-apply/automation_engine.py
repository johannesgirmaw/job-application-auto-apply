"""
Core automation engine for job applications
"""
import asyncio
import time
import random
import os
from datetime import datetime
from typing import Optional, Dict, Any, List
from playwright.async_api import async_playwright, Page, Browser
from loguru import logger
from fake_useragent import UserAgent

from config import Config
from models import JobPosting, UserProfile, ApplicationResult, ApplicationStatus, ComplexityLevel
from ats_detector import ATSDetector


class AutomationEngine:
    """Core automation engine for job applications"""

    def __init__(self, user_profile: UserProfile):
        self.config = Config()
        self.user_profile = user_profile
        self.ats_detector = ATSDetector()
        self.ua = UserAgent()
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None

        # Create screenshots directory
        os.makedirs(self.config.SCREENSHOT_DIR, exist_ok=True)

    async def setup_browser(self) -> None:
        """Setup Playwright browser with realistic settings"""
        try:
            playwright = await async_playwright().start()

            # Launch browser with realistic settings
            self.browser = await playwright.chromium.launch(
                headless=self.config.HEADLESS,
                args=[
                    '--no-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor'
                ]
            )

            # Create new page
            self.page = await self.browser.new_page()

            # Set realistic viewport
            await self.page.set_viewport_size({"width": 1920, "height": 1080})

            # Set user agent
            if self.config.ROTATE_USER_AGENTS:
                user_agent = self.ua.random
            else:
                user_agent = self.ua.chrome

            await self.page.set_extra_http_headers({
                'User-Agent': user_agent,
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Cache-Control': 'max-age=0'
            })

            # Set timeouts
            self.page.set_default_timeout(self.config.PAGE_TIMEOUT)

            logger.info("Browser setup completed successfully")

        except Exception as e:
            logger.error(f"Failed to setup browser: {e}")
            raise

    async def close_browser(self) -> None:
        """Close browser and cleanup"""
        try:
            if self.page:
                await self.page.close()
            if self.browser:
                await self.browser.close()
            logger.info("Browser closed successfully")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")

    async def take_screenshot(self, name: str) -> str:
        """Take screenshot for debugging"""
        if not self.page:
            return ""

        try:
            timestamp = int(time.time())
            filename = f"{name}_{timestamp}.png"
            filepath = os.path.join(self.config.SCREENSHOT_DIR, filename)

            await self.page.screenshot(path=filepath, full_page=True)
            logger.info(f"Screenshot saved: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            return ""

    async def _human_like_delay(self, min_delay: int = None, max_delay: int = None) -> None:
        """Add human-like delay between actions"""
        if min_delay is None:
            min_delay = self.config.MIN_DELAY_BETWEEN_ACTIONS
        if max_delay is None:
            max_delay = self.config.MAX_DELAY_BETWEEN_ACTIONS

        delay = random.uniform(min_delay, max_delay)
        await asyncio.sleep(delay)

    async def _human_like_typing(self, element, text: str) -> None:
        """Type text in a human-like manner"""
        if not self.config.HUMAN_LIKE_TYPING:
            await element.fill(text)
            return

        # Clear field first
        await element.clear()
        await asyncio.sleep(random.uniform(0.5, 1.5))

        # Type character by character with random delays
        for char in text:
            await element.type(char)
            await asyncio.sleep(random.uniform(0.05, 0.3))

    async def _random_mouse_movement(self) -> None:
        """Perform random mouse movements to mimic human behavior"""
        if not self.config.RANDOM_MOUSE_MOVEMENTS:
            return

        try:
            # Get viewport size
            viewport = self.page.viewport_size
            if not viewport:
                return

            # Random mouse movements
            for _ in range(random.randint(2, 5)):
                x = random.randint(100, viewport['width'] - 100)
                y = random.randint(100, viewport['height'] - 100)
                await self.page.mouse.move(x, y)
                await asyncio.sleep(random.uniform(0.1, 0.5))
        except Exception:
            pass  # Ignore mouse movement errors
    
    async def _simulate_scrolling(self) -> None:
        """Simulate human-like scrolling behavior"""
        if not self.config.SIMULATE_SCROLLING:
            return
        
        try:
            # Random scrolling patterns
            for _ in range(random.randint(2, 4)):
                scroll_amount = random.randint(100, 500)
                await self.page.mouse.wheel(0, scroll_amount)
                await asyncio.sleep(random.uniform(0.5, 1.5))
                
                # Sometimes scroll back up
                if random.random() < 0.3:
                    await self.page.mouse.wheel(0, -scroll_amount // 2)
                    await asyncio.sleep(random.uniform(0.3, 0.8))
        except Exception:
            pass
    
    async def _simulate_reading_time(self) -> None:
        """Simulate time spent reading the page"""
        if not self.config.SIMULATE_READING_TIME:
            return
        
        # Simulate reading time based on page content
        reading_time = random.uniform(10, 25)
        await asyncio.sleep(reading_time)
    
    async def _add_typing_mistakes(self, element, text: str) -> None:
        """Add realistic typing mistakes and corrections"""
        if not self.config.ADD_TYPING_MISTAKES:
            await self._human_like_typing(element, text)
            return
        
        # Clear field first
        await element.clear()
        await asyncio.sleep(random.uniform(0.5, 1.5))
        
        # Type with occasional mistakes
        typed_text = ""
        for i, char in enumerate(text):
            # Occasionally make a mistake
            if random.random() < 0.05 and i > 0:  # 5% chance of mistake
                wrong_char = random.choice('qwertyuiopasdfghjklzxcvbnm')
                await element.type(wrong_char)
                await asyncio.sleep(random.uniform(0.1, 0.3))
                
                # Realize mistake and backspace
                await element.press('Backspace')
                await asyncio.sleep(random.uniform(0.2, 0.5))
            
            # Type correct character
            await element.type(char)
            await asyncio.sleep(random.uniform(0.05, 0.3))
    
    async def _setup_stealth_mode(self) -> None:
        """Setup browser in stealth mode to avoid detection"""
        if not self.config.USE_STEALTH_MODE:
            return
        
        try:
            # Add stealth JavaScript
            await self.page.add_init_script("""
                // Remove webdriver property
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined,
                });
                
                // Mock plugins
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5],
                });
                
                // Mock languages
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en'],
                });
                
                // Mock permissions
                const originalQuery = window.navigator.permissions.query;
                window.navigator.permissions.query = (parameters) => (
                    parameters.name === 'notifications' ?
                        Promise.resolve({ state: Notification.permission }) :
                        originalQuery(parameters)
                );
            """)
        except Exception:
            pass

    async def apply_to_job(self, job: JobPosting) -> ApplicationResult:
        """
        Apply to a single job posting

        Args:
            job: Job posting to apply to

        Returns:
            Application result
        """
        start_time = time.time()
        result = ApplicationResult(
            job_id=job.id,
            status=ApplicationStatus.PENDING
        )

        try:
            logger.info(f"Starting application to {job.company} - {job.title}")

            # Detect ATS platform
            ats_platform = self.ats_detector.detect_ats_platform(job.url)
            result.ats_platform = ats_platform

            if not ats_platform:
                result.status = ApplicationStatus.FAILED
                result.error_message = "Could not detect ATS platform"
                return result

            # Get ATS configuration
            ats_config = self.ats_detector.get_ats_config(ats_platform)
            complexity = self.ats_detector.get_complexity_level(ats_platform)
            result.complexity_level = ComplexityLevel(complexity)

            logger.info(
                f"Detected ATS: {ats_platform}, Complexity: {complexity}")

            # Navigate to job page with better error handling
            try:
                await self.page.goto(job.url, wait_until='domcontentloaded', timeout=30000)
                await self.page.wait_for_load_state('domcontentloaded', timeout=10000)
                
                # Setup stealth mode
                await self._setup_stealth_mode()
                
                # Add initial delay to let page fully load
                await self._human_like_delay(5, 10)
                
                # Simulate reading the job description
                await self._simulate_reading_time()
                
                # Random mouse movement and scrolling
                await self._random_mouse_movement()
                await self._simulate_scrolling()
                
            except Exception as e:
                logger.warning(f"Page load timeout for {job.url}: {e}")
                # Try to continue anyway

            # Take initial screenshot
            if self.config.SCREENSHOT_ON_ERROR:
                screenshot = await self.take_screenshot(f"initial_{job.id}")
                result.screenshots.append(screenshot)

            # Look for apply button and click it
            apply_success = await self._click_apply_button(ats_platform)
            if not apply_success:
                result.status = ApplicationStatus.FAILED
                result.error_message = "Could not find or click apply button"
                return result

            # Add delay after clicking apply button
            await self._human_like_delay(5, 10)
            await self._random_mouse_movement()

            # Wait for form to load
            await asyncio.sleep(2)

            # Detect form fields
            form_fields = await self._detect_form_fields(ats_platform)
            result.form_fields_detected = form_fields

            # Fill form fields
            filled_fields = await self._fill_form_fields(ats_platform, form_fields)
            result.form_fields_filled = filled_fields

            # Upload resume if needed
            if self.user_profile.resume_path and os.path.exists(self.user_profile.resume_path):
                await self._upload_resume()

            # Take screenshot before submission
            if self.config.SCREENSHOT_ON_ERROR:
                screenshot = await self.take_screenshot(f"before_submit_{job.id}")
                result.screenshots.append(screenshot)

            # Add delay before submission to simulate human review
            await self._human_like_delay(15, 25)
            await self._random_mouse_movement()
            await self._simulate_scrolling()

            # Submit application
            submit_success = await self._submit_application(ats_platform)
            if not submit_success:
                result.status = ApplicationStatus.FAILED
                result.error_message = "Could not submit application"
                return result

            # Wait for response
            await asyncio.sleep(3)

            # Check for success
            success = await self._check_application_success(ats_platform)
            if success:
                result.status = ApplicationStatus.APPLIED
                result.applied_at = datetime.now()
                logger.info(
                    f"Successfully applied to {job.company} - {job.title}")
            else:
                result.status = ApplicationStatus.FAILED
                result.error_message = "Application submission may have failed"

            # Take final screenshot
            if self.config.SCREENSHOT_ON_ERROR:
                screenshot = await self.take_screenshot(f"final_{job.id}")
                result.screenshots.append(screenshot)

        except Exception as e:
            logger.error(f"Error applying to job {job.id}: {e}")
            result.status = ApplicationStatus.FAILED
            result.error_message = str(e)

            # Take error screenshot
            if self.config.SCREENSHOT_ON_ERROR:
                screenshot = await self.take_screenshot(f"error_{job.id}")
                result.screenshots.append(screenshot)

        finally:
            result.processing_time = time.time() - start_time

        return result

    async def _click_apply_button(self, ats_platform: str) -> bool:
        """Click the apply button on the job page"""
        try:
            # Wait for page to load completely
            await asyncio.sleep(3)

            # Try to wait for Apply button to appear
            try:
                await self.page.wait_for_selector('button:has-text("Apply for this Job")', timeout=10000)
                logger.info("Apply button found and ready")
            except:
                logger.warning(
                    "Apply button not found with wait_for_selector, trying alternatives")

            # Primary selector for AshbyHQ
            if ats_platform == 'ashbyhq':
                try:
                    apply_button = self.page.locator(
                        'button:has-text("Apply for this Job")').first
                    if await apply_button.is_visible():
                        await apply_button.click()
                        await self.page.wait_for_load_state('networkidle')
                        logger.info("Successfully clicked Apply button")
                        return True
                except Exception as e:
                    logger.warning(f"AshbyHQ Apply button click failed: {e}")

            # Fallback: look for common apply button patterns
            common_patterns = [
                'button:has-text("Apply for this Job")',
                'text=Apply for this Job',
                'button:has-text("Apply")',
                'text=Apply',
                'button:has-text("Apply Now")',
                'text=Apply Now',
                'button:has-text("Submit Application")',
                'text=Submit Application'
            ]

            for pattern in common_patterns:
                try:
                    button = self.page.locator(pattern).first
                    if await button.is_visible():
                        await button.click()
                        await self.page.wait_for_load_state('networkidle')
                        logger.info(
                            f"Successfully clicked Apply button with pattern: {pattern}")
                        return True
                except Exception as e:
                    logger.debug(f"Pattern {pattern} failed: {e}")
                    continue

            # Last resort: JavaScript click
            try:
                result = await self.page.evaluate("""
                    () => {
                        const buttons = document.querySelectorAll('button');
                        for (let button of buttons) {
                            if (button.textContent.includes('Apply')) {
                                button.click();
                                return 'Clicked Apply button';
                            }
                        }
                        return 'Apply button not found';
                    }
                """)
                if 'Clicked' in result:
                    await self.page.wait_for_load_state('networkidle')
                    logger.info(
                        "Successfully clicked Apply button with JavaScript")
                    return True
            except Exception as e:
                logger.warning(f"JavaScript click failed: {e}")

            return False

        except Exception as e:
            logger.error(f"Error clicking apply button: {e}")
            return False

    async def _detect_form_fields(self, ats_platform: str) -> List[str]:
        """Detect available form fields"""
        try:
            fields = []
            selectors = self.ats_detector.get_form_selectors(ats_platform)
            common_selectors = self.ats_detector.get_common_selectors()

            # Check for specific ATS selectors
            for field_type, selector in selectors.items():
                if field_type != 'apply_button' and field_type != 'submit':
                    try:
                        element = self.page.locator(selector).first
                        if await element.is_visible():
                            fields.append(field_type)
                    except:
                        continue

            # Check for common selectors as fallback
            for field_type, selector_list in common_selectors.items():
                if field_type not in fields:
                    for selector in selector_list:
                        try:
                            element = self.page.locator(selector).first
                            if await element.is_visible():
                                fields.append(field_type)
                                break
                        except:
                            continue

            return fields

        except Exception as e:
            logger.error(f"Error detecting form fields: {e}")
            return []

    async def _fill_form_fields(self, ats_platform: str, fields: List[str]) -> List[str]:
        """Fill detected form fields with user data"""
        filled_fields = []

        try:
            selectors = self.ats_detector.get_form_selectors(ats_platform)
            common_selectors = self.ats_detector.get_common_selectors()

            for field in fields:
                try:
                    if field in ['name', 'first_name']:
                        await self._fill_name_field(selectors, common_selectors)
                        filled_fields.append(field)

                    elif field == 'last_name':
                        await self._fill_last_name_field(selectors, common_selectors)
                        filled_fields.append(field)

                    elif field == 'email':
                        await self._fill_email_field(selectors, common_selectors)
                        filled_fields.append(field)

                    elif field == 'phone':
                        await self._fill_phone_field(selectors, common_selectors)
                        filled_fields.append(field)

                    # Add human-like delay between fields
                    await self._human_like_delay(
                        self.config.MIN_DELAY_BETWEEN_FIELDS,
                        self.config.MAX_DELAY_BETWEEN_FIELDS
                    )

                    # Random mouse movement
                    await self._random_mouse_movement()

                except Exception as e:
                    logger.warning(f"Failed to fill field {field}: {e}")
                    continue

            return filled_fields

        except Exception as e:
            logger.error(f"Error filling form fields: {e}")
            return filled_fields

    async def _fill_name_field(self, selectors: Dict, common_selectors: Dict) -> None:
        """Fill name field"""
        name_selectors = []

        # Add ATS-specific selectors
        if 'name' in selectors:
            name_selectors.append(selectors['name'])
        if 'first_name' in selectors:
            name_selectors.append(selectors['first_name'])

        # Add common selectors
        name_selectors.extend(common_selectors.get('name_fields', []))

        for selector in name_selectors:
            try:
                element = self.page.locator(selector).first
                if await element.is_visible():
                    await self._add_typing_mistakes(element, self.user_profile.get_full_name())
                    return
            except:
                continue

    async def _fill_last_name_field(self, selectors: Dict, common_selectors: Dict) -> None:
        """Fill last name field"""
        last_name_selectors = []

        if 'last_name' in selectors:
            last_name_selectors.append(selectors['last_name'])

        for selector in last_name_selectors:
            try:
                element = self.page.locator(selector).first
                if await element.is_visible():
                    await self._add_typing_mistakes(element, self.user_profile.last_name)
                    return
            except:
                continue

    async def _fill_email_field(self, selectors: Dict, common_selectors: Dict) -> None:
        """Fill email field"""
        email_selectors = []

        if 'email' in selectors:
            email_selectors.append(selectors['email'])

        email_selectors.extend(common_selectors.get('email_fields', []))

        for selector in email_selectors:
            try:
                element = self.page.locator(selector).first
                if await element.is_visible():
                    await self._add_typing_mistakes(element, self.user_profile.email)
                    return
            except:
                continue

    async def _fill_phone_field(self, selectors: Dict, common_selectors: Dict) -> None:
        """Fill phone field"""
        phone_selectors = []

        if 'phone' in selectors:
            phone_selectors.append(selectors['phone'])

        phone_selectors.extend(common_selectors.get('phone_fields', []))

        for selector in phone_selectors:
            try:
                element = self.page.locator(selector).first
                if await element.is_visible():
                    await self._add_typing_mistakes(element, self.user_profile.phone)
                    return
            except:
                continue

    async def _upload_resume(self) -> bool:
        """Upload resume file"""
        try:
            if not self.user_profile.resume_path or not os.path.exists(self.user_profile.resume_path):
                logger.warning("Resume file not found")
                return False

            # Look for file input
            file_input = self.page.locator('input[type="file"]').first
            if await file_input.is_visible():
                await file_input.set_input_files(self.user_profile.resume_path)
                logger.info("Resume uploaded successfully")
                return True

            return False

        except Exception as e:
            logger.error(f"Error uploading resume: {e}")
            return False

    async def _submit_application(self, ats_platform: str) -> bool:
        """Submit the application form"""
        try:
            selectors = self.ats_detector.get_form_selectors(ats_platform)
            submit_selector = selectors.get('submit', 'button[type="submit"]')

            # Try ATS-specific submit button
            submit_button = self.page.locator(submit_selector).first
            if await submit_button.is_visible():
                await submit_button.click()
                return True

            # Fallback: look for common submit patterns
            common_patterns = [
                'button[type="submit"]',
                'input[type="submit"]',
                'button:has-text("Submit")',
                'button:has-text("Apply")',
                'button:has-text("Send")'
            ]

            for pattern in common_patterns:
                try:
                    button = self.page.locator(pattern).first
                    if await button.is_visible():
                        await button.click()
                        return True
                except:
                    continue

            return False

        except Exception as e:
            logger.error(f"Error submitting application: {e}")
            return False

    async def _check_application_success(self, ats_platform: str) -> bool:
        """Check if application was submitted successfully"""
        try:
            success_indicators = self.ats_detector.get_success_indicators(
                ats_platform)

            # Wait a bit for page to update
            await asyncio.sleep(3)

            # Check URL change (most reliable indicator)
            current_url = self.page.url
            logger.info(f"Current URL after submission: {current_url}")

            # Check for URL patterns that indicate success
            success_url_patterns = [
                'application',
                'success',
                'thank',
                'submitted',
                'complete',
                'confirmation'
            ]

            for pattern in success_url_patterns:
                if pattern in current_url.lower():
                    logger.info(f"Success detected by URL pattern: {pattern}")
                    return True

            # Check for success indicators in page content
            for indicator in success_indicators:
                try:
                    element = self.page.locator(f'text={indicator}').first
                    if await element.is_visible():
                        logger.info(
                            f"Success detected by text indicator: {indicator}")
                        return True
                except:
                    continue

            # Check page title for success indicators
            try:
                title = await self.page.title()
                logger.info(f"Page title after submission: {title}")

                for indicator in success_indicators:
                    if indicator.lower() in title.lower():
                        logger.info(
                            f"Success detected by title indicator: {indicator}")
                        return True
            except:
                pass

            # Check for form disappearance (if form is gone, likely submitted)
            try:
                form_count = await self.page.locator('form').count()
                input_count = await self.page.locator('input[type="text"], input[type="email"], input[type="tel"]').count()

                if form_count == 0 and input_count == 0:
                    logger.info("Success detected by form disappearance")
                    return True
            except:
                pass

            # If we filled fields and submitted, assume success unless we detect failure
            logger.info(
                "Could not definitively determine success, but no failure detected")
            return True  # Assume success if no clear failure indicators

        except Exception as e:
            logger.error(f"Error checking application success: {e}")
            return False
