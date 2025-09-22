#!/usr/bin/env python3
"""
Consolidated daily extraction wrapper that runs both Personal and Admin extractions
and sends a single consolidated email report.
"""

from dotenv import load_dotenv
load_dotenv()

import os
import sys
import time
import subprocess
from datetime import datetime
from typing import Dict

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from consolidated_email_notifier import send_consolidated_report

def run_extraction(account_type: str) -> Dict:
    """Run extraction for specified account type and return results."""

    results = {
        "sessions_processed": 0,
        "files_downloaded": 0,
        "execution_time": 0,
        "errors": []
    }

    print(f"\n{'='*60}")
    print(f"Running {account_type.upper()} extraction...")
    print(f"{'='*60}")

    # Determine which script to run
    if account_type == "personal":
        script_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "extract_personal_videos.py"
        )
    else:
        script_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "extract_admin_videos.py"
        )

    if not os.path.exists(script_path):
        error_msg = f"Script not found: {script_path}"
        print(f"Error: {error_msg}")
        results["errors"].append(error_msg)
        return results

    # Run the extraction
    start_time = time.time()

    try:
        # Run the extraction script
        result = subprocess.run(
            [f"/Users/rajeshpanchanathan/miniforge3/bin/python", script_path],
            capture_output=True,
            text=True,
            timeout=1800  # 30 minute timeout
        )

        execution_time = time.time() - start_time
        results["execution_time"] = execution_time

        # Parse output to get stats
        output = result.stdout + result.stderr

        # Try to extract session count
        if "Successfully processed" in output:
            count = output.count("Successfully processed")
            results["sessions_processed"] = count

        # Try to extract file count
        if "Files:" in output:
            # Count files mentioned after "Files:"
            import re
            file_matches = re.findall(r'Files: ([^\\n]+)', output)
            for match in file_matches:
                files = match.split(', ')
                results["files_downloaded"] += len(files)
        elif "Recording file" in output:
            # Alternative: count recording file mentions
            results["files_downloaded"] = output.count("Successfully processed")

        # Check for errors
        if result.returncode != 0:
            results["errors"].append(f"Script exited with code {result.returncode}")

        if "Error" in output or "error" in output:
            # Extract error messages
            for line in output.split('\n'):
                if 'error' in line.lower() and line.strip():
                    results["errors"].append(line.strip()[:200])  # Limit error length

        print(f"\n{account_type.upper()} Extraction completed:")
        print(f"  Sessions: {results['sessions_processed']}")
        print(f"  Files: {results['files_downloaded']}")
        print(f"  Errors: {len(results['errors'])}")
        print(f"  Time: {execution_time:.2f} seconds")

    except subprocess.TimeoutExpired:
        results["errors"].append("Extraction timed out after 30 minutes")
        results["execution_time"] = 1800
    except Exception as e:
        results["errors"].append(str(e)[:200])
        results["execution_time"] = time.time() - start_time

    return results

def regenerate_dashboard():
    """Regenerate the HTML dashboard after extraction."""
    print("\nRegenerating dashboard...")

    dashboard_script = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "dashboard",
        "create_accurate_dashboard.py"
    )

    if os.path.exists(dashboard_script):
        try:
            subprocess.run(
                [sys.executable, dashboard_script],
                capture_output=True,
                text=True,
                timeout=60
            )
            print("Dashboard regenerated successfully")
        except Exception as e:
            print(f"Failed to regenerate dashboard: {e}")
    else:
        print(f"Dashboard script not found: {dashboard_script}")

def update_wordpress_dashboard():
    """Update WordPress dashboard with latest data."""
    print("\nUpdating WordPress dashboard...")

    wordpress_script = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "wordpress_curl_solution.py"
    )

    if os.path.exists(wordpress_script):
        try:
            result = subprocess.run(
                [sys.executable, wordpress_script],
                capture_output=True,
                text=True,
                timeout=120
            )
            if result.returncode == 0:
                print("WordPress dashboard updated successfully")
                print("🔗 Live at: https://genwise.in/m3-sep2025-dashboard/")
            else:
                print(f"WordPress update failed: {result.stderr}")
        except Exception as e:
            print(f"Failed to update WordPress dashboard: {e}")
    else:
        print(f"WordPress script not found: {wordpress_script}")

def main():
    """Main execution function."""

    print(f"\n{'#'*60}")
    print(f"# Zoom Consolidated Daily Extraction")
    print(f"# Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}")
    print(f"{'#'*60}")

    # Run Personal extraction
    personal_results = run_extraction("personal")

    # Run Admin extraction
    admin_results = run_extraction("admin")

    # Regenerate dashboard
    regenerate_dashboard()

    # Update WordPress dashboard
    update_wordpress_dashboard()

    # Send consolidated email report
    print("\n" + "="*60)
    print("Sending consolidated email report...")
    print("="*60)

    email_sent = send_consolidated_report(
        personal_results=personal_results,
        admin_results=admin_results,
        recipient="rajesh@genwise.in"
    )

    if email_sent:
        print("✅ Consolidated email report sent successfully!")
    else:
        print("❌ Failed to send consolidated email report")

    # Print final summary
    print("\n" + "#"*60)
    print("# EXTRACTION COMPLETE")
    print("#" + "-"*58 + "#")
    print(f"# Personal: {personal_results['sessions_processed']} sessions, {personal_results['files_downloaded']} files")
    print(f"# Admin:    {admin_results['sessions_processed']} sessions, {admin_results['files_downloaded']} files")
    print(f"# Total:    {personal_results['sessions_processed'] + admin_results['sessions_processed']} sessions, {personal_results['files_downloaded'] + admin_results['files_downloaded']} files")
    print(f"# Email:    {'Sent' if email_sent else 'Failed'}")
    print("#" + "="*58 + "#")

    return 0 if not (personal_results["errors"] or admin_results["errors"]) else 1

if __name__ == "__main__":
    sys.exit(main())