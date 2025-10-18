# AI Job Application Agent - Technical Implementation Guide

## Quick Start Commands

### Backend Setup

```bash
cd landian-remake-backend

# Activate virtual environment
source .venv/bin/activate

# Install new dependencies
uv pip install playwright beautifulsoup4 google-search-results python-docx PyPDF2 cryptography fake-useragent

# Install Playwright browsers
playwright install chromium

# Create new Django app
python manage.py startapp job_application apps/job_application

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Run tests
pytest apps/job_application/tests/ -v

# Start development server
python manage.py runserver

# Start Celery worker
celery -A config worker -l info

# Start Celery beat (for scheduled tasks)
celery -A config beat -l info
```

### Frontend Setup

```bash
cd landian-remake-frontend

# Install new dependencies
pnpm add react-dropzone react-pdf @tanstack/react-table recharts date-fns

# Generate API types after backend changes
pnpm run types:api

# Run development server
pnpm run dev

# Run tests
pnpm test

# Build for production
pnpm run build
```

---

## Week 1 Implementation Details

### 1. Django App Structure

```bash
apps/job_application/
├── __init__.py
├── apps.py
├── admin.py
├── models/
│   ├── __init__.py
│   ├── job_seeker_profile.py
│   ├── resume.py
│   ├── education.py
│   ├── work_experience.py
│   ├── skill.py
│   ├── job_preferences.py
│   ├── eeo_data.py
│   └── enums.py
├── serializers/
│   ├── __init__.py
│   ├── job_seeker_profile.py
│   ├── resume.py
│   ├── education.py
│   ├── work_experience.py
│   └── job_preferences.py
├── services/
│   ├── __init__.py
│   ├── job_seeker_profile.py
│   ├── resume.py
│   └── resume_parser.py
├── views/
│   ├── __init__.py
│   ├── job_seeker_profile.py
│   ├── resume.py
│   └── onboarding.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_models_job_seeker_profile.py
│   ├── test_models_resume.py
│   ├── test_serializers_job_seeker_profile.py
│   ├── test_services_resume_parser.py
│   └── test_views_*.py
├── migrations/
├── tasks.py
└── urls.py
```

### 2. Example Model: JobSeekerProfile

```python
# apps/job_application/models/job_seeker_profile.py

from django.db import models
from apps.core.utils import BaseModel
from apps.core.users.models import User
from apps.core.address.models import Address
from cryptography.fernet import Fernet
from django.conf import settings


class JobSeekerProfile(BaseModel):
    """Extended profile for job seekers"""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='job_seeker_profile'
    )

    phone = models.CharField(max_length=20)
    address = models.ForeignKey(
        Address,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='job_seeker_profiles'
    )

    # Work Authorization
    WORK_AUTH_CHOICES = [
        ('citizen', 'U.S. Citizen'),
        ('green_card', 'Green Card Holder'),
        ('h1b', 'H1B Visa'),
        ('opt', 'OPT/CPT'),
        ('requires_sponsorship', 'Requires Sponsorship'),
        ('other', 'Other'),
    ]
    work_authorization = models.CharField(
        max_length=50,
        choices=WORK_AUTH_CHOICES
    )

    # Sensitive data (encrypted)
    ssn_encrypted = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Encrypted SSN"
    )
    dob = models.DateField(
        blank=True,
        null=True,
        help_text="Date of Birth"
    )

    # Professional links
    linkedin_url = models.URLField(blank=True, null=True)
    github_url = models.URLField(blank=True, null=True)
    portfolio_url = models.URLField(blank=True, null=True)

    # Profile completeness
    profile_completed = models.BooleanField(default=False)
    profile_completion_percentage = models.IntegerField(default=0)

    class Meta:
        db_table = 'job_seeker_profiles'
        verbose_name = 'Job Seeker Profile'
        verbose_name_plural = 'Job Seeker Profiles'

    def __str__(self):
        return f"JobSeeker: {self.user.email}"

    @property
    def ssn(self):
        """Decrypt SSN when accessed"""
        if not self.ssn_encrypted:
            return None
        cipher = Fernet(settings.ENCRYPTION_KEY.encode())
        return cipher.decrypt(self.ssn_encrypted.encode()).decode()

    def set_ssn(self, ssn: str):
        """Encrypt SSN before storing"""
        if not ssn:
            self.ssn_encrypted = None
            return
        cipher = Fernet(settings.ENCRYPTION_KEY.encode())
        self.ssn_encrypted = cipher.encrypt(ssn.encode()).decode()

    def calculate_profile_completion(self) -> int:
        """Calculate profile completion percentage"""
        total_fields = 10
        completed_fields = 0

        if self.phone:
            completed_fields += 1
        if self.address:
            completed_fields += 1
        if self.work_authorization:
            completed_fields += 1
        if self.linkedin_url:
            completed_fields += 1
        if self.resumes.filter(is_primary=True).exists():
            completed_fields += 1
        if self.work_experiences.exists():
            completed_fields += 1
        if self.educations.exists():
            completed_fields += 1
        if self.skills.exists():
            completed_fields += 1
        if hasattr(self, 'job_preferences'):
            completed_fields += 1
        if self.user.first_name and self.user.last_name:
            completed_fields += 1

        percentage = int((completed_fields / total_fields) * 100)
        self.profile_completion_percentage = percentage
        self.profile_completed = percentage >= 80
        self.save(update_fields=['profile_completion_percentage', 'profile_completed'])

        return percentage
```

