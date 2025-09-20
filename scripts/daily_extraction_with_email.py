#!/usr/bin/env python3
"""
Daily extraction wrapper with email notifications.
Runs the extraction and sends detailed email reports.
"""

import os
import sys
import asyncio
import time
import subprocess
from datetime import datetime
from typing import List

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from email_notifier import send_extraction_report

async def run_extraction_with_notifications(account_type: str = "all"):
    """Run extraction and send email notification."""

    start_time = time.time()
    errors = []
    sessions_processed = 0
    files_downloaded = []

    try:
        # Determine which script to run based on account type
        if account_type == "personal":
            script_name = "extract_personal_videos.py"
        elif account_type == "admin":
            script_name = "extract_admin_videos.py"
        else:
            script_name = "simple_daily_extraction.py"

        script_path = os.path.join(os.path.dirname(__file__), script_name)

        print(f"Running extraction for {account_type} account...")
        print(f"Script: {script_path}")

        # Run the extraction script
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True,
            text=True,
            timeout=3600  # 1 hour timeout
        )

        # Parse output for metrics
        output_lines = result.stdout.split('\n')
        for line in output_lines:
            if "Found" in line and "recordings" in line:
                # Extract number of recordings
                try:
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if part.isdigit() and i+1 < len(parts) and "recording" in parts[i+1]:
                            sessions_processed += int(part)
                except:
                    pass
            elif "Successfully processed" in line:
                # Track successful processing
                files_downloaded.append(line.strip())
            elif "Error" in line or "ERROR" in line:
                errors.append(line.strip())

        # Check for script errors
        if result.returncode != 0:
            errors.append(f"Script exited with code {result.returncode}")
            if result.stderr:
                errors.extend(result.stderr.split('\n')[:5])  # First 5 error lines

        print(f"Extraction completed. Sessions: {sessions_processed}, Errors: {len(errors)}")

        # Regenerate dashboard
        print("Regenerating dashboard...")
        try:
            dashboard_script = os.path.join(os.path.dirname(__file__), "generate_drive_content_dashboard.py")
            if os.path.exists(dashboard_script):
                subprocess.run(
                    [sys.executable, dashboard_script],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                print("Dashboard regenerated successfully")
            else:
                errors.append("Dashboard script not found")
        except Exception as e:
            errors.append(f"Failed to regenerate dashboard: {str(e)}")

    except subprocess.TimeoutExpired:
        errors.append("Extraction script timed out after 1 hour")
    except Exception as e:
        errors.append(f"Extraction failed: {str(e)}")

    execution_time = time.time() - start_time

    # Send email report
    print("Sending email report to rajesh@genwise.in...")
    try:
        success = send_extraction_report(
            account_type=account_type,
            sessions_processed=sessions_processed,
            files_downloaded=files_downloaded,
            errors=errors,
            execution_time=execution_time,
            recipient="rajesh@genwise.in"
        )

        if success:
            print("Email report sent successfully!")
        else:
            print("Failed to send email report")

    except Exception as e:
        print(f"Email error: {e}")

    return {
        "sessions": sessions_processed,
        "files": len(files_downloaded),
        "errors": len(errors),
        "time": execution_time
    }

async def main():
    """Main function."""
    import argparse

    parser = argparse.ArgumentParser(description="Run daily extraction with email notifications")
    parser.add_argument("--account", choices=["all", "personal", "admin"], default="all",
                        help="Which account to process")
    args = parser.parse_args()

    result = await run_extraction_with_notifications(args.account)

    print(f"\nSummary:")
    print(f"  Sessions processed: {result['sessions']}")
    print(f"  Files downloaded: {result['files']}")
    print(f"  Errors encountered: {result['errors']}")
    print(f"  Execution time: {result['time']:.2f} seconds")

if __name__ == "__main__":
    asyncio.run(main())