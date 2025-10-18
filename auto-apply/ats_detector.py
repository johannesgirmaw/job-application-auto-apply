from config import Config
from urllib.parse import urlparse
from typing import Optional, Dict, Any
import re

"""
ATS (Applicant Tracking System) detection and configuration
"""


class ATSDetector:
    """Detect ATS platform from job URL and provide configuration"""

    def __init__(self):
        self.config = Config()

    def detect_ats_platform(self, job_url: str) -> Optional[str]:
        """
        Detect ATS platform from job URL

        Args:
            job_url: The job application URL

        Returns:
            ATS platform name or None if not detected
        """
        if not job_url:
            return None

        # Normalize URL
        url = job_url.lower()

        # Check against known ATS patterns
        for ats_name, config in self.config.ATS_CONFIGS.items():
            for pattern in config['url_patterns']:
                if pattern in url:
                    return ats_name

        # Check for common patterns
        if 'greenhouse' in url:
            return 'greenhouse'
        elif 'ashby' in url:
            return 'ashbyhq'
        elif 'lever' in url:
            return 'lever'
        elif 'workday' in url:
            return 'workday'
        elif 'bamboohr' in url:
            return 'bamboohr'
        elif 'smartrecruiters' in url:
            return 'smartrecruiters'
        elif 'icims' in url:
            return 'icims'
        elif 'taleo' in url:
            return 'taleo'

        return 'custom'

    def get_ats_config(self, ats_platform: str) -> Dict[str, Any]:
        """
        Get configuration for specific ATS platform

        Args:
            ats_platform: ATS platform name

        Returns:
            Configuration dictionary
        """
        return self.config.ATS_CONFIGS.get(ats_platform, {})

    def get_form_selectors(self, ats_platform: str) -> Dict[str, str]:
        """
        Get form selectors for specific ATS platform

        Args:
            ats_platform: ATS platform name

        Returns:
            Dictionary of form selectors
        """
        config = self.get_ats_config(ats_platform)
        return config.get('form_selectors', {})

    def get_complexity_level(self, ats_platform: str) -> str:
        """
        Get complexity level for specific ATS platform

        Args:
            ats_platform: ATS platform name

        Returns:
            Complexity level (easy, medium, hard, manual)
        """
        config = self.get_ats_config(ats_platform)
        return config.get('complexity', 'medium')

    def get_success_indicators(self, ats_platform: str) -> list:
        """
        Get success indicators for specific ATS platform

        Args:
            ats_platform: ATS platform name

        Returns:
            List of success indicator texts
        """
        config = self.get_ats_config(ats_platform)
        return config.get('success_indicators', ['Thank you', 'Success', 'Submitted'])

    def is_supported_ats(self, ats_platform: str) -> bool:
        """
        Check if ATS platform is supported

        Args:
            ats_platform: ATS platform name

        Returns:
            True if supported, False otherwise
        """
        return ats_platform in self.config.ATS_CONFIGS

    def get_common_selectors(self) -> Dict[str, list]:
        """
        Get common form selectors for fallback

        Returns:
            Dictionary of common selectors
        """
        return self.config.COMMON_SELECTORS

    def analyze_url_complexity(self, job_url: str) -> Dict[str, Any]:
        """
        Analyze URL to determine potential complexity

        Args:
            job_url: Job application URL

        Returns:
            Analysis results
        """
        analysis = {
            'ats_platform': self.detect_ats_platform(job_url),
            'url_length': len(job_url),
            'has_query_params': '?' in job_url,
            'has_fragments': '#' in job_url,
            'domain': urlparse(job_url).netloc,
            'path_depth': len(urlparse(job_url).path.split('/')) - 1
        }

        # Determine complexity based on URL characteristics
        complexity_score = 0

        # Longer URLs might be more complex
        if analysis['url_length'] > 100:
            complexity_score += 1

        # Query parameters might indicate dynamic forms
        if analysis['has_query_params']:
            complexity_score += 1

        # Deep paths might indicate complex navigation
        if analysis['path_depth'] > 3:
            complexity_score += 1

        # Map score to complexity
        if complexity_score == 0:
            analysis['estimated_complexity'] = 'easy'
        elif complexity_score <= 2:
            analysis['estimated_complexity'] = 'medium'
        else:
            analysis['estimated_complexity'] = 'hard'

        return analysis