### 3. Example Model: Resume

```python
# apps/job_application/models/resume.py

from django.db import models
from django_fsm import FSMField, transition
from apps.core.utils import BaseModel
from .job_seeker_profile import JobSeekerProfile
import os


class Resume(BaseModel):
    """Resume/CV uploaded by job seeker"""

    class StatusEnum(models.TextChoices):
        UPLOADED = 'uploaded', 'Uploaded'
        PROCESSING = 'processing', 'Processing'
        READY = 'ready', 'Ready'
        FAILED = 'failed', 'Failed'

    job_seeker = models.ForeignKey(
        JobSeekerProfile,
        on_delete=models.CASCADE,
        related_name='resumes'
    )

    file = models.FileField(
        upload_to='resumes/%Y/%m/',
        help_text="Resume file (PDF or DOCX)"
    )
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=10)  # pdf, docx
    file_size = models.IntegerField(help_text="File size in bytes")

    is_primary = models.BooleanField(
        default=False,
        help_text="Primary resume used for applications"
    )

    # Parsed content
    parsed_text = models.TextField(
        blank=True,
        help_text="Extracted text from resume"
    )
    parsed_data = models.JSONField(
        default=dict,
        help_text="Structured data extracted by AI"
    )

    status = FSMField(
        default=StatusEnum.UPLOADED,
        choices=StatusEnum.choices,
        protected=True
    )

    error_message = models.TextField(blank=True)

    class Meta:
        db_table = 'resumes'
        ordering = ['-created_at']
        verbose_name = 'Resume'
        verbose_name_plural = 'Resumes'

    def __str__(self):
        return f"{self.file_name} - {self.job_seeker.user.email}"

    def save(self, *args, **kwargs):
        # If this is set as primary, unset others
        if self.is_primary:
            Resume.objects.filter(
                job_seeker=self.job_seeker,
                is_primary=True
            ).exclude(id=self.id).update(is_primary=False)

        # Extract file info
        if self.file:
            self.file_name = os.path.basename(self.file.name)
            self.file_type = self.file_name.split('.')[-1].lower()
            self.file_size = self.file.size

        super().save(*args, **kwargs)

    @transition(field=status, source=StatusEnum.UPLOADED, target=StatusEnum.PROCESSING)
    def start_processing(self):
        """Start processing the resume"""
        pass

    @transition(field=status, source=StatusEnum.PROCESSING, target=StatusEnum.READY)
    def mark_ready(self):
        """Mark resume as ready after successful processing"""
        pass

    @transition(field=status, source=StatusEnum.PROCESSING, target=StatusEnum.FAILED)
    def mark_failed(self, error: str):
        """Mark resume processing as failed"""
        self.error_message = error
```

### 4. Example Service: ResumeService

