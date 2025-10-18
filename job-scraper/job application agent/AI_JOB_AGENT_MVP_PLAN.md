# AI Job Application Agent - MVP Execution Plan (4 Weeks)

## Tech Stack Overview

- **Backend**: Django REST Framework (Python 3.12)
- **Frontend**: Next.js + TypeScript + Tailwind CSS
- **Database**: PostgreSQL with PostGIS
- **Task Queue**: Celery + Redis
- **Automation**: Playwright (headless browser)
- **AI**: OpenAI API (existing LLM client)
- **Authentication**: JWT (djangorestframework-simplejwt)

## Leveraging Existing Infrastructure

✅ User authentication system (`apps.core.users`)
✅ Image/file upload handling (`apps.core.images`)
✅ Background tasks (Celery)
✅ LLM integration (`clients/llm.py`)
✅ Email system (`clients/email.py`)
✅ Frontend hooks and API client structure

---

## Week 1: Foundation & Job Seeker Profile

### Backend Development (Days 1-3)

**New Django App: `apps/job_application`**

#### Models to Create:

1. **`JobSeekerProfile` (extends User)**

   ```python
   # apps/job_application/models/job_seeker_profile.py
   - user: OneToOneField(User)
   - phone: CharField
   - address: ForeignKey(Address)  # Reuse existing Address model
   - work_authorization: CharField (choices)
   - ssn_encrypted: CharField (encrypted, optional)
   - dob: DateField (optional)
   - linkedin_url: URLField
   - github_url: URLField
   - portfolio_url: URLField
   ```

2. **`Resume`**

   ```python
   # apps/job_application/models/resume.py
   - id: UUID (primary key)
   - job_seeker: ForeignKey(JobSeekerProfile)
   - file: FileField (encrypted storage)
   - file_name: CharField
   - is_primary: BooleanField
   - file_type: CharField (PDF, DOCX)
   - parsed_text: TextField (extracted content)
   - status: FSMField (uploaded, processing, ready, failed)
   ```

3. **`Education`**

   ```python
   # apps/job_application/models/education.py
   - job_seeker: ForeignKey(JobSeekerProfile)
   - degree: CharField
   - field_of_study: CharField
   - institution: CharField
   - start_date: DateField
   - end_date: DateField (null=True)
   - gpa: DecimalField (optional)
   - description: TextField
   ```

4. **`WorkExperience`**

   ```python
   # apps/job_application/models/work_experience.py
   - job_seeker: ForeignKey(JobSeekerProfile)
   - company: CharField
   - title: CharField
   - location: CharField
   - start_date: DateField
   - end_date: DateField (null=True, current job)
   - description: TextField
   - is_current: BooleanField
   ```

5. **`JobPreferences`**

   ```python
   # apps/job_application/models/job_preferences.py
   - job_seeker: OneToOneField(JobSeekerProfile)
   - desired_titles: JSONField (list of strings)
   - desired_industries: JSONField
   - min_salary: DecimalField
   - max_salary: DecimalField
   - remote_preference: CharField (remote, onsite, hybrid, any)
   - locations: ManyToManyField(Address)
   - willing_to_relocate: BooleanField
   - visa_sponsorship_required: BooleanField
   ```

6. **`EEOData` (Optional, Sensitive)**

   ```python
   # apps/job_application/models/eeo_data.py
   - job_seeker: OneToOneField(JobSeekerProfile)
   - gender: CharField (encrypted, choices)
   - ethnicity: CharField (encrypted, choices)
   - veteran_status: CharField (encrypted, choices)
   - disability_status: CharField (encrypted, choices)
   ```

#### Services to Create:

- `JobSeekerProfileService` (CRUD operations)
- `ResumeService` (upload, parse with AI, tailoring)

#### Tasks:

- ✅ Create migrations
- ✅ Write model tests (`test_models_*.py`)
- ✅ Create serializers (Read/Write pattern)
- ✅ Write serializer tests
- ✅ Implement basic CRUD views
- ✅ Add URL routing

