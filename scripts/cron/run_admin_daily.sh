#!/bin/bash

# Daily admin extraction wrapper script
# This script calculates the date range dynamically

PROJECT_DIR="/Users/rajeshpanchanathan/Documents/genwise/projects/zoom-extraction-system"
cd "$PROJECT_DIR"

# Calculate yesterday's date and today's date
YESTERDAY=$(date -v-1d +%Y-%m-%d)
TODAY=$(date +%Y-%m-%d)
LOG_FILE="logs/admin_daily_download_$(date +%Y%m%d).log"

# Load environment variables from .env file
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
else
    echo "Error: .env file not found!"
    exit 1
fi

# Verify required environment variables
if [ -z "$ZOOM_CLIENT_ID" ] || [ -z "$ZOOM_CLIENT_SECRET" ] || [ -z "$ZOOM_ACCOUNT_ID" ]; then
    echo "Error: Required Zoom environment variables not set!"
    exit 1
fi

source /Users/rajeshpanchanathan/miniforge3/etc/profile.d/conda.sh
conda activate base

echo "Starting admin daily extraction for $YESTERDAY to $TODAY at $(date)"
python scripts/extract_admin_videos.py --start-date "$YESTERDAY" --end-date "$TODAY" > "$LOG_FILE" 2>&1
EXTRACTION_EXIT_CODE=$?

echo "Admin daily extraction completed at $(date)"

# Send email notification if configured
if [ -n "$GMAIL_USERNAME" ] && [ -n "$GMAIL_APP_PASSWORD" ] && [ -n "$ZOOM_REPORT_ID" ]; then
    echo "Sending email notification for admin extraction..."
    REPORT_URL="https://docs.google.com/spreadsheets/d/$ZOOM_REPORT_ID/edit"
    python scripts/send_notification_email.py \
        --report-url "$REPORT_URL" \
        --log-level INFO \
        >> "$LOG_FILE" 2>&1
    echo "Email notification sent for admin extraction"
fi


