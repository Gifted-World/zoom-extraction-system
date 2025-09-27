#!/usr/bin/env python
import os
import sys
import glob
import datetime
import argparse
import subprocess
from pathlib import Path

def get_last_run_date(account_type):
    """Find the date of the last successful run based on marker files."""
    marker_pattern = f"logs/.{account_type}_run_*"
    marker_files = glob.glob(marker_pattern)
    
    if not marker_files:
        print(f"No previous run markers found for {account_type} account.")
        # Default to 7 days ago if no marker is found
        return (datetime.datetime.now() - datetime.datetime.timedelta(days=7)).strftime('%Y-%m-%d')
    
    # Sort files to get the latest one
    latest_file = sorted(marker_files)[-1]
    # Extract date from filename (.account_run_YYYYMMDD)
    date_str = latest_file.split('_')[-1]
    
    try:
        # Convert YYYYMMDD to YYYY-MM-DD
        year = date_str[0:4]
        month = date_str[4:6]
        day = date_str[6:8]
        return f"{year}-{month}-{day}"
    except (IndexError, ValueError):
        print(f"Error parsing date from {latest_file}, defaulting to 7 days ago.")
        return (datetime.datetime.now() - datetime.datetime.timedelta(days=7)).strftime('%Y-%m-%d')

def main():
    parser = argparse.ArgumentParser(description="Catch up extraction from last successful run")
    parser.add_argument("--account", choices=["personal", "admin", "both"], default="both", 
                      help="Which account to catch up (personal, admin, or both)")
    parser.add_argument("--dry-run", action="store_true", help="Show date range without running extraction")
    parser.add_argument("--skip-videos", action="store_true", help="Skip video downloads (faster)")
    args = parser.parse_args()
    
    today = datetime.datetime.now().strftime('%Y-%m-%d')
    
    if args.account in ["personal", "both"]:
        personal_last_run = get_last_run_date("personal")
        print(f"Personal account - Last run: {personal_last_run}, Now: {today}")
        
        if not args.dry_run:
            cmd = [
                "python", "scripts/extract_personal_videos.py",
                "--start-date", personal_last_run,
                "--end-date", today
            ]
            if args.skip_videos:
                cmd.append("--skip-videos")
            
            print(f"Running: {' '.join(cmd)}")
            subprocess.run(cmd)
    
    if args.account in ["admin", "both"]:
        admin_last_run = get_last_run_date("admin")
        print(f"Admin account - Last run: {admin_last_run}, Now: {today}")
        
        if not args.dry_run:
            cmd = [
                "python", "scripts/extract_admin_videos.py",
                "--start-date", admin_last_run,
                "--end-date", today
            ]
            if args.skip_videos:
                cmd.append("--skip-videos")
            
            print(f"Running: {' '.join(cmd)}")
            subprocess.run(cmd)

if __name__ == "__main__":
    main()







