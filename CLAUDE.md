# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **fully automated Zoom extraction system** that processes recordings from multiple Zoom accounts (3 primary + 1 personal), extracts full video recordings, transcripts, AI summaries, attendee data, and other metadata, then organizes everything in **account-specific Google Drive folders** with **real-time Google Sheets reporting** and **consolidated attendance tracking**.

**📋 Product Requirements**: See `docs/m3_sep2025_prd.md` for detailed M3 Sep 2025 feature specifications, implementation phases, and technical requirements.

### Key Features
- **Bulletproof Automation**: Survives power outages, system restarts, and macOS updates
- **Multi-Account Processing**: Handles both primary (admin) and personal Zoom accounts with separate folder organization
- **Full Video Downloads**: Downloads complete MP4 recordings, not just URLs
- **Comprehensive Data Extraction**: Transcripts, AI summaries, attendee lists, smart chapters/highlights, audio files, chat logs, timelines
- **Account-Specific Organization**: Separate Google Drive folders for admin vs personal extractions
- **Real-time Reporting**: Updates session and attendance spreadsheets automatically
- **Self-Healing**: Monitors and automatically repairs broken jobs
- **Duplicate Prevention**: Intelligent duplicate folder cleanup and session deduplication
- **M3 Sep 2025 Support**: Specialized handling for M3 course sessions with custom folder structure
- **Consolidated Email Reports**: Single daily email with session summaries for both accounts
- **WordPress Dashboard Automation**: Auto-generates and publishes interactive M3 dashboard to live website

## Commands

### Daily Operations
- `just daily-extraction` - Run the main daily extraction process (both accounts)
- `just run-personal` - Extract from personal account only
- `just run-admin` - Extract from admin accounts only
- `just catch-up` - Run catch-up extraction for all accounts
- `just catch-up-personal` - Catch-up extraction for personal account
- `just catch-up-admin` - Catch-up extraction for admin accounts

### Testing & Verification
- `just test-auth` - Test personal account authentication
- `just test-admin` - Test primary account authentication
- `just verify-sync` - Verify Google Drive synchronization
- `just check-storage` - Check personal account storage
- `just update-attendance` - Update consolidated attendance spreadsheet

### M3 Sep 2025 Operations
- `just test-notification-system` - Test M3 notification system
- `just send-mentor-emails "Program Name"` - Send attendance report to specific M3 mentor
- `just send-all-mentor-emails` - Send attendance reports to all M3 mentors

### WordPress Dashboard
- `just publish-wordpress` - Generate and publish M3 dashboard to genwise.in/m3-sep2025-dashboard
- `just update-wordpress-ready` - Prepare dashboard for manual upload (if automation fails)

### Scheduling & Automation
- `just setup-cron` - Set up automated scheduling via LaunchAgent
- `just setup-persistent` - Set up scheduling that survives restarts/power outages
- `just setup-auto-recovery` - Set up automatic recovery after macOS updates
- `just setup-complete` - Complete automated setup (persistent + auto-recovery)
- `just start-scheduler` - Start the daily scheduler
- `just stop-scheduler` - Stop the daily scheduler

### Maintenance & Utilities
- `just clean-logs` - Remove log files
- `just clean-temp` - Clean temporary files
- `python scripts/fix_duplicate_folders.py` - Fix duplicate course folders in admin directory
- `python scripts/verify_cleanup.py` - Verify duplicate cleanup was successful

### Setup & Installation

**Quick Start:**
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env  # Edit with your credentials

# 3. Set up complete automation (one-time)
just setup-complete

# 4. Test the system
just test-auth
just test-admin
```

**What `setup-complete` Does:**
- Sets up persistent LaunchAgents for daily extraction
- Configures auto-recovery monitoring for system updates
- Enables restart-resistant scheduling
- Creates all necessary log directories

### Development
- No specific test framework - manual testing via test scripts
- All commands available via `just` (see JUSTFILE_REFERENCE.md)
- Development mode: Run individual scripts directly from `scripts/`

## Architecture

### Account-Specific Organization

**Multi-Account Structure:**
- **Admin Account**: Handles 3 primary users via Server-to-Server OAuth
  - Folder ID: `1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH`
  - Processes: sowmya@genwise.in, janani@genwise.in, third user
- **Personal Account**: Separate credentials and folder organization
  - Folder ID: `19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9`
  - Independent processing pipeline

**General Folder Structure:**
```
Admin (1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH)/
├── Course Name/
│   └── Session_Date/
│       ├── recording_with_speaker.mp4     (Full video)
│       ├── audio_recording.m4a
│       ├── transcript.vtt
│       ├── ai_summary.json
│       ├── ai_next_steps.json
│       ├── TIMELINE_timeline.txt
│       ├── chat_log.txt
│       └── session_metadata.json

