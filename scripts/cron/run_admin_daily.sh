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

# Skip admin extraction - consolidated script in personal run handles both accounts
echo "Admin extraction skipped - handled by consolidated script in personal run" > "$LOG_FILE" 2>&1
EXTRACTION_EXIT_CODE=0

echo "Admin daily extraction (skipped - handled by consolidated script) completed at $(date)"

# Both personal and admin are now processed by the consolidated script at 1 AM
# This ensures M3 detection and consolidated email notifications work properly


