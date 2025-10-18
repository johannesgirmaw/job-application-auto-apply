"""
Job processing and batch application management
"""
import asyncio
import json
import time
import random
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from loguru import logger

from config import Config
from models import JobPosting, UserProfile, ApplicationResult, ApplicationStatus, AutomationStats
from automation_engine import AutomationEngine
from ats_detector import ATSDetector


class JobProcessor:
    """Process and manage job applications"""

    def __init__(self, user_profile: UserProfile):
        self.config = Config()
        self.user_profile = user_profile
        self.ats_detector = ATSDetector()
        self.stats = AutomationStats()
        self.application_history: List[ApplicationResult] = []

        # Load application history if exists
        self._load_application_history()

    def _load_application_history(self) -> None:
        """Load application history from file"""
        try:
            with open('application_history.json', 'r') as f:
                data = json.load(f)
                for item in data:
                    # Convert string enum values back to enum objects
                    if 'status' in item and isinstance(item['status'], str):
                        from models import ApplicationStatus
                        item['status'] = ApplicationStatus(item['status'])
                    if 'complexity_level' in item and isinstance(item['complexity_level'], str):
                        from models import ComplexityLevel
                        item['complexity_level'] = ComplexityLevel(
                            item['complexity_level'])
                    if 'applied_at' in item and isinstance(item['applied_at'], str):
                        from datetime import datetime
                        item['applied_at'] = datetime.fromisoformat(
                            item['applied_at'])

                    result = ApplicationResult(**item)
                    self.application_history.append(result)
                    self.stats.update_stats(result)
        except FileNotFoundError:
            logger.info("No existing application history found")
        except Exception as e:
            logger.error(f"Error loading application history: {e}")

    def _save_application_history(self) -> None:
        """Save application history to file"""
        try:
            data = [result.to_dict() for result in self.application_history]
            with open('application_history.json', 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving application history: {e}")

    def load_jobs_from_json(self, json_file: str) -> List[JobPosting]:
        """
        Load jobs from JSON file

        Args:
            json_file: Path to JSON file containing job data

        Returns:
            List of JobPosting objects
        """
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            jobs = []
            for item in data:
                # Add unique ID if not present
                if 'id' not in item:
                    item['id'] = f"{item.get('company', 'unknown')}_{item.get('title', 'unknown')}_{hash(item.get('url', ''))}"

                job = JobPosting.from_dict(item)
                jobs.append(job)

            logger.info(f"Loaded {len(jobs)} jobs from {json_file}")
            return jobs

        except Exception as e:
            logger.error(f"Error loading jobs from {json_file}: {e}")
            return []

    def filter_jobs(self, jobs: List[JobPosting], filters: Dict[str, Any] = None) -> List[JobPosting]:
        """
        Filter jobs based on criteria

        Args:
            jobs: List of jobs to filter
            filters: Filter criteria

        Returns:
            Filtered list of jobs
        """
        if not filters:
            filters = {}

        filtered_jobs = jobs.copy()

        # Filter by company
        if 'companies' in filters:
            companies = [c.lower() for c in filters['companies']]
            filtered_jobs = [
                j for j in filtered_jobs if j.company.lower() in companies]

        # Filter by location
        if 'locations' in filters:
            locations = [l.lower() for l in filters['locations']]
            filtered_jobs = [j for j in filtered_jobs if any(
                loc in j.location.lower() for loc in locations)]

        # Filter by remote only
        if filters.get('remote_only', False):
            filtered_jobs = [j for j in filtered_jobs if j.is_remote]

        # Filter by job title keywords
        if 'title_keywords' in filters:
            keywords = [k.lower() for k in filters['title_keywords']]
            filtered_jobs = [j for j in filtered_jobs if any(
                kw in j.title.lower() for kw in keywords)]

        # Filter by experience level
        if 'experience_levels' in filters:
            levels = [l.lower() for l in filters['experience_levels']]
            filtered_jobs = [
                j for j in filtered_jobs if j.experience_level and j.experience_level.lower() in levels]

        # Filter by department
        if 'departments' in filters:
            depts = [d.lower() for d in filters['departments']]
            filtered_jobs = [
                j for j in filtered_jobs if j.department and j.department.lower() in depts]

        # Filter out already applied jobs
        applied_job_ids = {
            result.job_id for result in self.application_history if result.status == ApplicationStatus.APPLIED}
        filtered_jobs = [
            j for j in filtered_jobs if j.id not in applied_job_ids]

        # Filter by ATS platform
        if 'ats_platforms' in filters:
            platforms = filters['ats_platforms']
            filtered_jobs = [j for j in filtered_jobs if self.ats_detector.detect_ats_platform(
                j.url) in platforms]

        # Filter by complexity
        if 'max_complexity' in filters:
            max_complexity = filters['max_complexity']
            complexity_order = {'easy': 1, 'medium': 2, 'hard': 3, 'manual': 4}
            max_level = complexity_order.get(max_complexity, 4)

            filtered_jobs = [j for j in filtered_jobs if
                             complexity_order.get(self.ats_detector.get_complexity_level(
                                 self.ats_detector.detect_ats_platform(j.url)), 4) <= max_level]

        logger.info(
            f"Filtered {len(jobs)} jobs down to {len(filtered_jobs)} jobs")
        return filtered_jobs

    def prioritize_jobs(self, jobs: List[JobPosting]) -> List[JobPosting]:
        """
        Prioritize jobs based on various factors

        Args:
            jobs: List of jobs to prioritize

        Returns:
            Prioritized list of jobs
        """
        def calculate_priority(job: JobPosting) -> float:
            priority = 0.0

            # ATS platform priority (easier platforms first)
            ats_platform = self.ats_detector.detect_ats_platform(job.url)
            ats_priority = {
                'ashbyhq': 10,
                'lever': 9,
                'greenhouse': 8,
                'workday': 5,
                'custom': 3
            }
            priority += ats_priority.get(ats_platform, 1)

            # Remote jobs get higher priority
            if job.is_remote:
                priority += 5

            # Startup stage priority (earlier stages = higher priority)
            stage_priority = {
                'Series A': 8,
                'Series B': 7,
                'Series C': 6,
                'Series D': 5,
                'Public': 4,
                'Acquired': 3
            }
            if job.startup_stage:
                priority += stage_priority.get(job.startup_stage, 1)

            # Experience level priority (match user level)
            # This would need to be customized based on user profile
            if job.experience_level:
                priority += 2

            # Department priority (engineering gets higher priority)
            if job.department == 'Engineering':
                priority += 3
            elif job.department in ['Product', 'Design']:
                priority += 2

            return priority

        # Sort by priority (highest first)
        prioritized_jobs = sorted(jobs, key=calculate_priority, reverse=True)

        logger.info(f"Prioritized {len(jobs)} jobs")
        return prioritized_jobs

    async def apply_to_jobs(self, jobs: List[JobPosting], max_applications: int = None) -> List[ApplicationResult]:
        """
        Apply to a list of jobs

        Args:
            jobs: List of jobs to apply to
            max_applications: Maximum number of applications to send

        Returns:
            List of application results
        """
        if max_applications:
            jobs = jobs[:max_applications]

        results = []
        engine = AutomationEngine(self.user_profile)

        try:
            await engine.setup_browser()

            for i, job in enumerate(jobs):
                logger.info(
                    f"Processing job {i+1}/{len(jobs)}: {job.company} - {job.title}")

                # Check daily limit
                if self._check_daily_limit():
                    logger.warning("Daily application limit reached")
                    break

                # Apply to job
                result = await engine.apply_to_job(job)
                results.append(result)
                self.application_history.append(result)
                self.stats.update_stats(result)

                # Save progress
                self._save_application_history()

                # Add delay between applications (except for last one)
                if i < len(jobs) - 1:
                    delay = random.uniform(
                        self.config.MIN_DELAY_BETWEEN_APPLICATIONS,
                        self.config.MAX_DELAY_BETWEEN_APPLICATIONS
                    )
                    logger.info(
                        f"Waiting {delay:.1f} seconds before next application...")
                    await asyncio.sleep(delay)

        finally:
            await engine.close_browser()

        return results

    def _check_daily_limit(self) -> bool:
        """Check if daily application limit has been reached"""
        today = datetime.now().date()
        today_applications = [
            result for result in self.application_history
            if result.applied_at and result.applied_at.date() == today
        ]

        return len(today_applications) >= self.config.MAX_APPLICATIONS_PER_DAY

    def get_application_stats(self) -> Dict[str, Any]:
        """Get application statistics"""
        return {
            'stats': self.stats.to_dict(),
            'recent_applications': [
                result.to_dict() for result in self.application_history[-10:]
            ],
            'daily_applications': self._get_daily_applications(),
            'ats_breakdown': self._get_ats_breakdown(),
            'success_rate': self.stats.get_success_rate()
        }

    def _get_daily_applications(self) -> Dict[str, int]:
        """Get applications by day for the last 7 days"""
        daily_apps = {}
        today = datetime.now().date()

        for i in range(7):
            date = today - timedelta(days=i)
            count = len([
                result for result in self.application_history
                if result.applied_at and result.applied_at.date() == date
            ])
            daily_apps[date.strftime('%Y-%m-%d')] = count

        return daily_apps

    def _get_ats_breakdown(self) -> Dict[str, Dict[str, int]]:
        """Get ATS platform breakdown"""
        ats_breakdown = {}

        for result in self.application_history:
            if result.ats_platform:
                if result.ats_platform not in ats_breakdown:
                    ats_breakdown[result.ats_platform] = {
                        'total': 0, 'success': 0, 'failed': 0}

                ats_breakdown[result.ats_platform]['total'] += 1

                if result.status == ApplicationStatus.APPLIED:
                    ats_breakdown[result.ats_platform]['success'] += 1
                else:
                    ats_breakdown[result.ats_platform]['failed'] += 1

        return ats_breakdown

    def retry_failed_applications(self, max_retries: int = 3) -> List[ApplicationResult]:
        """
        Retry failed applications

        Args:
            max_retries: Maximum number of retries per job

        Returns:
            List of retry results
        """
        failed_jobs = [
            result for result in self.application_history
            if result.status == ApplicationStatus.FAILED and result.retry_count < max_retries
        ]

        if not failed_jobs:
            logger.info("No failed applications to retry")
            return []

        logger.info(f"Retrying {len(failed_jobs)} failed applications")

        # Convert results back to jobs (this is a simplified approach)
        # In a real implementation, you'd want to store the original job data
        jobs_to_retry = []
        for result in failed_jobs:
            # This is a placeholder - you'd need to reconstruct the job from stored data
            job = JobPosting(
                id=result.job_id,
                title="Unknown",
                company="Unknown",
                location="Unknown",
                description="Unknown",
                url="Unknown"
            )
            jobs_to_retry.append(job)

        # Retry applications
        return asyncio.run(self.apply_to_jobs(jobs_to_retry))

    def export_results(self, filename: str = None) -> str:
        """
        Export application results to JSON file

        Args:
            filename: Output filename

        Returns:
            Path to exported file
        """
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"application_results_{timestamp}.json"

        data = {
            'export_date': datetime.now().isoformat(),
            'user_profile': self.user_profile.to_dict(),
            'stats': self.stats.to_dict(),
            'applications': [result.to_dict() for result in self.application_history]
        }

        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

        logger.info(f"Results exported to {filename}")
        return filename
