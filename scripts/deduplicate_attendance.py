#!/usr/bin/env python3
"""
Deduplicate attendance entries in the consolidated spreadsheet.
Consolidates multiple join/leave entries per participant per session.
"""

import os
import sys
import pandas as pd
from datetime import datetime, timedelta
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

def consolidate_participant_sessions(df):
    """
    Consolidate multiple entries for same participant in same session.
    Combines multiple join/leave times into total duration.
    """
    print("Consolidating participant sessions...")

    # Group by meeting UUID and participant name
    consolidated = []

    # Get unique combinations of meeting and participant
    meeting_participant_groups = df.groupby(['Meeting UUID', 'Participant Name'])

    for (meeting_uuid, participant_name), group in meeting_participant_groups:
        # Skip if participant name is empty
        if not participant_name or pd.isna(participant_name):
            continue

        # Get the first row as base (for meeting metadata)
        base_row = group.iloc[0].to_dict()

        # Calculate total duration across all join/leave sessions
        total_duration = 0
        earliest_join = None
        latest_leave = None

        for _, row in group.iterrows():
            # Track earliest join and latest leave
            join_time = row.get('Join Time', '')
            leave_time = row.get('Leave Time', '')

            if join_time and (not earliest_join or join_time < earliest_join):
                earliest_join = join_time
            if leave_time and (not latest_leave or leave_time > latest_leave):
                latest_leave = leave_time

            # Sum up duration if available
            duration = row.get('Participant Duration (seconds)', 0)
            if duration and str(duration).isdigit():
                total_duration += int(duration)

        # Update the base row with consolidated data
        base_row['Join Time'] = earliest_join or ''
        base_row['Leave Time'] = latest_leave or ''
        base_row['Participant Duration (seconds)'] = str(total_duration) if total_duration > 0 else ''
        base_row['Consolidated'] = 'Yes'  # Mark as consolidated

        consolidated.append(base_row)

    return pd.DataFrame(consolidated)

def main():
    # Setup Google Sheets API
    creds = service_account.Credentials.from_service_account_file(
        config.GOOGLE_CREDENTIALS_FILE,
        scopes=['https://www.googleapis.com/auth/spreadsheets']
    )
    service = build('sheets', 'v4', credentials=creds)

    # Read attendance data
    sheet_id = '1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8'

    print("Reading current attendance data...")
    result = service.spreadsheets().values().get(
        spreadsheetId=sheet_id,
        range='Sheet1'
    ).execute()

    values = result.get('values', [])
    if not values:
        print('No data found')
        return

    # Convert to DataFrame
    df = pd.DataFrame(values[1:], columns=values[0] if values else [])
    original_count = len(df)
    print(f"Original row count: {original_count}")

    # Find duplicates
    duplicates = df[df.duplicated(subset=['Meeting UUID', 'Participant Name'], keep=False)]
    duplicate_count = len(duplicates)
    unique_duplicate_combos = duplicates.groupby(['Meeting UUID', 'Participant Name']).size()

    print(f"\nFound {duplicate_count} duplicate entries")
    print(f"Unique meeting-participant combinations with duplicates: {len(unique_duplicate_combos)}")

    # Consolidate duplicates
    consolidated_df = consolidate_participant_sessions(df)
    new_count = len(consolidated_df)

    print(f"\nAfter consolidation:")
    print(f"  - New row count: {new_count}")
    print(f"  - Rows removed: {original_count - new_count}")
    print(f"  - Reduction: {((original_count - new_count) / original_count * 100):.1f}%")

    # Prepare data for writing back
    # Sort by meeting date and participant name
    if 'Meeting Date' in consolidated_df.columns:
        consolidated_df = consolidated_df.sort_values(['Meeting Date', 'Meeting Topic', 'Participant Name'])

    # Convert DataFrame back to list format for Sheets API
    headers = consolidated_df.columns.tolist()
    values = [headers] + consolidated_df.values.tolist()

    # Ask for confirmation before writing
    response = input("\nDo you want to update the spreadsheet with deduplicated data? (yes/no): ")
    if response.lower() == 'yes':
        # Clear existing data and write new
        print("Updating spreadsheet...")

        # Clear the sheet first
        service.spreadsheets().values().clear(
            spreadsheetId=sheet_id,
            range='Sheet1'
        ).execute()

        # Write the consolidated data
        body = {'values': values}
        result = service.spreadsheets().values().update(
            spreadsheetId=sheet_id,
            range='Sheet1!A1',
            valueInputOption='RAW',
            body=body
        ).execute()

        print(f"✅ Successfully updated {result.get('updatedCells')} cells")
        print(f"✅ Deduplication complete! Reduced from {original_count} to {new_count} rows")

        # Also create a backup sheet with original data
        print("\nCreating backup of original data...")
        backup_sheet_name = f"Backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Add new sheet for backup
        requests = [{
            'addSheet': {
                'properties': {
                    'title': backup_sheet_name
                }
            }
        }]

        service.spreadsheets().batchUpdate(
            spreadsheetId=sheet_id,
            body={'requests': requests}
        ).execute()

        # Write original data to backup
        original_values = [values[0]] + df.values.tolist()
        service.spreadsheets().values().update(
            spreadsheetId=sheet_id,
            range=f'{backup_sheet_name}!A1',
            valueInputOption='RAW',
            body={'values': original_values}
        ).execute()

        print(f"✅ Backup created in sheet: {backup_sheet_name}")
    else:
        print("Deduplication cancelled. No changes made.")

if __name__ == "__main__":
    main()