```python
# apps/job_application/services/resume.py

from typing import Optional
from django.db import transaction
from apps.job_application.models import Resume, JobSeekerProfile
from clients.llm import LLMClient
import PyPDF2
from docx import Document
import logging

logger = logging.getLogger(__name__)


class ResumeService:
    """Service for resume operations"""

    @classmethod
    @transaction.atomic
    def create_resume(
        cls,
        job_seeker: JobSeekerProfile,
        file,
        is_primary: bool = False
    ) -> Resume:
        """Create a new resume and trigger processing"""

        resume = Resume.objects.create(
            job_seeker=job_seeker,
            file=file,
            is_primary=is_primary
        )

        # Trigger async processing
        from apps.job_application.tasks import process_resume_task
        transaction.on_commit(
            lambda: process_resume_task.delay(str(resume.id))
        )

        return resume

    @classmethod
    def extract_text_from_resume(cls, resume: Resume) -> str:
        """Extract text from PDF or DOCX"""

        file_path = resume.file.path

        try:
            if resume.file_type == 'pdf':
                return cls._extract_from_pdf(file_path)
            elif resume.file_type in ['docx', 'doc']:
                return cls._extract_from_docx(file_path)
            else:
                raise ValueError(f"Unsupported file type: {resume.file_type}")
        except Exception as e:
            logger.error(f"Failed to extract text from resume {resume.id}: {e}")
            raise

    @classmethod
    def _extract_from_pdf(cls, file_path: str) -> str:
        """Extract text from PDF"""
        text = ""
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text()
        return text

    @classmethod
    def _extract_from_docx(cls, file_path: str) -> str:
        """Extract text from DOCX"""
        doc = Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text

    @classmethod
    @transaction.atomic
    def parse_resume_with_ai(cls, resume: Resume) -> dict:
        """Parse resume content using LLM"""

        resume.start_processing()
        resume.save()

        try:
            # Extract text
            text = cls.extract_text_from_resume(resume)
            resume.parsed_text = text
            resume.save()

            # Use LLM to parse structure
            prompt = cls._build_parsing_prompt(text)
            response = LLMClient.get_completion(
                messages=[{"role": "user", "content": prompt}],
                model="gpt-4",
                response_format={"type": "json_object"}
            )

            parsed_data = response.get('parsed_data', {})
            resume.parsed_data = parsed_data
            resume.mark_ready()
            resume.save()

            logger.info(f"Successfully parsed resume {resume.id}")
            return parsed_data

        except Exception as e:
            logger.error(f"Failed to parse resume {resume.id}: {e}")
            resume.mark_failed(str(e))
            resume.save()
            raise

    @classmethod
    def _build_parsing_prompt(cls, resume_text: str) -> str:
        """Build prompt for LLM to parse resume"""
        return f"""
Parse the following resume and extract structured information.
Return a JSON object with the following structure:

{{
    "personal_info": {{
        "name": "Full Name",
        "email": "email@example.com",
        "phone": "123-456-7890",
        "location": "City, State",
        "linkedin": "LinkedIn URL",
        "github": "GitHub URL",
        "portfolio": "Portfolio URL"
    }},
    "summary": "Professional summary or objective",
    "work_experience": [
        {{
            "company": "Company Name",
            "title": "Job Title",
            "location": "City, State",
            "start_date": "YYYY-MM",
            "end_date": "YYYY-MM or Present",
            "description": "Job description and achievements"
        }}
    ],
    "education": [
        {{
            "institution": "University Name",
            "degree": "Degree Type",
            "field_of_study": "Major",
            "start_date": "YYYY",
            "end_date": "YYYY",
            "gpa": "3.5"
        }}
    ],
    "skills": ["Skill 1", "Skill 2", "Skill 3"],
    "certifications": [
        {{
            "name": "Certification Name",
            "issuer": "Issuing Organization",
            "date": "YYYY-MM"
        }}
    ]
}}

Resume Text:
{resume_text}
"""

    @classmethod
    @transaction.atomic
    def tailor_resume_for_job(
        cls,
        resume: Resume,
        job_description: str,
        job_title: str
    ) -> str:
        """Tailor resume content for specific job using LLM"""

        prompt = f"""
You are an expert resume writer. Tailor the following resume for the job described below.

Job Title: {job_title}

Job Description:
{job_description}

Original Resume:
{resume.parsed_text}

Instructions:
1. Keep all factual information accurate (no fabrication)
2. Reorder and emphasize relevant experience
3. Adjust language to match job description keywords
4. Keep formatting professional
5. Maintain original resume length (+/- 20%)

Return the tailored resume in plain text format.
"""

        response = LLMClient.get_completion(
            messages=[{"role": "user", "content": prompt}],
            model="gpt-4"
        )

        return response.get('content', '')
```

### 5. Example Celery Task

```python
# apps/job_application/tasks.py

from celery import shared_task
from apps.job_application.models import Resume
from apps.job_application.services.resume import ResumeService
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_resume_task(self, resume_id: str):
    """Process uploaded resume (extract text, parse with AI)"""

    try:
        resume = Resume.objects.get(id=resume_id)
        ResumeService.parse_resume_with_ai(resume)

        # Update profile completion after processing
        resume.job_seeker.calculate_profile_completion()

        logger.info(f"Successfully processed resume {resume_id}")

    except Resume.DoesNotExist:
        logger.error(f"Resume {resume_id} not found")
        raise

    except Exception as e:
        logger.error(f"Error processing resume {resume_id}: {e}")

        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
```