Personal (19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9)/
└── Same structure
```

**M3 Sep 2025 Specialized Structure:**
```
Admin (1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH)/
└── M3 Sep 2025/
    ├── Pri Math/              [✅ Manually created subject folder]
    │   ├── Session 1/         [Auto-created session folders as needed]
    │   ├── Session 2/         [Auto-created session folders as needed]
    │   └── Teacher Hour 1/    [Auto-created session folders as needed]
    ├── MS Math/               [✅ Manually created subject folder]
    │   ├── Session 1/         [Auto-created session folders as needed]
    │   └── Teacher Hour 1/    [Auto-created session folders as needed]
    ├── Pri Science/           [Auto-created subject folder when first session detected]
    │   └── [Session folders auto-created as sessions occur]
    └── MS Science/            [Auto-created subject folder when first session detected]
        └── [Session folders auto-created as sessions occur]
```

**M3 Session Detection:**
- **Pattern**: `M3 (Pri|MS) (Math|Science) Sep 2025 - (Session|Teacher.*Hour.*) \d+`
- **Examples**:
  - "M3 Pri Math Sep 2025 - Session 1" → `M3 Sep 2025/Pri Math/Session 1/`
  - "M3 MS Science Sep 2025 - Teacher's Hours 2" → `M3 Sep 2025/MS Science/Teacher Hour 2/`
- **Teacher Hour Normalization**: "Teacher's Hours", "Teachers Hours" → "Teacher Hour X"

### Core Components

**Service Layer (`app/services/`):**
- `zoom_client.py` - Zoom API operations, OAuth token management, full recording downloads
- `drive_manager.py` - Google Drive folder creation, file uploads, account-specific organization
- `analysis.py` - AI analysis and content processing
- `vtt_parser.py` - WebVTT transcript parsing
- `api_queue.py` - API rate limiting and request queuing

**Data Models (`app/models/`):**
- `schemas.py` - Pydantic models for Zoom recordings, analysis results, API responses

### Extraction Workflow

1. **Authentication**: Generate OAuth tokens for each account type
2. **Recording Discovery**: Query Zoom API for recordings from last 24 hours
3. **Content Extraction**: Download full MP4 videos, transcripts, AI summaries, smart chapters/highlights, audio files, chat logs, timelines
4. **Attendee Data**: Extract participant information with join/leave times and duration
5. **Account-Specific Organization**: Route to correct Drive folder based on account type
6. **Drive Organization**: Create folder structure: `Course Name/Session_Date/files`
7. **Metadata Storage**: Save session metadata, attendee info, Zoom URLs
8. **Sheets Reporting**: Update main Google Sheets with file URLs and session data
9. **Attendance Tracking**: Update consolidated attendance spreadsheet (filters waiting room)
10. **Deduplication**: Remove duplicate files based on UUID tracking

### Configuration (`config.py`)

**Environment Variables Required:**
- Zoom credentials: `ZOOM_CLIENT_ID`, `ZOOM_CLIENT_SECRET`, `ZOOM_ACCOUNT_ID`
- Personal Zoom: `PERSONAL_ZOOM_CLIENT_ID`, `PERSONAL_ZOOM_CLIENT_SECRET`, `PERSONAL_ZOOM_ACCOUNT_ID`
- Google APIs: `GOOGLE_CREDENTIALS_FILE`, `GOOGLE_SHARED_DRIVE_ID`
- Account-specific folders: `PRIMARY_DRIVE_FOLDER_ID`, `PERSONAL_DRIVE_FOLDER_ID`
- Reports: `ZOOM_REPORT_ID` (Google Sheets ID)

**Folder Structure Template** (`FOLDER_STRUCTURE`):
- Course-based organization with session subfolders
- Standardized file naming: `transcript.vtt`, `ai_summary.json`, `recording_with_speaker.mp4`, etc.

### Scheduling System

**LaunchAgent Setup** (macOS):
- Daily execution: Personal at 1 AM, Admin at 3 AM IST
- **Auto-Recovery Monitor**: Hourly checks + runs at startup
- Fully persistent across reboots and macOS updates
- Automatic log rotation and error handling

**Key Scripts:**
- `scripts/simple_daily_extraction.py` - Main extraction orchestrator with attendance tracking
- `scripts/create_attendance_spreadsheet.py` - Consolidated attendance reporting
- `scripts/consolidated_email_notifier.py` - Single email system for both accounts
- `scripts/daily_extraction_consolidated.py` - Consolidated daily extraction wrapper
- `scripts/automation/mentor_notification_system.py` - M3 mentor email notifications
- `scripts/cron/auto_recovery_monitor.sh` - System health monitoring and recovery
- `scripts/cron/setup_persistent_jobs.sh` - Persistent LaunchAgent setup
- `scripts/cron/setup_auto_recovery.sh` - Auto-recovery system setup
- `scripts/catch_up_extraction.py` - Backfill missed recordings
- `scripts/fix_duplicate_folders.py` - Clean up duplicate course folders
- `scripts/verify_cleanup.py` - Verify duplicate cleanup completion

**Automation Features:**
- **Restart Resilience**: Survives power outages and system restarts
- **Update Recovery**: Automatically restores after macOS updates
- **Health Monitoring**: Detects and fixes broken jobs automatically
- **Email Notifications**: Alerts for recovery events (if configured)
- **Duplicate Management**: Automatic cleanup of duplicate folders

## File Organization

**Processed Files Tracking:**
- `processed_meetings.json` - Personal account processed UUIDs
- `processed_admin_meetings.json` - Admin accounts processed UUIDs

**Reporting & Tracking:**
- `zoom_sessions_sheet_id.txt` - Main sessions Google Sheets ID
- `attendance_sheet_id.txt` - Consolidated attendance spreadsheet ID
- `.last_system_version` - System version tracking for update detection

**Key Google Sheets:**
- **Consolidated Attendance Spreadsheet**: `1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8`
  - Contains attendance data from all processed sessions
  - Multiple sheets: Main data, MM Math MS/Primary Attendance, Science Attendance, Pivot Tables
  - Used by M3 attendance dashboard for real attendance data
  - Automatically updated during daily extractions
- **Registration/Schedules Spreadsheet**: `1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA`
  - Course registration data for participants
  - Scheduling information for M3 sessions
  - Cross-reference for attendance validation
  - **Tab Structure:**
    - `Schedules`: Contains M3 Sep 2025 session schedules
    - `Primary Math participants`: M3 Sep 2025 Primary Math registered participants
    - `Middle school Math participants`: M3 Sep 2025 MS Math registered participants
    - `Primary Science participants`: M3 Sep 2025 Primary Science registered participants
    - `MS Science participants`: M3 Sep 2025 MS Science registered participants

**M3 Sep 2025 Session Schedules:**
- **Math Sessions** (Saturdays 3-5 PM):
  - 13-Sep-2025 ✅ (completed), 27-Sep-2025, 25-Oct-2025, 8-Nov-2025, 22-Nov-2025, 6-Dec-2025, 3-Jan-2026, 17-Jan-2026
- **Science Sessions** (Saturdays 3-5 PM):
  - 20-Sep-2025, 11-Oct-2025, 1-Nov-2025, 15-Nov-2025, 29-Nov-2025, 10-Jan-2026, 31-Jan-2026, 14-Feb-2026
- **Teacher Hours**: Additional Tuesday/Wednesday sessions (6-8:30 PM) based on teacher cohort participation

**M3 Dashboard School Filter Groups:**
- **TVS Academy**: Schools containing "TVS"
- **SNS**: Schools containing "SNS" or "Shiv Nadar"
- **Kumarans**: Schools containing "Kumaran"
- **PSBB**: Schools containing "Padma Seshadri" or "PSBB" or "P.S.B.B"
- **GEMS Group**: Schools containing "GEMS" or "Our Own" or "Millennium"
- **Dr Kalmadi Shamarao**: Schools containing "Kalmadi"
- **PICT**: Schools containing "PICT"
- **Sanskriti The Gurukul**: Schools containing "Sanskriti" or "Gurukul" or "STG"

**Logging:**
- `logs/` directory with daily logs for all operations
- `logs/auto_recovery*.log` - Auto-recovery monitoring logs
- `logs/*_launchd*.log` - LaunchAgent execution logs
- `logs/daily_extraction_*.log` - Daily extraction logs
- Separate logs for personal vs admin processing

## Current System Status (September 21, 2025)

### ✅ WORKING PERFECTLY:
- **Full Video Downloads**: System downloads complete MP4 recordings to Google Drive
- **Account Separation**: Admin and personal extractions go to correct folders
- **Bulletproof Automation**: Daily scheduler works through power outages and macOS updates
- **Duplicate Cleanup**: Successfully resolved 4 duplicate course folders in admin directory
- **Comprehensive Extraction**: All file types (videos, audio, transcripts, AI summaries, chat logs, timelines) downloading correctly
- **WordPress Dashboard Automation**: M3 dashboard auto-generates and publishes to https://genwise.in/m3-sep2025-dashboard
- **SCHEDULED AUTOMATION SUCCESS**: LaunchAgent running successfully at midnight (confirmed Sep 21, 2025)
- **7 PM IST Schedule**: Updated to run at 7 PM for better visibility of daily results

### 🚀 NEW FEATURES (Sep 20, 2025):
- **WordPress Dashboard Automation**: Full end-to-end automation from data extraction to live web dashboard
- **OAuth2 Authentication**: Proper WordPress.com API access for Commerce plan
- **HTML Block Rendering**: Interactive dashboard renders correctly using `<!-- wp:html -->` blocks
- **Live URL**: https://genwise.in/m3-sep2025-dashboard automatically updated daily
- **Complete Workflow**: Sessions → Drive → Attendance → Dashboard → WordPress (fully automated)

### 🔧 RECENT FIXES (Sep 19-20, 2025):
- **Fixed 6+ week extraction failure**: Both admin & personal automation now working
- **Moved to account-specific folders**: Proper organization by account type
- **Cleaned up duplicates**: Merged sessions and removed 4 duplicate course folders
- **Enhanced error handling**: Better duplicate detection and cleanup scripts

### 📂 FOLDER ORGANIZATION:
- **Admin Folder**: `1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH` (19 unique course folders)
- **Personal Folder**: `19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9`
- **No Duplicates**: All course folders are unique and properly organized

## Development Notes

- Uses FastAPI for webhook endpoints (optional web interface)
- Google Drive API with service account authentication
- Zoom Server-to-Server OAuth for API access
- WebVTT parsing for transcript processing
- Pandas for CSV/data manipulation
- Pydantic for data validation and serialization
- Account-specific routing logic in `drive_manager.py`

## Common Tasks

**Adding New File Types:**
1. Update `FOLDER_STRUCTURE` in `config.py`
2. Add extraction logic in `zoom_client.py`
3. Update upload process in extraction scripts

**New Account Setup:**
1. Add credentials to `.env`
2. Update `get_oauth_token()` in `zoom_client.py`
3. Create new extraction script if needed
4. Add account-specific folder ID

**Debugging Extraction Issues:**
1. Check logs in `logs/` directory
2. Verify OAuth tokens with `just test-auth` or `just test-admin`
3. Test individual account processing
4. Check Google Drive permissions and quotas
5. Run `python scripts/verify_cleanup.py` to check for duplicates

**Managing Duplicate Folders:**
1. Run `python scripts/fix_duplicate_folders.py` to merge and clean duplicates
2. Use `python scripts/verify_cleanup.py` to verify cleanup success
3. Check `HANDOVER_SUMMARY.md` for recent cleanup history

## Dashboard & Monitoring

- `scripts/dashboard/` - Contains various HTML dashboards for monitoring
- Google Sheets integration for real-time session tracking
- Attendance spreadsheet with waiting room filtering
- Log-based monitoring and health checks

## ⚠️ CRITICAL TESTING REQUIREMENTS & LESSONS LEARNED (Sep 21, 2025)

### 🚨 MANDATORY TESTING RULE
**ALWAYS TEST MANUALLY BEFORE SCHEDULING AUTOMATION**
- NEVER schedule LaunchAgents without testing the exact script first
- ALWAYS verify the script works with manual execution before automation
- NEVER trust that fixes work without verification

### 🔴 CRITICAL DON'TS (AVOID THESE MISTAKES)
1. **DON'T claim success without verification** - Check actual results, not just log messages
2. **DON'T schedule automation without testing** - Always test the exact script manually first
3. **DON'T use system Python in LaunchAgents** - Use miniforge3/conda Python with proper environment
4. **DON'T use relative paths in LaunchAgents** - Always use absolute paths
5. **DON'T re-import datetime inside functions** - Import once at the top of the file
6. **DON'T trust "success" messages** - Verify actual outcomes in Google Drive/spreadsheets
7. **DON'T make multiple changes without testing each** - Test incrementally
8. **DON'T assume LaunchAgent permissions match manual runs** - They have different security contexts

### ✅ CRITICAL DO'S (FOLLOW THESE PRACTICES)
1. **DO test every script manually first** - Run the exact command that LaunchAgent will use
2. **DO use miniforge3 Python** - Source conda environment in all automation scripts
3. **DO verify actual results** - Check Google Drive folders, attendance sheets, not just logs
4. **DO use absolute paths everywhere** - LaunchAgents run from root, not project directory
5. **DO check error logs thoroughly** - Don't just look at stdout, check stderr too
6. **DO test M3 detection with actual titles** - Use exact titles from Zoom, not assumed formats
7. **DO backup before modifying** - Keep .backup files before changing processed lists
8. **DO document all changes** - Update CLAUDE.md immediately when issues are found

### 🎯 LAUNCHAGENT AUTOMATION CHECKLIST
Before scheduling ANY LaunchAgent:
- [ ] Test script manually with exact same command
- [ ] Verify it uses miniforge3 Python (not system Python)
- [ ] Check all paths are absolute
- [ ] Verify conda environment activation
- [ ] Test with actual data (not empty runs)
- [ ] Check both stdout AND stderr logs
- [ ] Verify actual results in Google Drive/sheets
- [ ] Document the working command in CLAUDE.md

### 📝 SPECIFIC FIXES APPLIED (Sep 21, 2025)
1. **M3 Detection Pattern 4 Added**: Pattern for `M3 (MS|Pri) (Math|Science) Sep 2025` format in `app/services/m3_detector.py`
2. **Python Environment Fixed**: LaunchAgents must use miniforge3 with conda activation
3. **Datetime Import Fixed**: Removed redundant imports inside functions in `daily_extraction_consolidated.py`
4. **Session Number Extraction**: Filter out years and M3 prefix from session numbers
5. **Absolute Paths Required**: All file operations need full paths in LaunchAgents
6. **Working Directory Added**: Set WorkingDirectory in plist files for proper context
7. **Dashboard Title Fixed**: Removed duplicate titles and unwanted subtitles
8. **WordPress Footer Hidden**: Added CSS to hide theme footer on dashboard page
9. **LaunchAgent Consolidated**: Removed duplicates, kept single consolidated agent at 7 PM IST

### 🔧 WORDPRESS DASHBOARD CRITICAL FIX (Sep 21, 2025)
**Issue**: Dashboard showed duplicate titles (WordPress page title + HTML title)
**Root Cause**: WordPress uses `create_final_m3_dashboard.py` not `m3_attendance_dashboard.py`
**Fix**: Set empty WordPress page title, let HTML handle display
**Key Learning**: WordPress publishing script determines which dashboard generator is used

### 📊 M3 DASHBOARD ENHANCEMENTS (Sep 22, 2025)
**Achievement Summary:**
1. **Fixed M3 Dashboard Completeness**: Added Sep 20 Science session attendance data, session summary rows showing "x/y (z%)" format per date
2. **WordPress Theme Override**: Implemented maximum-specificity CSS with `html body` selectors and `!important` declarations to force styling consistency
3. **Cache-Busting System**: Added automatic timestamp parameters to WordPress URLs, preventing stale content for shared links
4. **WordPress Publishing Fix**: Removed page title duplication by setting empty title in API, enhanced footer hiding with comprehensive CSS selectors

**Key Learnings:**
1. **WordPress Theme CSS Override**: Must use `html body .classname { property: value !important; }` for maximum specificity
2. **WordPress Footer Hiding**: Target ALL possible footer selectors: `footer, .site-footer, .colophon, #colophon, .footer-widgets, etc.`
3. **Cache-Busting URLs**: WordPress.com Commerce plans have aggressive CDN caching - use `?v=timestamp` parameters
4. **Dashboard Generator Files**: `create_final_m3_dashboard.py` is for WordPress (live data), `create_accurate_dashboard.py` is for local (hardcoded)
5. **Session Summary Implementation**: Add summary row calculation in JavaScript `renderTable()` function with dedicated CSS class
6. **WordPress API Title Handling**: Set empty title in API request to avoid duplication with HTML-generated title

## 🔄 DAILY AUTOMATION EXECUTION PIPELINE

### Daily Scheduled Run (7 PM IST)
The system runs automatically every day at 7:00 PM IST via LaunchAgent. Here's the complete execution flow:

#### 1️⃣ **LaunchAgent Trigger**
- **Plist**: `com.genwise.consolidated.zoom.extraction.plist`
- **Script**: `/Users/rajeshpanchanathan/Library/LaunchAgents/Scripts/run_consolidated_daily.sh`
- **Schedule**: Daily at 13:30 UTC (7:00 PM IST)

#### 2️⃣ **Environment Setup**
```bash
source /Users/rajeshpanchanathan/miniforge3/etc/profile.d/conda.sh
conda activate base
cd /Users/rajeshpanchanathan/Documents/genwise/projects/zoom-extraction-system
```

#### 3️⃣ **Main Orchestrator**
- **Script**: `scripts/daily_extraction_consolidated.py`
- **Function**: Coordinates all extraction, processing, and reporting tasks

#### 4️⃣ **Extraction Phase**
1. **Personal Account** (`scripts/extract_personal_videos.py`)
   - OAuth authentication with personal Zoom credentials
   - Downloads recordings from last 24 hours
   - Uploads to Personal Drive folder: `19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9`
   - Updates `processed_meetings.json`

2. **Admin Accounts** (`scripts/extract_admin_videos.py`)
   - Server-to-Server OAuth for 3 primary accounts
   - Downloads recordings from sowmya@, janani@, and third user
   - Uploads to Admin Drive folder: `1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH`
   - Updates `processed_admin_meetings.json`

#### 5️⃣ **Dashboard Generation**
1. **Local Dashboard** (`scripts/dashboard/create_accurate_dashboard.py`)
   - Generates hardcoded attendance summary
   - Creates `accurate_dashboard.html`

2. **WordPress Dashboard** (`scripts/create_final_m3_dashboard.py`)
   - Fetches live data from Google Sheets
   - Generates `m3_final_dashboard.html`
   - Includes session summaries, school filters, CSV export

#### 6️⃣ **WordPress Publishing**
- **Script**: `scripts/wordpress_curl_solution.py`
- **Process**:
  1. Calls `create_final_m3_dashboard.py` to generate latest dashboard
  2. Uses WordPress.com OAuth API to update page (ID: 7426)
  3. Sets empty title to avoid duplication
  4. Adds cache-busting timestamp: `?v={timestamp}`
- **Live URL**: https://genwise.in/m3-sep2025-dashboard/

#### 7️⃣ **Email Notification**
- **Script**: `consolidated_email_notifier.py`
- **Content**: Single consolidated report with:
  - Personal account extraction summary
  - Admin account extraction summary
  - Session counts and file statistics
  - Error reporting if any
- **Recipient**: rajesh@genwise.in

#### 8️⃣ **Completion & Logging**
- Exit code 0 on success, 1 on errors
- Logs stored in `logs/` directory
- Typical execution time: 5-10 minutes

### Manual Execution Commands
```bash
# Run complete daily pipeline
just daily-extraction

# Run individual components
just run-personal          # Personal account only
just run-admin             # Admin accounts only
just publish-wordpress     # Update WordPress dashboard only

# Catch-up for missed sessions
just catch-up              # All accounts
just catch-up-personal     # Personal only
just catch-up-admin        # Admin only
```

### Error Recovery
- Auto-recovery monitor runs hourly via `auto_recovery_monitor.sh`
- Detects and repairs broken LaunchAgent jobs
- Survives system restarts and macOS updates
- Logs recovery events in `logs/auto_recovery*.log`