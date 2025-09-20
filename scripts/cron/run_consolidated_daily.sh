#!/bin/bash

# Consolidated daily extraction wrapper script
# Runs both Personal and Admin extractions and sends a single email

PROJECT_DIR="/Users/rajeshpanchanathan/Documents/genwise/projects/zoom-extraction-system"
cd "$PROJECT_DIR"

# Calculate yesterday's date and today's date
YESTERDAY=$(date -v-1d +%Y-%m-%d)
TODAY=$(date +%Y-%m-%d)
LOG_FILE="logs/consolidated_daily_download_$(date +%Y%m%d).log"

# Load environment variables from .env file
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
else
    echo "Error: .env file not found!"
    exit 1
fi

# Verify required environment variables
if [ -z "$ZOOM_CLIENT_ID" ] || [ -z "$ZOOM_CLIENT_SECRET" ] || [ -z "$ZOOM_ACCOUNT_ID" ]; then
    echo "Error: Required admin Zoom environment variables not set!"
    exit 1
fi

if [ -z "$PERSONAL_ZOOM_CLIENT_ID" ] || [ -z "$PERSONAL_ZOOM_CLIENT_SECRET" ] || [ -z "$PERSONAL_ZOOM_ACCOUNT_ID" ]; then
    echo "Error: Required personal Zoom environment variables not set!"
    exit 1
fi

source /Users/rajeshpanchanathan/miniforge3/etc/profile.d/conda.sh
conda activate base

echo "Starting consolidated daily extraction for $YESTERDAY to $TODAY at $(date)"

# Run consolidated extraction (both Personal and Admin with single email)
python scripts/daily_extraction_consolidated.py > "$LOG_FILE" 2>&1
EXTRACTION_EXIT_CODE=$?

echo "Consolidated daily extraction completed at $(date) with exit code $EXTRACTION_EXIT_CODE"

exit $EXTRACTION_EXIT_CODE