### 6. Example Serializers

```python
# apps/job_application/serializers/resume.py

from rest_framework import serializers
from apps.core.utils.serializers import BaseModelReadSerializer
from apps.job_application.models import Resume


class ResumeReadSerializer(BaseModelReadSerializer):
    """Read serializer for Resume"""

    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Resume
        fields = [
            'id',
            'file',
            'file_name',
            'file_type',
            'file_size',
            'is_primary',
            'status',
            'status_display',
            'parsed_text',
            'parsed_data',
            'error_message',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields
        ref_name = 'JobApplicationResumeRead'


class ResumeWriteSerializer(serializers.ModelSerializer):
    """Write serializer for Resume"""

    file = serializers.FileField(required=True)
    is_primary = serializers.BooleanField(default=False)

    class Meta:
        model = Resume
        fields = ['file', 'is_primary']

    def validate_file(self, value):
        """Validate file type and size"""

        # Check file type
        allowed_types = ['pdf', 'docx', 'doc']
        file_extension = value.name.split('.')[-1].lower()

        if file_extension not in allowed_types:
            raise serializers.ValidationError(
                f"Unsupported file type. Allowed: {', '.join(allowed_types)}"
            )

        # Check file size (max 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File size must be less than 10MB. Current size: {value.size / 1024 / 1024:.2f}MB"
            )

        return value

    def create(self, validated_data):
        """Create resume using service"""
        from apps.job_application.services.resume import ResumeService

        # Get job_seeker from context (set in view)
        job_seeker = self.context['job_seeker']

        resume = ResumeService.create_resume(
            job_seeker=job_seeker,
            file=validated_data['file'],
            is_primary=validated_data.get('is_primary', False)
        )

        return resume
```

### 7. Example View

```python
# apps/job_application/views/resume.py

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.job_application.models import Resume
from apps.job_application.serializers.resume import (
    ResumeReadSerializer,
    ResumeWriteSerializer
)


class ResumeViewSet(viewsets.ModelViewSet):
    """ViewSet for Resume CRUD operations"""

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter resumes by current user's job seeker profile"""
        return Resume.objects.filter(
            job_seeker__user=self.request.user
        ).select_related('job_seeker', 'job_seeker__user')

    def get_serializer_class(self):
        if self.action in ['list', 'retrieve']:
            return ResumeReadSerializer
        return ResumeWriteSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()

        # Add job_seeker to context for create
        if hasattr(self.request.user, 'job_seeker_profile'):
            context['job_seeker'] = self.request.user.job_seeker_profile

        return context

    @action(detail=True, methods=['post'])
    def set_primary(self, request, pk=None):
        """Set this resume as primary"""
        resume = self.get_object()
        resume.is_primary = True
        resume.save()

        serializer = self.get_serializer(resume)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def parsed_data(self, request, pk=None):
        """Get parsed data from resume"""
        resume = self.get_object()

        if resume.status != Resume.StatusEnum.READY:
            return Response(
                {'detail': 'Resume is not ready yet'},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(resume.parsed_data)
```

### 8. URL Configuration

```python
# apps/job_application/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.job_application.views.resume import ResumeViewSet

app_name = 'job_application'

router = DefaultRouter()
router.register(r'resumes', ResumeViewSet, basename='resume')

urlpatterns = [
    path('', include(router.urls)),
]
```

```python
# config/api_urls.py (add to existing)

urlpatterns = [
    # ... existing patterns
    path('job-application/', include('apps.job_application.urls')),
]
```

### 9. Frontend: Resume Upload Component

