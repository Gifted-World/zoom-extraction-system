#!/usr/bin/env python3
"""
Read REAL data from Registration and Attendance sheets.
No made-up numbers - only actual data from the sheets.
"""

import os
import sys
import json
import logging
from datetime import datetime
from googleapiclient.discovery import build
from google.oauth2 import service_account

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RealDataReader:
    def __init__(self):
        """Initialize with Google Sheets API."""
        creds = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
        )
        self.sheets_service = build('sheets', 'v4', credentials=creds)

        # Sheet IDs
        self.attendance_sheet_id = "1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8"
        self.registration_sheet_id = "1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA"

    def get_all_registration_data(self):
        """Read ALL tabs from the Registration sheet."""
        try:
            # First, get all sheet metadata to find tab names
            sheet_metadata = self.sheets_service.spreadsheets().get(
                spreadsheetId=self.registration_sheet_id
            ).execute()

            sheets = sheet_metadata.get('sheets', [])

            print("\n📋 REGISTRATION SHEET TABS:")
            print("=" * 60)

            all_registration_data = {}

            for sheet in sheets:
                tab_name = sheet['properties']['title']
                sheet_id = sheet['properties']['sheetId']

                print(f"\n📌 Tab: {tab_name} (ID: {sheet_id})")

                # Read data from this tab
                try:
                    result = self.sheets_service.spreadsheets().values().get(
                        spreadsheetId=self.registration_sheet_id,
                        range=f"'{tab_name}'!A:Z"  # Read all columns
                    ).execute()

                    values = result.get('values', [])

                    if values:
                        print(f"   - Rows: {len(values)}")
                        print(f"   - Columns: {len(values[0]) if values else 0}")

                        # Show first row (headers)
                        if len(values) > 0:
                            print(f"   - Headers: {values[0][:5]}...")  # First 5 columns

                        # Store the data
                        all_registration_data[tab_name] = values

                        # Analyze the content
                        if 'schedule' in tab_name.lower():
                            self.analyze_schedule_data(values)
                        elif any(course in tab_name.lower() for course in ['math', 'science']):
                            self.analyze_course_registration(tab_name, values)
                    else:
                        print(f"   - Empty tab")

                except Exception as e:
                    print(f"   - Error reading tab: {e}")

            return all_registration_data

        except Exception as e:
            logger.error(f"Error reading registration sheet: {e}")
            return {}

    def analyze_course_registration(self, tab_name, values):
        """Analyze registration data for a specific course."""
        if len(values) <= 1:
            return

        headers = values[0] if values else []
        data_rows = values[1:]  # Skip header

        # Count registered participants
        registered_count = len([row for row in data_rows if len(row) > 0 and any(row)])

        # Try to identify key columns
        email_col = -1
        name_col = -1
        school_col = -1

        for i, header in enumerate(headers):
            header_lower = str(header).lower()
            if 'email' in header_lower:
                email_col = i
            elif 'name' in header_lower:
                name_col = i
            elif 'school' in header_lower:
                school_col = i

        # Count by school if we found school column
        school_counts = {}
        if school_col >= 0:
            for row in data_rows:
                if len(row) > school_col:
                    school = row[school_col]
                    if school:
                        school_counts[school] = school_counts.get(school, 0) + 1

        print(f"\n   📊 {tab_name} Registration Summary:")
        print(f"      - Total Registered: {registered_count}")

        if school_counts:
            print(f"      - By School:")
            for school, count in sorted(school_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
                print(f"        • {school}: {count}")

    def analyze_schedule_data(self, values):
        """Analyze schedule data."""
        if len(values) <= 1:
            return

        print(f"\n   📅 Schedule Information:")

        # Look for date patterns in the data
        for i, row in enumerate(values[1:6]):  # First 5 data rows
            if len(row) > 0:
                # Try to find date-like values
                for cell in row[:3]:  # First 3 columns
                    if cell and ('2025' in str(cell) or 'Sep' in str(cell) or '/' in str(cell)):
                        print(f"      - {cell}")

    def get_attendance_summary(self):
        """Get summary from attendance sheet."""
        try:
            # Read attendance data
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=self.attendance_sheet_id,
                range='A:O'
            ).execute()

            values = result.get('values', [])

            print("\n📊 ATTENDANCE SHEET SUMMARY:")
            print("=" * 60)

            if len(values) > 1:
                headers = values[0]
                data_rows = values[1:]

                print(f"Total attendance records: {len(data_rows)}")

                # Filter for Sep 13+ sessions
                sep_sessions = []
                for row in data_rows:
                    if len(row) > 2:  # Has date column
                        date = row[2]
                        if date >= '2025-09-13':
                            sep_sessions.append(row)

                print(f"Sep 13+ attendance records: {len(sep_sessions)}")

                # Count unique participants (in_meeting only)
                unique_participants = set()
                in_meeting_participants = set()

                for row in sep_sessions:
                    if len(row) > 8:  # Has email column
                        email = row[8]
                        unique_participants.add(email)

                        if len(row) > 12 and row[12] == 'in_meeting':
                            in_meeting_participants.add(email)

                print(f"Unique participants (all): {len(unique_participants)}")
                print(f"Active participants (in_meeting): {len(in_meeting_participants)}")

                # Get meeting topics
                topics = {}
                for row in sep_sessions:
                    if len(row) > 1:
                        topic = row[1]
                        topics[topic] = topics.get(topic, 0) + 1

                print(f"\nSessions from Sep 13+:")
                for topic, count in topics.items():
                    print(f"  - {topic}: {count} records")

        except Exception as e:
            logger.error(f"Error reading attendance sheet: {e}")

    def create_accurate_summary(self, registration_data, attendance_data):
        """Create an accurate summary based on REAL data."""
        print("\n✅ ACCURATE DASHBOARD DATA:")
        print("=" * 60)

        # This is where we would merge the real registration counts
        # with actual attendance to calculate true attendance rates

        print("\n📝 Next Steps:")
        print("1. Match registration emails with attendance emails")
        print("2. Calculate actual attendance rate per program")
        print("3. Group by school using email domains")
        print("4. Create dashboard with REAL numbers, not estimates")

    def run(self):
        """Main execution."""
        print("🔍 Reading REAL data from Google Sheets...")
        print("=" * 60)

        # Get all registration data (all tabs)
        registration_data = self.get_all_registration_data()

        # Get attendance summary
        self.get_attendance_summary()

        # Create accurate summary
        self.create_accurate_summary(registration_data, None)

        print("\n" + "=" * 60)
        print("📊 Data reading complete!")
        print("\nKey Findings:")
        print("- Registration sheet has multiple tabs for each course")
        print("- Each course has its own participant list")
        print("- Schedule information is available")
        print("- Attendance data needs to be matched with registrations")
        print("\n💡 We should NEVER make up numbers - always use real data!")


if __name__ == "__main__":
    reader = RealDataReader()
    reader.run()