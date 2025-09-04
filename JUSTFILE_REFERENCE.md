# Justfile Reference

This document provides a comprehensive reference for all available `just` commands in the Zoom Extraction System.

## Quick Reference

| Command | Description |
|---------|-------------|
| `just git-status` | Show git repository status |
| `just git-add` | Stage all changes for commit |
| `just git-commit "message"` | Commit staged changes with message |
| `just git-push` | Push commits to main branch |
| `just git-pull` | Pull latest changes from main branch |
| `just daily-extraction` | Run the main daily extraction process for all accounts |
| `just run-personal` | Extract from personal Zoom account only |
| `just run-admin` | Extract from admin/primary Zoom accounts only |
| `just catch-up` | Run catch-up extraction for all accounts (missed recordings) |
| `just catch-up-personal` | Catch-up extraction for personal account only |
| `just catch-up-admin` | Catch-up extraction for admin accounts only |
| `just verify-sync` | Verify Google Drive synchronization is working |
| `just check-storage` | Check personal account storage status |
| `just update-attendance` | Update consolidated attendance spreadsheet |
| `just setup-cron` | Set up automated scheduling via LaunchAgent (basic) |
| `just setup-persistent` | Set up scheduling that survives restarts/power outages |
| `just setup-auto-recovery` | Set up automatic recovery after macOS updates |
| `just setup-complete` | **Complete automated setup (recommended)** |
| `just start-scheduler` | Start the daily scheduler manually |
| `just stop-scheduler` | Stop the daily scheduler |
| `just test-auth` | Test personal account authentication |
| `just test-admin` | Test primary account authentication |
| `just clean-logs` | Remove log files to free up space |
| `just clean-temp` | Clean temporary files |

## Detailed Command Descriptions

### Git Operations

#### `just git-status`
Shows the current status of the git repository, including modified files, staged changes, and untracked files.

#### `just git-add`
Stages all modified and new files for the next commit. Equivalent to `git add .`

#### `just git-commit "Your commit message"`
Creates a commit with the provided message. All staged changes will be included.

**Example:**
```bash
just git-commit "Add attendance tracking feature"
```

#### `just git-push`
Pushes committed changes to the `main` branch on the remote repository.

#### `just git-pull`
Pulls the latest changes from the remote `main` branch.

### Daily Operations

#### `just daily-extraction`
**Primary command for production use.** Runs the complete daily extraction process:
- Processes both personal and admin accounts
- Extracts transcripts, AI summaries, attendee data
- Updates Google Drive with organized files
- Updates both session and attendance spreadsheets
- Runs via the daily scheduler script

#### `just run-personal`
Processes only the personal Zoom account. Useful for:
- Testing personal account setup
- Processing personal recordings separately
- Debugging personal account issues

#### `just run-admin`
Processes only the admin/primary Zoom accounts (3 users). Useful for:
- Testing admin account setup  
- Processing primary recordings separately
- Debugging admin account issues

#### `just catch-up`
Runs catch-up extraction for **all accounts**. This processes recordings that may have been missed due to:
- System downtime
- Network issues
- Failed previous runs
- Manual intervention needed

#### `just catch-up-personal`
Catch-up extraction for personal account only.

#### `just catch-up-admin`
Catch-up extraction for admin accounts only.

### Testing & Verification

#### `just test-auth`
Tests authentication for the personal Zoom account:
- Verifies OAuth token generation
- Tests API connectivity
- Confirms account access

#### `just test-admin`
Tests authentication for primary Zoom accounts:
- Verifies OAuth token generation for admin accounts
- Tests API connectivity
- Confirms multi-user account access

#### `just verify-sync`
Verifies Google Drive synchronization:
- Tests Drive API connectivity
- Confirms folder access
- Validates file upload permissions

#### `just check-storage`
Checks personal account storage status and quotas.

#### `just update-attendance`
Manually updates the consolidated attendance spreadsheet:
- Scans all session folders for attendee data
- Filters out waiting room participants
- Updates spreadsheet with new attendance records
- **Note**: This also runs automatically during daily extraction

### Scheduling & Automation

#### `just setup-cron` (Basic)
Sets up basic LaunchAgent scheduling:
- Creates LaunchAgent plist files
- Schedules daily runs (Personal: 1 AM, Admin: 3 AM)
- **Limitation**: May not survive system restarts reliably

#### `just setup-persistent` (Recommended)
Sets up persistent scheduling that survives:
- System restarts and power outages
- User logouts (with auto-login enabled)
- LaunchAgent service restarts

#### `just setup-auto-recovery` (Advanced)
Sets up automatic recovery monitoring:
- Detects macOS system updates
- Automatically restores LaunchAgents after updates
- Monitors job health and fixes broken scheduling
- Runs hourly health checks
- Sends email notifications (if configured)

#### `just setup-complete` (⭐ **RECOMMENDED**)
**One-command complete setup** that runs both:
- `setup-persistent`: For restart-resistant scheduling
- `setup-auto-recovery`: For automatic system update recovery

**This is the recommended command for production setup.**

#### `just start-scheduler`
Manually starts the daily scheduler in the background.

#### `just stop-scheduler`  
Stops any running daily scheduler processes.

### Maintenance

#### `just clean-logs`
Removes log files to free up disk space:
- Deletes files in `logs/` directory
- Removes LaunchAgent logs
- Cleans up old extraction logs

#### `just clean-temp`
Cleans temporary files:
- Removes temporary downloads
- Cleans up processing artifacts
- Frees up disk space

## Typical Usage Patterns

### First Time Setup
```bash
# 1. Install and configure
pip install -r requirements.txt
cp .env.example .env  # Edit with your credentials

# 2. Test authentication
just test-auth
just test-admin

# 3. Set up complete automation
just setup-complete

# 4. Verify everything works
just daily-extraction
```

### Development/Testing
```bash
# Test individual accounts
just run-personal
just run-admin

# Check system status
just verify-sync
just check-storage

# Update attendance manually
just update-attendance
```

### Maintenance
```bash
# Clean up old files
just clean-logs
just clean-temp

# Process missed recordings  
just catch-up

# Check git status and commit changes
just git-status
just git-add
just git-commit "Your message"
just git-push
```

### Troubleshooting
```bash
# Test authentication if extraction fails
just test-auth
just test-admin

# Verify Google Drive connectivity
just verify-sync

# Re-setup automation if jobs stop working
just setup-complete
```

## System Monitoring

After running `just setup-complete`, you can monitor the system with:

```bash
# Check LaunchAgent status
launchctl list | grep genwise

# View recent logs
tail -f logs/auto_recovery.log
tail -f logs/personal_launchd.log  
tail -f logs/admin_launchd.log

# Check system version tracking
cat .last_system_version
```

## Notes

- **Recommended Setup**: Always use `just setup-complete` for production
- **Daily Operations**: The system runs automatically after setup - no manual intervention needed
- **Logs**: All operations are logged in the `logs/` directory
- **Persistence**: Setup commands only need to be run once; the system maintains itself afterward
- **Recovery**: The auto-recovery system handles macOS updates and system issues automatically