```typescript
// landian-remake-frontend/components/features/job-application/ResumeUploadZone.tsx

"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileText, AlertCircle, CheckCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Progress } from "@/components/ui/progress";

interface ResumeUploadZoneProps {
  onUploadSuccess: (resume: any) => void;
  maxSize?: number; // in MB
}

export function ResumeUploadZone({
  onUploadSuccess,
  maxSize = 10,
}: ResumeUploadZoneProps) {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      if (acceptedFiles.length === 0) return;

      const file = acceptedFiles[0];
      setError(null);
      setUploading(true);
      setUploadProgress(0);

      try {
        const formData = new FormData();
        formData.append("file", file);
        formData.append("is_primary", "true");

        // Use your API client
        const response = await fetch("/api/job-application/resumes/", {
          method: "POST",
          body: formData,
          headers: {
            Authorization: `Bearer ${localStorage.getItem("access_token")}`,
          },
          // Track upload progress
          onUploadProgress: (progressEvent) => {
            const percentCompleted = Math.round(
              (progressEvent.loaded * 100) / (progressEvent.total || 1)
            );
            setUploadProgress(percentCompleted);
          },
        });

        if (!response.ok) {
          throw new Error("Upload failed");
        }

        const data = await response.json();
        onUploadSuccess(data);
        setUploadProgress(100);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Upload failed");
      } finally {
        setUploading(false);
      }
    },
    [onUploadSuccess]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/msword": [".doc"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        [".docx"],
    },
    maxFiles: 1,
    maxSize: maxSize * 1024 * 1024, // Convert MB to bytes
    disabled: uploading,
  });

  return (
    <div className="space-y-4">
      <div
        {...getRootProps()}
        className={`
          border-2 border-dashed rounded-lg p-8 text-center cursor-pointer
          transition-colors duration-200
          ${isDragActive ? "border-primary bg-primary/5" : "border-gray-300"}
          ${
            uploading ? "opacity-50 cursor-not-allowed" : "hover:border-primary"
          }
        `}
      >
        <input {...getInputProps()} />

        <div className="flex flex-col items-center gap-4">
          {uploading ? (
            <>
              <Upload className="h-12 w-12 text-primary animate-pulse" />
              <div className="w-full max-w-xs">
                <Progress value={uploadProgress} />
                <p className="text-sm text-muted-foreground mt-2">
                  Uploading... {uploadProgress}%
                </p>
              </div>
            </>
          ) : (
            <>
              <FileText className="h-12 w-12 text-muted-foreground" />
              <div>
                <p className="text-lg font-medium">
                  {isDragActive
                    ? "Drop your resume here"
                    : "Drag & drop your resume here"}
                </p>
                <p className="text-sm text-muted-foreground mt-1">
                  or click to browse
                </p>
                <p className="text-xs text-muted-foreground mt-2">
                  PDF, DOC, or DOCX • Max {maxSize}MB
                </p>
              </div>
            </>
          )}
        </div>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
    </div>
  );
}
```

### 10. Frontend: Custom Hook for Resumes

```typescript
// landian-remake-frontend/lib/hooks/useResumes.ts

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { resumeClient } from "@/lib/api/clients/resumeClient";
import type { Resume } from "@/lib/api/generated/schema";

export function useResumes() {
  const queryClient = useQueryClient();

  const {
    data: resumes,
    isLoading,
    error,
  } = useQuery({
    queryKey: ["resumes"],
    queryFn: resumeClient.list,
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => resumeClient.create({ file, is_primary: true }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
    },
  });

  const setPrimaryMutation = useMutation({
    mutationFn: (resumeId: string) => resumeClient.setPrimary(resumeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (resumeId: string) => resumeClient.delete(resumeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
    },
  });

  return {
    resumes: resumes || [],
    isLoading,
    error,
    uploadResume: uploadMutation.mutate,
    setPrimary: setPrimaryMutation.mutate,
    deleteResume: deleteMutation.mutate,
    isUploading: uploadMutation.isPending,
  };
}
```

---

## Environment Variables Setup

### Backend (.env)

```bash
# Encryption key for sensitive data (generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
ENCRYPTION_KEY=your-encryption-key-here

# Job Scraping APIs
SERPAPI_KEY=your-serpapi-key  # For Google Jobs
INDEED_API_KEY=your-indeed-api-key
LINKEDIN_CLIENT_ID=your-linkedin-client-id
LINKEDIN_CLIENT_SECRET=your-linkedin-client-secret

# LLM (already configured)
OPENAI_API_KEY=your-openai-key

# Playwright
PLAYWRIGHT_HEADLESS=true
PLAYWRIGHT_SLOW_MO=100  # ms delay for debugging
```

### Frontend (.env.local)

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000/api
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws
```

---

## Database Migrations Checklist

```bash
# After creating models
python manage.py makemigrations job_application

# Review migration file
cat apps/job_application/migrations/0001_initial.py

# Apply migrations
python manage.py migrate

# If issues, rollback
python manage.py migrate job_application zero