### Frontend Development (Days 4-5)

#### Pages to Create:

1. **Profile Setup Flow**

   ```
   /job-seeker/onboarding/
     - /personal-info
     - /work-experience
     - /education
     - /preferences
     - /resume-upload
     - /review
   ```

2. **Components**:

   - `PersonalInfoForm.tsx`
   - `WorkExperienceList.tsx` (add/edit/delete)
   - `EducationList.tsx`
   - `JobPreferencesForm.tsx`
   - `ResumeUploadZone.tsx` (drag & drop)
   - `ProfileProgressBar.tsx`

#### API Integration:

- Create hooks: `useJobSeekerProfile`, `useResumes`, `useWorkExperience`, `useEducation`
- Create clients: `jobSeekerClient.ts`, `resumeClient.ts`

### Infrastructure (Day 5)

- Set up encrypted fields for sensitive data (SSN, DOB, EEO)
- Configure file storage for resumes (AWS S3 or local secure storage)
- Add Celery task for resume text extraction

### Deliverables:

✅ Complete job seeker profile backend (models, serializers, views)
✅ Multi-step onboarding flow in frontend
✅ Resume upload functionality
✅ 80%+ test coverage

---

## Week 2: Job Aggregation & Database

### Backend Development (Days 1-3)

#### Models to Create:

1. **`JobPosting`**

   ```python
   # apps/job_application/models/job_posting.py
   - id: UUID
   - external_id: CharField (unique per source)
   - source: CharField (linkedin, indeed, google_jobs, glassdoor)
   - title: CharField
   - company: CharField
   - company_logo_url: URLField
   - location: CharField
   - remote_type: CharField
   - description: TextField
   - requirements: TextField
   - salary_min: DecimalField
   - salary_max: DecimalField
   - posted_date: DateTimeField
   - application_url: URLField
   - is_active: BooleanField
   - last_scraped: DateTimeField
   - metadata: PydanticJSONField (for source-specific data)
   ```

2. **`JobApplication`**

   ```python
   # apps/job_application/models/job_application.py
   - id: UUID
   - job_seeker: ForeignKey(JobSeekerProfile)
   - job_posting: ForeignKey(JobPosting)
   - status: FSMField (pending, applying, applied, failed, manual_required)
   - applied_at: DateTimeField
   - tailored_resume: FileField (AI-tailored version)
   - cover_letter: TextField (AI-generated)
   - error_message: TextField
   - retry_count: IntegerField
   - metadata: PydanticJSONField
   ```

3. **`SearchQuery`**

   ```python
   # apps/job_application/models/search_query.py
   - id: UUID
   - job_seeker: ForeignKey(JobSeekerProfile)
   - query_text: CharField (AI-generated search query)
   - source: CharField
   - last_run: DateTimeField
   - jobs_found_count: IntegerField
   - is_active: BooleanField
   ```

#### External Clients to Create:

```python
# clients/job_scrapers/
  __init__.py
  base.py                    # Base scraper class
  linkedin_scraper.py        # LinkedIn Jobs API/scraping
  indeed_scraper.py          # Indeed API
  google_jobs_scraper.py     # Google Jobs (SerpAPI)
  glassdoor_scraper.py       # Glassdoor
  ziprecruiter_scraper.py    # ZipRecruiter
```

#### Services to Create:

1. **`JobAggregationService`**

   - Generate search queries using LLM based on preferences
   - Coordinate scraping across all sources
   - Deduplication logic (fuzzy matching on title + company)
   - Store jobs in database

2. **`JobScraperService`**

   - Orchestrates individual scrapers
   - Handles rate limiting
   - Manages scraper health checks

#### Celery Tasks:

```python
# apps/job_application/tasks.py
@shared_task
def aggregate_jobs_for_user_task(job_seeker_id: str):
    """Run daily job aggregation for a user"""

@shared_task
def scrape_jobs_from_source_task(source: str, query: str):
    """Scrape specific source"""
```

### Frontend Development (Days 4-5)

#### Pages:

1. **Dashboard** (`/job-seeker/dashboard`)

   - Overview cards (applied today, this week, pending, manual queue)
   - Recent applications list
   - Manual queue notifications

2. **Job Search** (`/job-seeker/jobs`)

   - Job listings with filters
   - Search/filter UI
   - Job detail modal
   - "View on [Source]" buttons

#### Components:

- `JobCard.tsx` (displays job with apply status)
- `JobFilters.tsx` (location, salary, remote, etc.)
- `DashboardStats.tsx`
- `ApplicationsTable.tsx`

### Infrastructure (Day 5)

- Set up rate limiting for scrapers
- Implement job deduplication algorithm
- Add database indexes for performance
- Configure Celery beat for scheduled scraping

### Deliverables:

✅ Job scraping infrastructure for 3+ sources
✅ Job database with deduplication
✅ Celery tasks for automated aggregation
✅ Dashboard showing aggregated jobs
✅ Unit tests for scrapers (with VCR cassettes)

---

## Week 3: Auto-Application Engine

### Backend Development (Days 1-4)

#### New Client:

```python
# clients/automation/
  __init__.py
  playwright_automator.py    # Base Playwright automation
  linkedin_applier.py        # LinkedIn auto-apply
  indeed_applier.py          # Indeed auto-apply
  google_jobs_applier.py     # Google Jobs (redirects)
```

#### Services to Create:

1. **`ApplicationAutomationService`**

   ```python
   # apps/job_application/services/application_automation.py

   @transaction.atomic
   def auto_apply_to_job(job_application: JobApplication):
       """
       Main orchestration:
       1. Tailor resume using LLM
       2. Generate cover letter using LLM
       3. Attempt auto-apply via Playwright
       4. Update application status
       5. Handle failures -> manual queue
       """

   def tailor_resume_for_job(resume: Resume, job: JobPosting) -> File:
       """Use LLM to customize resume for specific job"""

   def generate_cover_letter(profile: JobSeekerProfile, job: JobPosting) -> str:
       """Use LLM to create tailored cover letter"""
   ```

2. **`PlaywrightAutomationService`**

   ```python
   # apps/job_application/services/playwright_automation.py

   def apply_via_linkedin(job_application: JobApplication):
       """
       Steps:
       1. Launch browser (headless)
       2. Navigate to job URL
       3. Detect form fields
       4. Fill in data from profile
       5. Upload tailored resume
       6. Submit application
       7. Capture screenshot on success/failure
       """

   def detect_manual_intervention_required(page) -> bool:
       """Detect if manual action needed (captcha, extra questions)"""
   ```

#### LLM Prompts:

```python
# apps/job_application/prompts/
  resume_tailor_prompt.py
  cover_letter_prompt.py
  search_query_generation_prompt.py
```

#### Models Update:

Add to `JobApplication`:

```python
- automation_screenshots: JSONField (list of screenshot URLs)
- form_fields_detected: JSONField
- form_fields_filled: JSONField
- captcha_encountered: BooleanField
- manual_reason: CharField (choices)
```

#### Celery Tasks:

```python
@shared_task
def auto_apply_to_job_task(job_application_id: str):
    """Background task to apply to a job"""

@shared_task
def batch_apply_task(job_seeker_id: str, max_applications: int = 10):
    """Apply to multiple jobs in batch"""
```

### Frontend Development (Day 5)

#### Pages:

1. **Application Details** (`/job-seeker/applications/[id]`)

   - Application timeline
   - Tailored resume preview
   - Cover letter preview
   - Screenshots from automation
   - Error details if failed

