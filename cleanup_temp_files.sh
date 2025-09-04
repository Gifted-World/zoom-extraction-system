#!/bin/bash

# Cleanup script for temporary and test files
# Run this before committing to clean up the project

PROJECT_DIR="/Users/rajeshpanchanathan/Documents/genwise/projects/zoom-extraction-system"
cd "$PROJECT_DIR"

echo "🧹 Cleaning up temporary and test files..."

# Remove temporary attendee JSON files (these were for testing backfill)
echo "Removing temporary attendee JSON files..."
rm -f attendees_*.json

# Remove temporary backfill scripts (keep the main one in scripts/)
echo "Removing temporary backfill scripts..."
rm -f backfill_*.py
rm -f complete_attendee_backfill.py
rm -f upload_attendees_to_drive.py
rm -f backfill_all_attendees.py

# Remove temporary test scripts
echo "Removing temporary test scripts..."
rm -f test_*.py
rm -f manual_attendee_test.py
rm -f simple_attendee_test.py
rm -f find_sessions.py
rm -f debug_folders.py

# Remove other temporary files
echo "Removing other temporary files..."
rm -f setup.py
rm -f attendee_sample.json

# Clean up any __pycache__ directories
echo "Removing Python cache files..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true

# Clean up any .DS_Store files
echo "Removing macOS .DS_Store files..."
find . -name ".DS_Store" -delete 2>/dev/null || true

# Clean up empty directories in temp areas
echo "Cleaning up empty directories..."
find scripts/temp -type d -empty -delete 2>/dev/null || true

echo "✅ Cleanup completed!"
echo ""
echo "Files kept:"
echo "  - Core application files (app/, scripts/)"
echo "  - Configuration files (config.py, .env, requirements.txt)" 
echo "  - Documentation (*.md files)"
echo "  - Project management (justfile, .gitignore)"
echo "  - Processing state (processed_*.json)"
echo "  - Sheet IDs (*_sheet_id.txt)"
echo ""
echo "Ready for commit!"