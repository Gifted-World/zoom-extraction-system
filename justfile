# Zoom Extraction System - Just Commands
# Run with: just <command-name>

# Git operations
git-status:
    git status

git-add:
    git add .

git-commit message:
    git commit -m "{{message}}"

git-push:
    git push origin main

git-pull:
    git pull origin main

# Dashboard
create-dashboard:
    @echo "Creating auto-generated course dashboard..."
    python scripts/dashboard/generate_course_tabs.py

update-dashboard:
    @echo "Updating dashboard with latest attendance data..."
    python scripts/dashboard/create_accurate_dashboard.py

# WordPress Automation
publish-wordpress:
    @echo "Publishing M3 dashboard to WordPress automatically..."
    python scripts/wordpress_curl_solution.py

update-wordpress-ready:
    @echo "Preparing WordPress dashboard for easy upload..."
    python scripts/wordpress_dashboard_helper.py

prepare-wordpress:
    @echo "Generating WordPress-ready dashboard with upload instructions..."
    python scripts/wordpress_dashboard_helper.py

# M3 Sep 2025 Automation
send-mentor-emails program:
    @echo "Sending attendance report to {{program}} mentor..."
    python scripts/automation/mentor_notification_system.py --send --program "{{program}}"

send-all-mentor-emails:
    @echo "Sending attendance reports to all mentors..."
    python scripts/automation/mentor_notification_system.py --send-all

generate-school-reports session:
    @echo "Generating school-wise reports for session {{session}}..."
    python scripts/automation/mentor_notification_system.py --school-report --session {{session}}

test-notification-system:
    @echo "Testing M3 notification system..."
    python scripts/automation/mentor_notification_system.py

# Daily operations
daily-extraction:
    ./scripts/cron/daily_scheduler.sh

run-personal:
    python scripts/extract_personal_videos.py

run-admin:
    python scripts/extract_admin_videos.py

catch-up:
    python scripts/catch_up_extraction.py

catch-up-personal:
    python scripts/catch_up_extraction.py --account personal

catch-up-admin:
    python scripts/catch_up_extraction.py --account admin

# Verification and monitoring
verify-sync:
    python scripts/verify_drive_sync.py

check-storage:
    python scripts/check_personal_storage.py

update-attendance:
    python scripts/create_attendance_spreadsheet.py

# Cron and scheduling
setup-cron:
    ./scripts/cron/setup_launchd_jobs.sh

setup-persistent:
    ./scripts/cron/setup_persistent_jobs.sh

setup-auto-recovery:
    ./scripts/cron/setup_auto_recovery.sh

setup-complete:
    @echo "🚀 Setting up COMPLETE automated Zoom extraction system..."
    ./scripts/cron/setup_persistent_jobs.sh
    ./scripts/cron/setup_auto_recovery.sh
    @echo "✅ Complete setup finished! System is now fully automated and resilient."

start-scheduler:
    nohup ./scripts/cron/daily_scheduler.sh > /dev/null 2>&1 &

stop-scheduler:
    pkill -f daily_scheduler

# Testing
test-auth:
    python scripts/test_zoom_auth.py --account personal

test-admin:
    python scripts/test_zoom_auth.py --account primary

# Cleanup
clean-logs:
    rm -f logs/*.log logs/.run_*

clean-temp:
    rm -rf scripts/temp/*

# Help
default:
    @echo "Available commands:"
    @echo "  git-status, git-add, git-commit <message>, git-push, git-pull"
    @echo "  daily-extraction, run-personal, run-admin, catch-up, catch-up-personal, catch-up-admin"
    @echo "  verify-sync, check-storage, update-attendance"
    @echo "  setup-cron, setup-persistent, setup-auto-recovery, setup-complete"
    @echo "  start-scheduler, stop-scheduler"
    @echo "  test-auth, test-admin"
    @echo "  clean-logs, clean-temp"
    @echo ""
    @echo "Example: just git-commit 'Update extraction logic'"



