# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **fully automated Zoom extraction system** that processes recordings from multiple Zoom accounts (3 primary + 1 personal), extracts transcripts, AI summaries, attendee data, and other metadata, then organizes everything in Google Drive with **real-time Google Sheets reporting** and **consolidated attendance tracking**.

### Key Features
- **Bulletproof Automation**: Survives power outages, system restarts, and macOS updates
- **Multi-Account Processing**: Handles both primary and personal Zoom accounts
- **Comprehensive Data Extraction**: Transcripts, AI summaries, attendee lists, smart chapters/highlights  
- **Intelligent Organization**: Auto-creates Google Drive folder structures
- **Real-time Reporting**: Updates session and attendance spreadsheets automatically
- **Self-Healing**: Monitors and automatically repairs broken jobs

## Commands

### Daily Operations
- `just daily-extraction` - Run the main daily extraction process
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

### Scheduling & Automation
- `just setup-cron` - Set up automated scheduling via LaunchAgent
- `just setup-persistent` - Set up scheduling that survives restarts/power outages
- `just setup-auto-recovery` - Set up automatic recovery after macOS updates
- `just setup-complete` - Complete automated setup (persistent + auto-recovery)
- `just start-scheduler` - Start the daily scheduler
- `just stop-scheduler` - Stop the daily scheduler

### Maintenance
- `just clean-logs` - Remove log files
- `just clean-temp` - Clean temporary files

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

### Core Components

**Multi-Account Structure:**
- Primary Zoom account handles 3 users via Server-to-Server OAuth
- Personal Zoom account handled separately with own credentials
- Both accounts process in parallel for efficiency

**Service Layer (`app/services/`):**
- `zoom_client.py` - Zoom API operations, OAuth token management, recording extraction
- `drive_manager.py` - Google Drive folder creation, file uploads, organization
- `analysis.py` - AI analysis and content processing  
- `vtt_parser.py` - WebVTT transcript parsing
- `api_queue.py` - API rate limiting and request queuing

**Data Models (`app/models/`):**
- `schemas.py` - Pydantic models for Zoom recordings, analysis results, API responses

### Extraction Workflow

1. **Authentication**: Generate OAuth tokens for each account type
2. **Recording Discovery**: Query Zoom API for recordings from last 24 hours
3. **Content Extraction**: Download transcripts, AI summaries, smart chapters/highlights  
4. **Attendee Data**: Extract participant information with join/leave times and duration
5. **Drive Organization**: Create folder structure: `Course Name/Session_Date/files`
6. **Metadata Storage**: Save session metadata, attendee info, Zoom URLs
7. **Sheets Reporting**: Update main Google Sheets with file URLs and session data
8. **Attendance Tracking**: Update consolidated attendance spreadsheet (filters waiting room)
9. **Deduplication**: Remove duplicate files based on UUID tracking

### Configuration (`config.py`)

**Environment Variables Required:**
- Zoom credentials: `ZOOM_CLIENT_ID`, `ZOOM_CLIENT_SECRET`, `ZOOM_ACCOUNT_ID`
- Personal Zoom: `PERSONAL_ZOOM_CLIENT_ID`, `PERSONAL_ZOOM_CLIENT_SECRET`, `PERSONAL_ZOOM_ACCOUNT_ID`
- Google APIs: `GOOGLE_CREDENTIALS_FILE`, `GOOGLE_DRIVE_ROOT_FOLDER`, `GOOGLE_SHARED_DRIVE_ID`
- Reports: `ZOOM_REPORT_ID` (Google Sheets ID)

**Folder Structure Template** (`FOLDER_STRUCTURE`):
- Course-based organization with session subfolders
- Standardized file naming: `transcript.vtt`, `ai_summary.json`, etc.

### Scheduling System

**LaunchAgent Setup** (macOS):
- Daily execution: Personal at 1 AM, Admin at 3 AM IST
- **Auto-Recovery Monitor**: Hourly checks + runs at startup
- Fully persistent across reboots and macOS updates
- Automatic log rotation and error handling

**Key Scripts:**
- `scripts/simple_daily_extraction.py` - Main extraction orchestrator with attendance tracking
- `scripts/create_attendance_spreadsheet.py` - Consolidated attendance reporting
- `scripts/cron/auto_recovery_monitor.sh` - System health monitoring and recovery
- `scripts/cron/setup_persistent_jobs.sh` - Persistent LaunchAgent setup
- `scripts/cron/setup_auto_recovery.sh` - Auto-recovery system setup
- `scripts/catch_up_extraction.py` - Backfill missed recordings

**Automation Features:**
- **Restart Resilience**: Survives power outages and system restarts
- **Update Recovery**: Automatically restores after macOS updates  
- **Health Monitoring**: Detects and fixes broken jobs automatically
- **Email Notifications**: Alerts for recovery events (if configured)

## File Organization

**Processed Files Tracking:**
- `processed_meetings.json` - Personal account processed UUIDs
- `processed_admin_meetings.json` - Admin accounts processed UUIDs

**Reporting & Tracking:**
- `zoom_sessions_sheet_id.txt` - Main sessions Google Sheets ID
- `attendance_sheet_id.txt` - Consolidated attendance spreadsheet ID
- `.last_system_version` - System version tracking for update detection

**Logging:**
- `logs/` directory with daily logs for all operations
- `logs/auto_recovery*.log` - Auto-recovery monitoring logs
- `logs/*_launchd*.log` - LaunchAgent execution logs
- Separate logs for personal vs admin processing

## Development Notes

- Uses FastAPI for webhook endpoints (optional web interface)
- Google Drive API with service account authentication
- Zoom Server-to-Server OAuth for API access
- WebVTT parsing for transcript processing
- Pandas for CSV/data manipulation
- Pydantic for data validation and serialization

## Common Tasks

**Adding New File Types:**
1. Update `FOLDER_STRUCTURE` in `config.py`
2. Add extraction logic in `zoom_client.py`
3. Update upload process in extraction scripts

**New Account Setup:**
1. Add credentials to `.env`
2. Update `get_oauth_token()` in `zoom_client.py`
3. Create new extraction script if needed

**Debugging Extraction Issues:**
1. Check logs in `logs/` directory
2. Verify OAuth tokens with `just test-auth`
3. Test individual account processing
4. Check Google Drive permissions and quotas