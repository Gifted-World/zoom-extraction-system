#!/usr/bin/env python3
"""Quick script to check for duplicates in consolidated attendance sheet."""

import os
import sys
import pandas as pd
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

# Setup Google Sheets API
creds = service_account.Credentials.from_service_account_file(
    config.GOOGLE_CREDENTIALS_FILE,
    scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
)
service = build('sheets', 'v4', credentials=creds)

# Read attendance data
sheet_id = '1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8'
result = service.spreadsheets().values().get(
    spreadsheetId=sheet_id,
    range='Sheet1'  # Just the sheet name, no range
).execute()

values = result.get('values', [])
if not values:
    print('No data found')
else:
    df = pd.DataFrame(values[1:], columns=values[0] if values else [])

    print(f"Total rows in sheet: {len(df)}")
    print(f"Columns: {df.columns.tolist()[:5]}...")  # Show first 5 columns

    # Check for duplicates based on UUID if column exists
    uuid_col = 'Meeting UUID' if 'Meeting UUID' in df.columns else 'Session UUID'
    name_col = 'Meeting Topic' if 'Meeting Topic' in df.columns else 'Session Name'

    if uuid_col in df.columns:
        unique_sessions = df[uuid_col].nunique()
        total_sessions = len(df[uuid_col])
        duplicates = df[df.duplicated(subset=[uuid_col, 'Participant Name'], keep=False)]

        if not duplicates.empty:
            print(f'\n⚠️ DUPLICATES FOUND:')
            print(f'  - {len(duplicates)} duplicate participant entries')
            duplicate_combos = duplicates.groupby([uuid_col, 'Participant Name']).size()
            for (uuid, name), count in duplicate_combos.items():
                if count > 1:
                    print(f'  - {name} appears {count} times in session {uuid[:20]}...')
        else:
            print(f'\n✅ No duplicate participant entries (checked {unique_sessions} unique sessions)')

    # M3 specific analysis
    if name_col in df.columns:
        m3_mask = df[name_col].str.contains('M3|Misconception|Teacher.*Hour', case=False, na=False)
        m3_sessions = df[m3_mask]
        print(f'\n📊 M3 Session Analysis:')
        print(f'  - Total M3 participant rows: {len(m3_sessions)}')
        if uuid_col in df.columns:
            unique_m3 = m3_sessions[uuid_col].nunique()
            print(f'  - Unique M3 sessions: {unique_m3}')

        # Show M3 session names
        if not m3_sessions.empty:
            print(f'\n  M3 Sessions found:')
            for name in m3_sessions[name_col].unique()[:10]:  # Show first 10
                print(f'    - {name}')