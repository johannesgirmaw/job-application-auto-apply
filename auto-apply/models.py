"""
Data models for job application automation
"""
from dataclasses import dataclass, asdict
from typing import Optional, Dict, List, Any
from datetime import datetime
from enum import Enum
import json


class ApplicationStatus(Enum):
    """Application status enumeration"""
    PENDING = "pending"
    ANALYZING = "analyzing"
    APPLYING = "applying"
    APPLIED = "applied"
    FAILED = "failed"
    MANUAL_REQUIRED = "manual_required"
    REJECTED = "rejected"


class ComplexityLevel(Enum):
    """Form complexity levels"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    MANUAL = "manual"


@dataclass
class JobPosting:
    """Job posting data model"""
    id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    salary: Optional[str] = None
    job_type: Optional[str] = None
    posted_date: Optional[str] = None
    source: Optional[str] = None
    startup_stage: Optional[str] = None
    funding_amount: Optional[str] = None
    is_remote: bool = False
    experience_level: Optional[str] = None
    department: Optional[str] = None
    requirements: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'JobPosting':
        """Create from dictionary"""
        return cls(**data)


@dataclass
class UserProfile:
    """User profile data model"""
    first_name: str
    last_name: str
    email: str
    phone: str
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    github_url: Optional[str] = None
    resume_path: Optional[str] = None
    cover_letter_template: Optional[str] = None

    def get_full_name(self) -> str:
        """Get full name"""
        return f"{self.first_name} {self.last_name}"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)


@dataclass
class ApplicationResult:
    """Application result data model"""
    job_id: str
    status: ApplicationStatus
    ats_platform: Optional[str] = None
    complexity_level: Optional[ComplexityLevel] = None
    applied_at: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    form_fields_detected: List[str] = None
    form_fields_filled: List[str] = None
    screenshots: List[str] = None
    processing_time: Optional[float] = None

    def __post_init__(self):
        """Initialize default values"""
        if self.form_fields_detected is None:
            self.form_fields_detected = []
        if self.form_fields_filled is None:
            self.form_fields_filled = []
        if self.screenshots is None:
            self.screenshots = []

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['status'] = self.status.value
        if self.complexity_level:
            data['complexity_level'] = self.complexity_level.value
        if self.applied_at:
            data['applied_at'] = self.applied_at.isoformat()
        return data

    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class AutomationStats:
    """Automation statistics"""
    total_applications: int = 0
    successful_applications: int = 0
    failed_applications: int = 0
    manual_required: int = 0
    total_processing_time: float = 0.0
    average_processing_time: float = 0.0
    ats_breakdown: Dict[str, int] = None
    complexity_breakdown: Dict[str, int] = None

    def __post_init__(self):
        """Initialize default values"""
        if self.ats_breakdown is None:
            self.ats_breakdown = {}
        if self.complexity_breakdown is None:
            self.complexity_breakdown = {}

    def update_stats(self, result: ApplicationResult):
        """Update statistics with new result"""
        self.total_applications += 1

        if result.status == ApplicationStatus.APPLIED:
            self.successful_applications += 1
        elif result.status == ApplicationStatus.FAILED:
            self.failed_applications += 1
        elif result.status == ApplicationStatus.MANUAL_REQUIRED:
            self.manual_required += 1

        if result.processing_time:
            self.total_processing_time += result.processing_time
            self.average_processing_time = self.total_processing_time / self.total_applications

        if result.ats_platform:
            self.ats_breakdown[result.ats_platform] = self.ats_breakdown.get(
                result.ats_platform, 0) + 1

        if result.complexity_level:
            complexity = result.complexity_level.value
            self.complexity_breakdown[complexity] = self.complexity_breakdown.get(
                complexity, 0) + 1

    def get_success_rate(self) -> float:
        """Get success rate percentage"""
        if self.total_applications == 0:
            return 0.0
        return (self.successful_applications / self.total_applications) * 100

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)

