# Job Application Automation System

A Python-based automation system for applying to startup job postings that don't require authentication.

## Features

- **ATS Platform Detection**: Automatically detects and handles different ATS platforms (AshbyHQ, Greenhouse, Lever, Workday, etc.)
- **Smart Form Filling**: Intelligently fills application forms with user profile data
- **Resume Upload**: Automatically uploads resume files
- **Application Tracking**: Tracks application status and success rates
- **Batch Processing**: Apply to multiple jobs with configurable delays
- **Error Handling**: Comprehensive error handling with screenshots for debugging
- **Statistics**: Detailed analytics and reporting

## Supported ATS Platforms

- **AshbyHQ** (jobs.ashbyhq.com) - Easy complexity
- **Greenhouse** (boards.greenhouse.io) - Medium complexity
- **Lever** (jobs.lever.co) - Easy complexity
- **Workday** (workday.com) - Hard complexity
- **Custom** - Fallback for other platforms

## Installation

1. **Clone or download the automation system**

```bash
cd auto-apply
```

2. **Install dependencies**

```bash
pip install -r requirements.txt
```

3. **Install Playwright browsers**

```bash
playwright install chromium
```

## Setup

1. **Create user profile**

```bash
python main.py --interactive --jobs-file your_jobs.json
```

2. **Or create a sample profile**

```bash
python main.py --jobs-file your_jobs.json
```

## Usage

### Basic Usage

```bash
python main.py --jobs-file jobs.json --max-applications 10
```

### Interactive Mode

```bash
python main.py --jobs-file jobs.json --interactive
```

### Headless Mode

```bash
python main.py --jobs-file jobs.json --headless
```

### Export Results

```bash
python main.py --jobs-file jobs.json --export-csv
```

## Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Browser settings
HEADLESS=true
BROWSER_TIMEOUT=30000
PAGE_TIMEOUT=10000

# Application limits
MAX_APPLICATIONS_PER_DAY=10
MIN_DELAY_BETWEEN_APPLICATIONS=300
MAX_DELAY_BETWEEN_APPLICATIONS=600

# User profile
USER_FIRST_NAME=John
USER_LAST_NAME=Doe
USER_EMAIL=john.doe@example.com
USER_PHONE=+1-555-123-4567
USER_LINKEDIN=https://linkedin.com/in/johndoe
USER_PORTFOLIO=https://johndoe.dev
RESUME_PATH=resume.pdf
```

### Job Data Format

Your jobs JSON file should contain an array of job objects:

```json
[
  {
    "title": "Senior Software Engineer",
    "company": "Notion",
    "location": "San Francisco, CA",
    "description": "We are looking for a senior software engineer...",
    "url": "https://jobs.ashbyhq.com/notion/12345",
    "salary": "$150,000 - $200,000",
    "job_type": "Full-time",
    "is_remote": false,
    "experience_level": "Senior",
    "department": "Engineering"
  }
]
```

## File Structure

```
auto-apply/
├── main.py                 # Main execution script
├── config.py              # Configuration settings
├── models.py              # Data models
├── ats_detector.py        # ATS platform detection
├── automation_engine.py   # Core automation engine
├── job_processor.py       # Job processing and management
├── utils.py               # Utility functions
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── screenshots/          # Screenshots for debugging
├── logs/                 # Log files
├── exports/              # Exported results
└── resumes/              # Resume files
```

## Command Line Options

- `--jobs-file`: JSON file containing job data (required)
- `--profile-file`: User profile file (default: user_profile.json)
- `--max-applications`: Maximum number of applications (default: 10)
- `--headless`: Run browser in headless mode
- `--interactive`: Interactive setup mode
- `--export-csv`: Export results to CSV
- `--log-level`: Logging level (DEBUG, INFO, WARNING, ERROR)

## Safety Features

- **Rate Limiting**: Configurable delays between applications
- **Daily Limits**: Maximum applications per day
- **Error Handling**: Comprehensive error handling with screenshots
- **Retry Logic**: Automatic retry for failed applications
- **Business Hours**: Optional business hours checking

## Monitoring and Analytics

The system provides detailed analytics:

- Application success rates by ATS platform
- Processing times and performance metrics
- Daily application tracking
- Error analysis and debugging information

## Troubleshooting

### Common Issues

1. **Browser not found**

   ```bash
   playwright install chromium
   ```

2. **Resume file not found**

   - Ensure resume file exists and is accessible
   - Check file permissions
   - Verify file format (PDF, DOC, DOCX)

3. **Form detection issues**
   - Check screenshots in `screenshots/` directory
   - Review logs for detailed error information
   - Some forms may require manual intervention

### Debug Mode

Run with debug logging:

```bash
python main.py --jobs-file jobs.json --log-level DEBUG
```

## Legal and Ethical Considerations

- **Respect Rate Limits**: Don't overload company servers
- **Follow Terms of Service**: Check each company's ToS before automating
- **Personal Data**: Handle personal information responsibly
- **Professional Use**: Use for legitimate job applications only

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is for educational and personal use only. Please use responsibly and in accordance with applicable laws and terms of service.