2. **Manual Queue** (`/job-seeker/manual-queue`)

   - List of jobs requiring manual application
   - Reason why manual needed
   - "Apply Externally" button with tracking

#### Components:

- `ApplicationTimeline.tsx`
- `ManualQueueItem.tsx`
- `AutoApplyStatusBadge.tsx`
- `ResumePreviewModal.tsx`

### Infrastructure (Day 5)

- Set up Playwright in Docker/server environment
- Configure browser profiles for authentication
- Implement screenshot storage
- Add retry logic for failed applications

### Deliverables:

✅ Auto-apply working for 2+ job sources
✅ LLM-powered resume tailoring
✅ Cover letter generation
✅ Manual queue functionality
✅ Application detail view with timeline

---

## Week 4: Polish, Testing & Deployment

### Days 1-2: Admin Panel

#### Backend:

- Django admin customization for `JobSeekerProfile`, `JobPosting`, `JobApplication`
- Admin actions: "Retry Failed Applications", "Mark as Manual"
- System health dashboard

#### Frontend Admin Pages:

```
/admin/job-applications/
  - /users (list all job seekers)
  - /applications (all applications with filters)
  - /jobs (job postings)
  - /system-health (scraper status, Celery health)
```

#### Components:

- `AdminJobApplicationsTable.tsx`
- `UserProfileView.tsx`
- `SystemHealthDashboard.tsx`

### Days 3-4: Testing & Bug Fixes

#### Backend Testing:

- ✅ Model tests for all new models
- ✅ Serializer validation tests
- ✅ Service tests (mocked external clients)
- ✅ View/API endpoint tests
- ✅ Celery task tests
- ✅ Integration tests for auto-apply flow

#### Frontend Testing:

- ✅ Unit tests for components (Jest + React Testing Library)
- ✅ Integration tests for forms
- ✅ E2E tests for critical flows (Playwright)

#### Security Audit:

- ✅ Encrypted sensitive fields (SSN, DOB, EEO)
- ✅ Secure file storage for resumes
- ✅ API endpoint permissions
- ✅ Rate limiting on scrapers
- ✅ GDPR/CCPA compliance basics

### Day 5: Deployment & Documentation

#### Backend Deployment:

```bash
# Requirements additions
uv pip install playwright beautifulsoup4 serpapi python-docx PyPDF2

# Playwright setup
playwright install chromium

# Environment variables
SERPAPI_KEY=xxx
LINKEDIN_SCRAPER_EMAIL=xxx
LINKEDIN_SCRAPER_PASSWORD=xxx
INDEED_API_KEY=xxx
```

#### Frontend Deployment:

```bash
# Regenerate API types
pnpm run types:api

# Build & deploy
pnpm run build
```

#### Documentation:

- API documentation (drf-spectacular)
- User guide for job seekers
- Admin guide
- Deployment guide
- Architecture diagram

### Deliverables:

✅ Full admin panel
✅ 80%+ test coverage
✅ Security audit passed
✅ Deployed to production
✅ Documentation complete

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         Next.js Frontend                         │
│  ┌────────────┐  ┌──────────────┐  ┌─────────────────────────┐ │
│  │  Profile   │  │   Dashboard  │  │    Manual Queue         │ │
│  │  Setup     │  │              │  │                         │ │
│  └────────────┘  └──────────────┘  └─────────────────────────┘ │
└──────────────────────────┬──────────────────────────────────────┘
                           │ REST API (JWT Auth)
