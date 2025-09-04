#!/bin/bash

# Auto-recovery monitor for LaunchAgents after macOS updates
# This script checks if LaunchAgents are still working and re-establishes them if needed

PROJECT_DIR="/Users/rajeshpanchanathan/Documents/genwise/projects/zoom-extraction-system"
LOG_DIR="$PROJECT_DIR/logs"
SYSTEM_VERSION_FILE="$PROJECT_DIR/.last_system_version"
RECOVERY_LOG="$LOG_DIR/auto_recovery.log"

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a "$RECOVERY_LOG"
}

# Function to get current macOS version
get_system_version() {
    sw_vers -productVersion
}

# Function to get system build version (more precise)
get_system_build() {
    sw_vers -buildVersion
}

# Function to check if LaunchAgents are properly loaded and enabled
check_launchagent_status() {
    local personal_loaded=$(launchctl list | grep -c "com.genwise.personal.zoom.extraction" 2>/dev/null || echo "0")
    local admin_loaded=$(launchctl list | grep -c "com.genwise.admin.zoom.extraction" 2>/dev/null || echo "0")
    
    # Check if services are enabled by looking at disabled list
    # If service is NOT in disabled list, it's enabled
    local personal_disabled=$(launchctl print-disabled "gui/$(id -u)" 2>/dev/null | grep -c "com.genwise.personal.zoom.extraction" || echo "0")
    local admin_disabled=$(launchctl print-disabled "gui/$(id -u)" 2>/dev/null | grep -c "com.genwise.admin.zoom.extraction" || echo "0")
    
    # Convert to enabled status (if not disabled, then enabled)
    local personal_enabled=$((personal_disabled == 0 ? 1 : 0))
    local admin_enabled=$((admin_disabled == 0 ? 1 : 0))
    
    log_message "Status check: Personal loaded=$personal_loaded enabled=$personal_enabled, Admin loaded=$admin_loaded enabled=$admin_enabled"
    
    # Return 0 (success) if both are loaded and enabled
    if [[ $personal_loaded -eq 1 && $admin_loaded -eq 1 && $personal_enabled -eq 1 && $admin_enabled -eq 1 ]]; then
        return 0
    else
        return 1
    fi
}

# Function to recover LaunchAgents
recover_launchagents() {
    log_message "🔧 Recovering LaunchAgents after system change..."
    
    # Run the persistent setup script
    cd "$PROJECT_DIR"
    if bash "./scripts/cron/setup_persistent_jobs.sh" >> "$RECOVERY_LOG" 2>&1; then
        log_message "✅ LaunchAgents successfully recovered"
        
        # Send notification if possible
        if command -v osascript >/dev/null 2>&1; then
            osascript -e 'display notification "Zoom extraction scheduling has been automatically restored after system update." with title "GenWise Auto-Recovery"' 2>/dev/null || true
        fi
        
        return 0
    else
        log_message "❌ Failed to recover LaunchAgents"
        return 1
    fi
}

# Function to send email notification (if configured)
send_email_notification() {
    local subject="$1"
    local message="$2"
    
    # Check if email is configured
    if [[ -n "${GMAIL_USERNAME:-}" && -n "${GMAIL_APP_PASSWORD:-}" ]]; then
        python3 -c "
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

try:
    sender = os.environ.get('GMAIL_USERNAME')
    password = os.environ.get('GMAIL_APP_PASSWORD')
    recipient = sender  # Send to self
    
    msg = MIMEMultipart()
    msg['From'] = sender
    msg['To'] = recipient
    msg['Subject'] = '$subject'
    
    msg.attach(MIMEText('$message', 'plain'))
    
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(sender, password)
    text = msg.as_string()
    server.sendmail(sender, recipient, text)
    server.quit()
    print('Email notification sent successfully')
except Exception as e:
    print(f'Failed to send email: {e}')
" 2>/dev/null || log_message "Email notification failed"
    fi
}

# Main monitoring logic
main() {
    log_message "🔍 Starting auto-recovery monitor check..."
    
    # Get current system version info
    current_version=$(get_system_version)
    current_build=$(get_system_build)
    current_info="${current_version}-${current_build}"
    
    # Check if we have a stored version
    if [[ -f "$SYSTEM_VERSION_FILE" ]]; then
        last_info=$(cat "$SYSTEM_VERSION_FILE")
        log_message "System version: Current=$current_info, Last=$last_info"
        
        # Check if system version changed (indicates update)
        if [[ "$current_info" != "$last_info" ]]; then
            log_message "🎯 System update detected! Old: $last_info, New: $current_info"
            
            # Always try to recover after system update
            if recover_launchagents; then
                echo "$current_info" > "$SYSTEM_VERSION_FILE"
                send_email_notification "Zoom Extraction Auto-Recovery Success" "System updated from $last_info to $current_info. LaunchAgents automatically restored."
            else
                send_email_notification "Zoom Extraction Auto-Recovery FAILED" "System updated from $last_info to $current_info. Failed to restore LaunchAgents. Manual intervention required."
                exit 1
            fi
        else
            # No system update, but check if LaunchAgents are still working
            if ! check_launchagent_status; then
                log_message "⚠️ LaunchAgents appear to be broken without system update"
                if recover_launchagents; then
                    send_email_notification "Zoom Extraction Auto-Recovery" "LaunchAgents were broken but have been automatically restored."
                else
                    send_email_notification "Zoom Extraction Auto-Recovery FAILED" "LaunchAgents are broken and automatic recovery failed. Manual intervention required."
                    exit 1
                fi
            else
                log_message "✅ LaunchAgents are working correctly"
            fi
        fi
    else
        # First run - store current version
        log_message "📝 First run - storing system version: $current_info"
        echo "$current_info" > "$SYSTEM_VERSION_FILE"
        
        # Check if LaunchAgents are set up, if not, set them up
        if ! check_launchagent_status; then
            log_message "🚀 LaunchAgents not found - setting up for first time"
            recover_launchagents
        fi
    fi
    
    log_message "✅ Auto-recovery monitor check completed"
}

# Ensure log directory exists
mkdir -p "$LOG_DIR"

# Load environment variables if available
if [[ -f "$PROJECT_DIR/.env" ]]; then
    source "$PROJECT_DIR/.env"
fi

# Run main function
main "$@"