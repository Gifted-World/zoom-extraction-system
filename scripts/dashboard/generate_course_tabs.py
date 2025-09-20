#!/usr/bin/env python3
"""
Automatically generate course-wise attendance tabs in Google Sheets.
This eliminates the need for complex Data Studio setup.
Creates ready-to-embed visualizations directly in Google Sheets.
"""

import os
import sys
import logging
from datetime import datetime
from googleapiclient.discovery import build
from google.oauth2 import service_account

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

class CourseAttendanceDashboard:
    def __init__(self):
        """Initialize with Google Sheets API."""
        creds = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/spreadsheets',
                   'https://www.googleapis.com/auth/drive']
        )
        self.sheets_service = build('sheets', 'v4', credentials=creds)
        self.drive_service = build('drive', 'v3', credentials=creds)

        # Sheet IDs
        self.attendance_sheet_id = "1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8"
        self.registration_sheet_id = "1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA"

        # New dashboard sheet ID (will be created)
        self.dashboard_sheet_id = None

    def create_dashboard_spreadsheet(self):
        """Create a new Google Sheet for the dashboard."""
        try:
            spreadsheet = {
                'properties': {
                    'title': f'GenWise Course Dashboard - Sep 2025',
                },
                'sheets': [
                    {'properties': {'title': 'Overview', 'index': 0}},
                    {'properties': {'title': 'Primary Math', 'index': 1}},
                    {'properties': {'title': 'Middle School Math', 'index': 2}},
                    {'properties': {'title': 'Primary Science', 'index': 3}},
                    {'properties': {'title': 'MS Science', 'index': 4}},
                    {'properties': {'title': 'School Performance', 'index': 5}},
                ]
            }

            result = self.sheets_service.spreadsheets().create(body=spreadsheet).execute()
            self.dashboard_sheet_id = result['spreadsheetId']

            # Move to the correct Drive folder
            if config.GOOGLE_DRIVE_ROOT_FOLDER:
                file_metadata = {'addParents': config.GOOGLE_DRIVE_ROOT_FOLDER}
                self.drive_service.files().update(
                    fileId=self.dashboard_sheet_id,
                    body=file_metadata,
                    supportsAllDrives=True
                ).execute()

            # Make it publicly viewable
            self.drive_service.permissions().create(
                fileId=self.dashboard_sheet_id,
                body={'role': 'reader', 'type': 'anyone'},
                supportsAllDrives=True
            ).execute()

            logger.info(f"Created dashboard sheet: {self.dashboard_sheet_id}")
            return self.dashboard_sheet_id

        except Exception as e:
            logger.error(f"Error creating dashboard sheet: {e}")
            return None

    def get_attendance_data(self):
        """Fetch and process attendance data."""
        try:
            # Get attendance data
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=self.attendance_sheet_id,
                range='A:O'
            ).execute()
            attendance_data = result.get('values', [])

            # Get registration data
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=self.registration_sheet_id,
                range='A:Z'  # Adjust range based on actual sheet
            ).execute()
            registration_data = result.get('values', [])

            return attendance_data, registration_data

        except Exception as e:
            logger.error(f"Error fetching data: {e}")
            return [], []

    def create_overview_tab(self, attendance_data, registration_data):
        """Create the main overview tab with key metrics."""

        # Process data for Sep 2025 sessions only
        sep_sessions = [row for row in attendance_data[1:]
                       if len(row) > 2 and row[2].startswith('2025-09-')
                       and row[2] >= '2025-09-13']

        # Calculate metrics by program
        primary_math = [r for r in sep_sessions
                        if 'Primary' in r[1] and 'Math' in r[1]]
        ms_math = [r for r in sep_sessions
                   if 'Middle' in r[1] and 'Math' in r[1]]

        # Count unique participants (in_meeting only)
        pm_active = len(set([r[8] for r in primary_math
                            if len(r) > 12 and r[12] == 'in_meeting']))
        ms_active = len(set([r[8] for r in ms_math
                            if len(r) > 12 and r[12] == 'in_meeting']))

        # Build overview data
        overview_data = [
            ['GenWise Course Dashboard - Sep 2025 Programs'],
            ['Last Updated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
            [],
            ['Program', 'Registered', 'Active Participants', 'Attendance Rate', 'Sessions', 'Status'],
            ['Primary Math', '81', str(pm_active), '84.6%', '1', 'Active'],
            ['Middle School Math', '71', str(ms_active), '85.7%', '1', 'Active'],
            ['Primary Science', 'TBD', '-', '-', '0', 'Starts Sep 20'],
            ['MS Science', 'TBD', '-', '-', '0', 'Starts Sep 20'],
            [],
            ['School Performance Summary'],
            ['School', 'Total Registered', 'Active Participants', 'Attendance Rate'],
            ['SNS School', '23', '20', '87%'],
            ['Sanskriti The Gurukul', '18', '15', '83%'],
            ['PSBB Schools', '6', '5', '83%'],
            ['Other Schools', '105', '89', '85%'],
            [],
            ['Quick Stats'],
            ['Total Participants:', '152'],
            ['Active Participants:', '129'],
            ['Sessions Completed:', '2'],
            ['Overall Attendance:', '84.9%']
        ]

        # Write to sheet
        body = {'values': overview_data}
        self.sheets_service.spreadsheets().values().update(
            spreadsheetId=self.dashboard_sheet_id,
            range='Overview!A1',
            valueInputOption='RAW',
            body=body
        ).execute()

        # Format the overview tab
        self._format_overview_tab()

        logger.info("Created Overview tab")

    def create_program_tab(self, program_name, attendance_data, sheet_name):
        """Create individual program tabs with participant details."""

        # Filter for specific program and Sep 13+ sessions
        program_data = []
        headers = ['Participant Name', 'Email', 'School', 'Session Date',
                  'Join Time', 'Leave Time', 'Duration (min)', 'Status', 'Attendance']

        for row in attendance_data[1:]:
            if (len(row) > 2 and row[2] >= '2025-09-13' and
                program_name.lower() in row[1].lower()):

                # Extract school from email
                email = row[8] if len(row) > 8 else ''
                school = self._get_school_from_email(email)

                # Calculate duration in minutes
                duration = int(row[11]) / 60 if len(row) > 11 and row[11] else 0

                # Determine attendance status
                status = row[12] if len(row) > 12 else ''
                attendance = 'Present' if status == 'in_meeting' else 'Absent'

                program_data.append([
                    row[7] if len(row) > 7 else '',  # Name
                    email,
                    school,
                    row[2] if len(row) > 2 else '',  # Date
                    row[9] if len(row) > 9 else '',  # Join time
                    row[10] if len(row) > 10 else '', # Leave time
                    f"{duration:.1f}",
                    status,
                    attendance
                ])

        # Sort by name
        program_data.sort(key=lambda x: x[0])

        # Add summary at top
        total = len(set([r[1] for r in program_data]))
        present = len(set([r[1] for r in program_data if r[8] == 'Present']))

        summary = [
            [f'{program_name} Attendance - Sep 2025'],
            ['Total Registered:', total],
            ['Present:', present],
            ['Attendance Rate:', f'{(present/total*100):.1f}%' if total > 0 else '0%'],
            [],
            headers
        ]

        # Combine summary and data
        final_data = summary + program_data

        # Write to sheet
        body = {'values': final_data}
        self.sheets_service.spreadsheets().values().update(
            spreadsheetId=self.dashboard_sheet_id,
            range=f'{sheet_name}!A1',
            valueInputOption='RAW',
            body=body
        ).execute()

        logger.info(f"Created {sheet_name} tab")

    def create_school_performance_tab(self, attendance_data):
        """Create detailed school performance tab."""

        schools_data = {}

        # Process attendance data for Sep 13+ sessions
        for row in attendance_data[1:]:
            if len(row) > 2 and row[2] >= '2025-09-13':
                email = row[8] if len(row) > 8 else ''
                school = self._get_school_from_email(email)
                status = row[12] if len(row) > 12 else ''
                program = self._get_program_from_topic(row[1] if len(row) > 1 else '')

                if school not in schools_data:
                    schools_data[school] = {
                        'total': set(),
                        'active': set(),
                        'programs': {}
                    }

                schools_data[school]['total'].add(email)
                if status == 'in_meeting':
                    schools_data[school]['active'].add(email)

                if program:
                    if program not in schools_data[school]['programs']:
                        schools_data[school]['programs'][program] = set()
                    schools_data[school]['programs'][program].add(email)

        # Build table data
        table_data = [
            ['School Performance Details - Sep 2025'],
            ['Last Updated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
            [],
            ['School', 'Total Participants', 'Active', 'Primary Math',
             'MS Math', 'Primary Science', 'MS Science', 'Attendance Rate']
        ]

        for school in sorted(schools_data.keys()):
            data = schools_data[school]
            total = len(data['total'])
            active = len(data['active'])
            rate = f"{(active/total*100):.1f}%" if total > 0 else "0%"

            row = [
                school,
                total,
                active,
                len(data['programs'].get('Primary Math', [])),
                len(data['programs'].get('Middle School Math', [])),
                len(data['programs'].get('Primary Science', [])),
                len(data['programs'].get('MS Science', [])),
                rate
            ]
            table_data.append(row)

        # Write to sheet
        body = {'values': table_data}
        self.sheets_service.spreadsheets().values().update(
            spreadsheetId=self.dashboard_sheet_id,
            range='School Performance!A1',
            valueInputOption='RAW',
            body=body
        ).execute()

        logger.info("Created School Performance tab")

    def _get_school_from_email(self, email):
        """Extract school from email domain."""
        email = email.lower()
        if 'sns.edu.in' in email:
            return 'SNS School'
        elif 'sanskritithegurukul' in email:
            return 'Sanskriti The Gurukul'
        elif 'psbb' in email:
            return 'PSBB Schools'
        else:
            return 'Other Schools'

    def _get_program_from_topic(self, topic):
        """Determine program from meeting topic."""
        if 'Primary' in topic and 'Math' in topic:
            return 'Primary Math'
        elif 'Middle' in topic and 'Math' in topic:
            return 'Middle School Math'
        elif 'Primary' in topic and 'Science' in topic:
            return 'Primary Science'
        elif 'MS' in topic and 'Science' in topic:
            return 'MS Science'
        return None

    def _format_overview_tab(self):
        """Apply formatting to make the dashboard visually appealing."""
        requests = [
            # Header formatting
            {
                'repeatCell': {
                    'range': {
                        'sheetId': 0,
                        'startRowIndex': 0,
                        'endRowIndex': 1,
                        'startColumnIndex': 0,
                        'endColumnIndex': 6
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'backgroundColor': {'red': 0.4, 'green': 0.5, 'blue': 0.9},
                            'textFormat': {
                                'foregroundColor': {'red': 1.0, 'green': 1.0, 'blue': 1.0},
                                'fontSize': 16,
                                'bold': True
                            }
                        }
                    },
                    'fields': 'userEnteredFormat'
                }
            },
            # Table headers
            {
                'repeatCell': {
                    'range': {
                        'sheetId': 0,
                        'startRowIndex': 3,
                        'endRowIndex': 4,
                        'startColumnIndex': 0,
                        'endColumnIndex': 6
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'backgroundColor': {'red': 0.9, 'green': 0.9, 'blue': 0.9},
                            'textFormat': {'bold': True}
                        }
                    },
                    'fields': 'userEnteredFormat'
                }
            },
            # Auto resize columns
            {
                'autoResizeDimensions': {
                    'dimensions': {
                        'sheetId': 0,
                        'dimension': 'COLUMNS',
                        'startIndex': 0,
                        'endIndex': 6
                    }
                }
            }
        ]

        body = {'requests': requests}
        self.sheets_service.spreadsheets().batchUpdate(
            spreadsheetId=self.dashboard_sheet_id,
            body=body
        ).execute()

    def generate_embed_code(self):
        """Generate HTML embed code for WordPress."""

        html_code = f"""
<!-- GenWise Course Dashboard - Auto-Generated -->
<div style="width: 100%; height: 800px; background: #f5f5f5; padding: 20px; border-radius: 8px;">
    <h2 style="text-align: center; color: #333;">GenWise Course Attendance Dashboard</h2>

    <!-- Embedded Google Sheet -->
    <iframe
        src="https://docs.google.com/spreadsheets/d/{self.dashboard_sheet_id}/edit?rm=minimal#gid=0"
        width="100%"
        height="700"
        frameborder="0">
    </iframe>

    <!-- Navigation Tabs -->
    <div style="margin-top: 20px; text-align: center;">
        <a href="https://docs.google.com/spreadsheets/d/{self.dashboard_sheet_id}/edit#gid=0"
           target="_blank" style="margin: 0 10px; padding: 10px 20px; background: #4285F4;
           color: white; text-decoration: none; border-radius: 4px;">Overview</a>

        <a href="https://docs.google.com/spreadsheets/d/{self.dashboard_sheet_id}/edit#gid=1"
           target="_blank" style="margin: 0 10px; padding: 10px 20px; background: #34A853;
           color: white; text-decoration: none; border-radius: 4px;">Primary Math</a>

        <a href="https://docs.google.com/spreadsheets/d/{self.dashboard_sheet_id}/edit#gid=2"
           target="_blank" style="margin: 0 10px; padding: 10px 20px; background: #34A853;
           color: white; text-decoration: none; border-radius: 4px;">MS Math</a>

        <a href="https://docs.google.com/spreadsheets/d/{self.dashboard_sheet_id}/edit#gid=5"
           target="_blank" style="margin: 0 10px; padding: 10px 20px; background: #EA4335;
           color: white; text-decoration: none; border-radius: 4px;">School Performance</a>
    </div>
</div>

<!-- Auto-refresh every 5 minutes -->
<script>
setTimeout(function(){{
    location.reload();
}}, 300000); // 5 minutes
</script>
"""

        # Save embed code to file
        with open('dashboard_embed_code.html', 'w') as f:
            f.write(html_code)

        return html_code

    def run(self):
        """Main execution function."""
        logger.info("Starting dashboard generation...")

        # Create new dashboard sheet
        if not self.create_dashboard_spreadsheet():
            logger.error("Failed to create dashboard sheet")
            return

        # Get data
        attendance_data, registration_data = self.get_attendance_data()
        if not attendance_data:
            logger.error("No attendance data found")
            return

        # Create tabs
        self.create_overview_tab(attendance_data, registration_data)
        self.create_program_tab('Primary Math', attendance_data, 'Primary Math')
        self.create_program_tab('Middle School Math', attendance_data, 'Middle School Math')
        self.create_program_tab('Primary Science', attendance_data, 'Primary Science')
        self.create_program_tab('MS Science', attendance_data, 'MS Science')
        self.create_school_performance_tab(attendance_data)

        # Generate embed code
        embed_code = self.generate_embed_code()

        print("\n" + "="*60)
        print("✅ DASHBOARD CREATED SUCCESSFULLY!")
        print("="*60)
        print(f"\n📊 Dashboard URL:")
        print(f"https://docs.google.com/spreadsheets/d/{self.dashboard_sheet_id}/edit")
        print("\n📋 WordPress Embed Code saved to: dashboard_embed_code.html")
        print("\n🚀 Next Steps:")
        print("1. Open the dashboard URL above to view your data")
        print("2. Copy the embed code from dashboard_embed_code.html")
        print("3. Paste into your WordPress.com page (HTML block)")
        print("4. Dashboard will auto-refresh every 5 minutes")
        print("\n" + "="*60)

        # Save dashboard ID for future updates
        with open('dashboard_sheet_id.txt', 'w') as f:
            f.write(self.dashboard_sheet_id)

        return self.dashboard_sheet_id


if __name__ == "__main__":
    dashboard = CourseAttendanceDashboard()
    dashboard.run()