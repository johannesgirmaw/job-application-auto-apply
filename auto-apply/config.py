"""
Configuration settings for job application automation
"""
import os
from typing import Dict, List
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuration class for automation settings"""

    # Browser settings
    HEADLESS = os.getenv('HEADLESS', 'true').lower() == 'true'
    BROWSER_TIMEOUT = int(os.getenv('BROWSER_TIMEOUT', '30000'))
    PAGE_TIMEOUT = int(os.getenv('PAGE_TIMEOUT', '30000'))

    # Application limits
    MAX_APPLICATIONS_PER_DAY = int(os.getenv('MAX_APPLICATIONS_PER_DAY', '10'))
    MIN_DELAY_BETWEEN_APPLICATIONS = int(
        os.getenv('MIN_DELAY_BETWEEN_APPLICATIONS', '600'))  # 10 minutes
    MAX_DELAY_BETWEEN_APPLICATIONS = int(
        os.getenv('MAX_DELAY_BETWEEN_APPLICATIONS', '1200'))  # 20 minutes

    # Retry settings
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
    RETRY_DELAY = int(os.getenv('RETRY_DELAY', '60'))  # 1 minute

    # Screenshot settings
    SCREENSHOT_ON_ERROR = os.getenv(
        'SCREENSHOT_ON_ERROR', 'true').lower() == 'true'
    SCREENSHOT_DIR = os.getenv('SCREENSHOT_DIR', 'screenshots')

    # User agent rotation
    ROTATE_USER_AGENTS = os.getenv(
        'ROTATE_USER_AGENTS', 'true').lower() == 'true'

    # Anti-detection settings
    MIN_DELAY_BETWEEN_FIELDS = int(os.getenv('MIN_DELAY_BETWEEN_FIELDS', '5'))
    MAX_DELAY_BETWEEN_FIELDS = int(os.getenv('MAX_DELAY_BETWEEN_FIELDS', '12'))
    MIN_DELAY_BETWEEN_ACTIONS = int(
        os.getenv('MIN_DELAY_BETWEEN_ACTIONS', '8'))
    MAX_DELAY_BETWEEN_ACTIONS = int(
        os.getenv('MAX_DELAY_BETWEEN_ACTIONS', '18'))
    HUMAN_LIKE_TYPING = os.getenv(
        'HUMAN_LIKE_TYPING', 'true').lower() == 'true'
    RANDOM_MOUSE_MOVEMENTS = os.getenv(
        'RANDOM_MOUSE_MOVEMENTS', 'true').lower() == 'true'
    
    # Advanced anti-detection
    USE_STEALTH_MODE = os.getenv('USE_STEALTH_MODE', 'true').lower() == 'true'
    SIMULATE_SCROLLING = os.getenv('SIMULATE_SCROLLING', 'true').lower() == 'true'
    ADD_TYPING_MISTAKES = os.getenv('ADD_TYPING_MISTAKES', 'true').lower() == 'true'
    SIMULATE_READING_TIME = os.getenv('SIMULATE_READING_TIME', 'true').lower() == 'true'

    # ATS Platform configurations
    ATS_CONFIGS = {
        'ashbyhq': {
            'url_patterns': ['jobs.ashbyhq.com'],
            'form_selectors': {
                'name': 'input[name*="name"], input[placeholder*="name"]',
                'email': 'input[type="email"], input[name*="email"]',
                'phone': 'input[name*="phone"], input[type="tel"]',
                'resume': 'input[type="file"]',
                'submit': 'button[type="submit"], input[type="submit"]',
                'apply_button': 'text=Apply for this Job, button:has-text("Apply for this Job")'
            },
            'complexity': 'easy',
            'success_indicators': ['Thank you', 'Application submitted', 'Success']
        },
        'greenhouse': {
            'url_patterns': ['boards.greenhouse.io'],
            'form_selectors': {
                'first_name': 'input[id*="first_name"]',
                'last_name': 'input[id*="last_name"]',
                'email': 'input[id*="email"]',
                'phone': 'input[id*="phone"]',
                'resume': 'input[type="file"]',
                'submit': 'input[type="submit"]',
                'apply_button': 'text=Apply for this job'
            },
            'complexity': 'medium',
            'success_indicators': ['Thank you', 'Application received']
        },
        'lever': {
            'url_patterns': ['jobs.lever.co'],
            'form_selectors': {
                'name': 'input[name*="name"]',
                'email': 'input[type="email"]',
                'phone': 'input[name*="phone"]',
                'resume': 'input[type="file"]',
                'submit': 'button[type="submit"]',
                'apply_button': 'text=Apply for this job'
            },
            'complexity': 'easy',
            'success_indicators': ['Thank you', 'Application submitted']
        },
        'workday': {
            'url_patterns': ['workday.com'],
            'form_selectors': {
                'name': 'input[data-automation-id="name"]',
                'email': 'input[data-automation-id="email"]',
                'phone': 'input[data-automation-id="phone"]',
                'resume': 'input[type="file"]',
                'submit': 'button[data-automation-id="submit"]',
                'apply_button': 'text=Apply'
            },
            'complexity': 'hard',
            'success_indicators': ['Application submitted', 'Thank you']
        },
        'careerpuck': {
            'url_patterns': ['app.careerpuck.com'],
            'form_selectors': {
                'name': 'input[name*="name"], input[placeholder*="name"]',
                'email': 'input[type="email"], input[name*="email"]',
                'phone': 'input[name*="phone"], input[type="tel"]',
                'resume': 'input[type="file"]',
                'submit': 'button[type="submit"], input[type="submit"]',
                'apply_button': 'text=Apply, button:has-text("Apply")'
            },
            'complexity': 'medium',
            'success_indicators': ['Thank you', 'Application submitted', 'Success']
        }
    }

    # Common form field patterns
    COMMON_SELECTORS = {
        'name_fields': [
            'input[name*="name"]',
            'input[placeholder*="name"]',
            'input[id*="name"]',
            'input[name*="first"]',
            'input[name*="last"]'
        ],
        'email_fields': [
            'input[type="email"]',
            'input[name*="email"]',
            'input[placeholder*="email"]',
            'input[id*="email"]'
        ],
        'phone_fields': [
            'input[type="tel"]',
            'input[name*="phone"]',
            'input[placeholder*="phone"]',
            'input[id*="phone"]'
        ],
        'resume_fields': [
            'input[type="file"]',
            'input[accept*="pdf"]',
            'input[accept*="doc"]'
        ],
        'submit_buttons': [
            'button[type="submit"]',
            'input[type="submit"]',
            'button:has-text("Submit")',
            'button:has-text("Apply")'
        ]
    }

    # User profile template (to be filled from actual data)
    USER_PROFILE = {
        'first_name': os.getenv('USER_FIRST_NAME', 'John'),
        'last_name': os.getenv('USER_LAST_NAME', 'Doe'),
        'email': os.getenv('USER_EMAIL', 'john.doe@example.com'),
        'phone': os.getenv('USER_PHONE', '+1-555-123-4567'),
        'linkedin_url': os.getenv('USER_LINKEDIN', 'https://linkedin.com/in/johndoe'),
        'portfolio_url': os.getenv('USER_PORTFOLIO', 'https://johndoe.dev'),
        'resume_path': os.getenv('RESUME_PATH', 'resume.pdf')
    }