# Create test data
python manage.py shell
>>> from apps.core.users.models import User
>>> from apps.job_application.models import JobSeekerProfile
>>> user = User.objects.create_user(email='test@example.com', password='test123')
>>> profile = JobSeekerProfile.objects.create(user=user, phone='555-1234', work_authorization='citizen')
```

---

## Testing Strategy

### Backend Tests Example

```python
# apps/job_application/tests/test_services_resume.py

import pytest
from unittest.mock import patch, MagicMock
from apps.job_application.models import Resume
from apps.job_application.services.resume import ResumeService
from django.core.files.uploadedfile import SimpleUploadedFile


@pytest.mark.django_db
class TestResumeService:

    def test_create_resume(self, job_seeker_profile):
        """Test resume creation"""
        file = SimpleUploadedFile(
            "test_resume.pdf",
            b"PDF content here",
            content_type="application/pdf"
        )

        resume = ResumeService.create_resume(
            job_seeker=job_seeker_profile,
            file=file,
            is_primary=True
        )

        assert resume.id is not None
        assert resume.is_primary is True
        assert resume.status == Resume.StatusEnum.UPLOADED
        assert resume.file_name == "test_resume.pdf"

    @patch('apps.job_application.services.resume.LLMClient.get_completion')
    @patch('apps.job_application.services.resume.ResumeService._extract_from_pdf')
    def test_parse_resume_with_ai(self, mock_extract, mock_llm, resume):
        """Test AI parsing of resume"""

        mock_extract.return_value = "Sample resume text content"
        mock_llm.return_value = {
            'parsed_data': {
                'personal_info': {
                    'name': 'John Doe',
                    'email': 'john@example.com'
                },
                'skills': ['Python', 'Django', 'React']
            }
        }

        result = ResumeService.parse_resume_with_ai(resume)

        resume.refresh_from_db()

        assert resume.status == Resume.StatusEnum.READY
        assert resume.parsed_text == "Sample resume text content"
        assert result['personal_info']['name'] == 'John Doe'
        assert len(result['skills']) == 3

        mock_extract.assert_called_once()
        mock_llm.assert_called_once()

    def test_parse_resume_handles_failure(self, resume):
        """Test resume parsing failure handling"""

        with patch('apps.job_application.services.resume.ResumeService._extract_from_pdf') as mock:
            mock.side_effect = Exception("PDF parsing error")

            with pytest.raises(Exception):
                ResumeService.parse_resume_with_ai(resume)

            resume.refresh_from_db()
            assert resume.status == Resume.StatusEnum.FAILED
            assert "PDF parsing error" in resume.error_message


# Fixtures
@pytest.fixture
def job_seeker_profile(django_user_model):
    """Create a job seeker profile for testing"""
    from apps.job_application.models import JobSeekerProfile

    user = django_user_model.objects.create_user(
        email='testuser@example.com',
        password='testpass123'
    )

    profile = JobSeekerProfile.objects.create(
        user=user,
        phone='555-1234',
        work_authorization='citizen'
    )

    return profile


@pytest.fixture
def resume(job_seeker_profile):
    """Create a resume for testing"""
    file = SimpleUploadedFile(
        "test.pdf",
        b"PDF content",
        content_type="application/pdf"
    )

    resume = Resume.objects.create(
        job_seeker=job_seeker_profile,
        file=file
    )

    return resume
```

---

## Monitoring & Logging

### Add to settings/base.py

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': 'logs/job_application.log',
            'maxBytes': 1024 * 1024 * 10,  # 10MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'apps.job_application': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'clients.job_scrapers': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
```

---

## Performance Optimization Tips

### 1. Database Indexes

```python
# Add to models
class Meta:
    indexes = [
        models.Index(fields=['job_seeker', '-created_at']),
        models.Index(fields=['status']),
    ]
```

### 2. Select Related / Prefetch Related

```python
# In views
queryset = Resume.objects.select_related(
    'job_seeker',
    'job_seeker__user'
).prefetch_related(
    'job_seeker__work_experiences',
    'job_seeker__educations'
)
```

### 3. Caching

```python
from django.core.cache import cache

# Cache job listings
cache_key = f"job_listings_{user_id}"
jobs = cache.get(cache_key)

if not jobs:
    jobs = JobPosting.objects.filter(...)
    cache.set(cache_key, jobs, 3600)  # 1 hour
```

### 4. Celery Task Optimization

```python
# Use task prioritization
@shared_task(priority=1)  # Higher priority
def urgent_task():
    pass

@shared_task(priority=9)  # Lower priority
def batch_task():
    pass
```

---

This technical guide provides copy-paste-ready code examples following your existing codebase patterns. Adapt as needed based on your specific requirements!