┌──────────────────────────┴──────────────────────────────────────┐
│                      Django REST Framework                       │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │              apps/job_application/                          │ │
│  │  Models: JobSeekerProfile, Resume, JobPosting,             │ │
│  │          JobApplication, JobPreferences                     │ │
│  │  Services: JobAggregationService, ApplicationAutomationService│
│  └────────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │              External Clients (clients/)                    │ │
│  │  - LLM Client (OpenAI)                                      │ │
│  │  - Job Scrapers (LinkedIn, Indeed, Google Jobs, etc.)      │ │
│  │  - Playwright Automation                                    │ │
│  └────────────────────────────────────────────────────────────┘ │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────────┐
│                    Celery + Redis (Background)                   │
│  ┌──────────────────┐  ┌─────────────────┐  ┌────────────────┐ │
│  │ Job Aggregation  │  │  Auto-Apply     │  │ Resume Parse   │ │
│  │ (Daily)          │  │  (On-demand)    │  │ (On Upload)    │ │
│  └──────────────────┘  └─────────────────┘  └────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────────┐
│               PostgreSQL Database (PostGIS)                      │
│  - Users & Profiles                                              │
│  - Job Postings (deduplicated)                                   │
│  - Job Applications (with status tracking)                       │
│  - Encrypted sensitive data                                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## Critical Dependencies

### Python Packages (add to requirements.txt):

```txt
# Existing dependencies already in project
# django==4.2.x
# djangorestframework==3.14.x
# celery==5.3.x
# redis==5.x
# djangorestframework-simplejwt==5.3.x
# drf-spectacular==0.27.x

# New for Job Agent MVP
playwright==1.40.0
beautifulsoup4==4.12.0
lxml==4.9.3
google-search-results==2.4.2  # SerpAPI for Google Jobs
python-docx==1.1.0  # Resume parsing
PyPDF2==3.0.1  # Resume parsing
cryptography==41.0.7  # Encrypted fields
pillow==10.1.0  # Screenshot handling
fake-useragent==1.4.0  # Scraper user agents
```

### Frontend Packages (add to package.json):

```json
{
  "dependencies": {
    "react-dropzone": "^14.2.3",
    "react-pdf": "^7.5.1",
    "@tanstack/react-table": "^8.10.7",
    "recharts": "^2.10.0",
    "date-fns": "^2.30.0"
  }
}
```

---

## Risk Mitigation

### High-Risk Items:

1. **Job Site Anti-Scraping**
   - Mitigation: Use official APIs where available, implement rate limiting, rotate user agents
2. **Auto-Apply Complexity**
   - Mitigation: Start with LinkedIn Easy Apply, add fallback to manual queue
3. **LLM Costs**
   - Mitigation: Cache resume tailoring, use GPT-3.5 instead of GPT-4 for less critical tasks
4. **Data Privacy**
   - Mitigation: Encrypt sensitive fields, implement proper access controls, add audit logs

### Medium-Risk Items:

1. **Resume Parsing Accuracy**
   - Mitigation: Allow manual editing after AI parsing
2. **Job Deduplication**
   - Mitigation: Use fuzzy matching with configurable threshold
3. **Playwright Stability**
   - Mitigation: Comprehensive error handling, screenshot on failures, retry logic

---

## Success Metrics (End of Month)

### Technical Metrics:

- ✅ 80%+ test coverage
- ✅ <3s page load times
- ✅ 99% uptime
- ✅ <5% failed auto-applications (non-manual-queue)

### Feature Metrics:

- ✅ User can complete profile setup in <10 minutes
- ✅ Job aggregation finds 50+ relevant jobs per user per day
- ✅ Auto-apply success rate >60% (excluding manual queue)
- ✅ Resume tailoring generates unique content per job

### User Experience Metrics:

- ✅ Dashboard loads all data in <2s
- ✅ Manual queue clearly shows why intervention needed
- ✅ Application history is complete and accurate

## Weekly Review (End of Each Week)

1. Demo completed features
2. Review test coverage
3. Update project board
4. Adjust next week's plan if needed
5. Deploy to staging environment

---

## Emergency Contacts & Resources

### APIs & Services:

- OpenAI API: https://platform.openai.com/
- SerpAPI (Google Jobs): https://serpapi.com/
- LinkedIn Jobs API: https://developer.linkedin.com/
- Indeed API: https://indeed.com/publisher
