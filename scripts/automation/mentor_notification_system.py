#!/usr/bin/env python3
"""
Automated email notification system for M3 Sep 2025 course mentors.
Sends attendance reports after each session and generates school-wise reports.
"""

import os
import sys
import json
import smtplib
import logging
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from googleapiclient.discovery import build
from google.oauth2 import service_account

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# M3 Sep 2025 Configuration
MENTORS = {
    "Primary Math": {
        "mentor": "Amit Sriam <27amitd@gmail.com>",
        "email": "27amitd@gmail.com",
        "name": "Amit Sriam"
    },
    "Middle School Math": {
        "mentor": "Saukhin Sarkar <saukhin.sarkar@gmail.com>",
        "email": "saukhin.sarkar@gmail.com",
        "name": "Saukhin Sarkar"
    },
    "Primary Science": {
        "mentor": "Sangeetha Rao <sangeetsr@gmail.com>",
        "email": "sangeetsr@gmail.com",
        "name": "Sangeetha Rao"
    },
    "Middle School Science": {
        "mentor": "Rachit <originrachit@gmail.com>",
        "email": "originrachit@gmail.com",
        "name": "Rachit"
    }
}

COURSE_ADMINS = [
    {"name": "Janani Eswar", "email": "janani@genwise.in"},
    {"name": "Siddharth Bharath", "email": "siddharth@genwise.in"},
    {"name": "Sakshi Tembhurne", "email": "sakshit.bio@gmail.com"}
]

# Google Drive folder for school reports
SCHOOL_REPORTS_FOLDER = "/Users/rajeshpanchanathan/Library/CloudStorage/GoogleDrive-rajesh@genwise.in/My Drive/Teacher_Mentoring_GenAI_MMM/Sep_2025_M3_Execution"

class M3NotificationSystem:
    def __init__(self):
        """Initialize with Google Sheets API and email config."""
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

    def get_session_attendance(self, program_name, session_date=None):
        """Get attendance data for a specific session."""
        try:
            # Read attendance data
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=self.attendance_sheet_id,
                range='A:O'
            ).execute()

            values = result.get('values', [])
            if len(values) <= 1:
                return []

            headers = values[0]
            data_rows = values[1:]

            # Filter for program and date
            session_data = []
            for row in data_rows:
                if len(row) > 2:
                    meeting_topic = row[1] if len(row) > 1 else ''
                    meeting_date = row[2]

                    # Match program
                    program_match = False
                    if program_name == "Primary Math" and "primary" in meeting_topic.lower() and "math" in meeting_topic.lower():
                        program_match = True
                    elif program_name == "Middle School Math" and "middle" in meeting_topic.lower() and "math" in meeting_topic.lower():
                        program_match = True
                    elif program_name == "Primary Science" and "primary" in meeting_topic.lower() and "science" in meeting_topic.lower():
                        program_match = True
                    elif program_name == "Middle School Science" and ("ms" in meeting_topic.lower() or "middle") and "science" in meeting_topic.lower():
                        program_match = True

                    # Filter by date if specified, otherwise get latest sessions
                    date_match = True
                    if session_date:
                        date_match = meeting_date == session_date
                    else:
                        date_match = meeting_date >= '2025-09-13'

                    if program_match and date_match:
                        session_data.append({
                            'meeting_uuid': row[0] if len(row) > 0 else '',
                            'meeting_topic': meeting_topic,
                            'meeting_date': meeting_date,
                            'participant_name': row[7] if len(row) > 7 else '',
                            'participant_email': row[8] if len(row) > 8 else '',
                            'join_time': row[9] if len(row) > 9 else '',
                            'leave_time': row[10] if len(row) > 10 else '',
                            'duration': row[11] if len(row) > 11 else '',
                            'status': row[12] if len(row) > 12 else '',
                            'school': self._get_school_from_email(row[8] if len(row) > 8 else '')
                        })

            return session_data

        except Exception as e:
            logger.error(f"Error getting session attendance: {e}")
            return []

    def get_cumulative_attendance(self, program_name):
        """Get cumulative attendance for all sessions of a program."""
        try:
            session_data = self.get_session_attendance(program_name)

            # Group by participant
            participants = {}
            for record in session_data:
                email = record['participant_email']
                if email not in participants:
                    participants[email] = {
                        'name': record['participant_name'],
                        'email': email,
                        'school': record['school'],
                        'sessions': [],
                        'total_sessions': 0,
                        'attended_sessions': 0
                    }

                # Track unique sessions
                session_key = f"{record['meeting_date']}_{record['meeting_topic']}"
                if session_key not in [s['key'] for s in participants[email]['sessions']]:
                    participants[email]['sessions'].append({
                        'key': session_key,
                        'date': record['meeting_date'],
                        'topic': record['meeting_topic'],
                        'status': record['status']
                    })
                    participants[email]['total_sessions'] += 1
                    if record['status'] == 'in_meeting':
                        participants[email]['attended_sessions'] += 1

            return list(participants.values())

        except Exception as e:
            logger.error(f"Error getting cumulative attendance: {e}")
            return []

    def _get_school_from_email(self, email):
        """Extract school from email domain."""
        if not email:
            return "Unknown"

        email = email.lower()
        if 'sns.edu.in' in email or 'sns' in email:
            return 'SNS School'
        elif 'sanskritithegurukul' in email or 'sanskriti' in email:
            return 'Sanskriti The Gurukul'
        elif 'psbb' in email or 'padma' in email:
            return 'PSBB Schools'
        elif 'kumaran' in email:
            return 'Sri Kumaran'
        elif 'sobha' in email:
            return 'The Sobha Academy'
        else:
            return 'Other Schools'

    def generate_attendance_html_table(self, attendance_data, report_type="Session"):
        """Generate HTML table for attendance data."""

        if not attendance_data:
            return f"<p>No {report_type.lower()} attendance data found.</p>"

        html = f"""
        <h3>{report_type} Attendance Report</h3>
        <table border="1" style="border-collapse: collapse; width: 100%; font-family: Arial, sans-serif;">
            <thead style="background-color: #f2f2f2;">
                <tr>
                    <th style="padding: 10px; text-align: left;">Participant Name</th>
                    <th style="padding: 10px; text-align: left;">Email</th>
                    <th style="padding: 10px; text-align: left;">School</th>
        """

        if report_type == "Session":
            html += """
                    <th style="padding: 10px; text-align: left;">Session Date</th>
                    <th style="padding: 10px; text-align: left;">Status</th>
                    <th style="padding: 10px; text-align: left;">Join Time</th>
                    <th style="padding: 10px; text-align: left;">Duration (min)</th>
                </tr>
            </thead>
            <tbody>
            """

            for record in attendance_data:
                duration = ""
                if record['duration']:
                    try:
                        duration = f"{int(record['duration']) // 60}"
                    except:
                        duration = record['duration']

                status_color = "#d4edda" if record['status'] == 'in_meeting' else "#f8d7da"

                html += f"""
                <tr style="background-color: {status_color};">
                    <td style="padding: 8px;">{record['participant_name']}</td>
                    <td style="padding: 8px;">{record['participant_email']}</td>
                    <td style="padding: 8px;">{record['school']}</td>
                    <td style="padding: 8px;">{record['meeting_date']}</td>
                    <td style="padding: 8px;">{record['status']}</td>
                    <td style="padding: 8px;">{record['join_time']}</td>
                    <td style="padding: 8px;">{duration}</td>
                </tr>
                """
        else:  # Cumulative
            html += """
                    <th style="padding: 10px; text-align: left;">Sessions Attended</th>
                    <th style="padding: 10px; text-align: left;">Total Sessions</th>
                    <th style="padding: 10px; text-align: left;">Attendance Rate</th>
                </tr>
            </thead>
            <tbody>
            """

            for participant in attendance_data:
                rate = (participant['attended_sessions'] / participant['total_sessions'] * 100) if participant['total_sessions'] > 0 else 0
                rate_color = "#d4edda" if rate >= 80 else "#fff3cd" if rate >= 60 else "#f8d7da"

                html += f"""
                <tr style="background-color: {rate_color};">
                    <td style="padding: 8px;">{participant['name']}</td>
                    <td style="padding: 8px;">{participant['email']}</td>
                    <td style="padding: 8px;">{participant['school']}</td>
                    <td style="padding: 8px;">{participant['attended_sessions']}</td>
                    <td style="padding: 8px;">{participant['total_sessions']}</td>
                    <td style="padding: 8px;">{rate:.1f}%</td>
                </tr>
                """

        html += """
            </tbody>
        </table>
        """

        return html

    def create_dashboard_with_links(self):
        """Add attendance report links to the dashboard."""

        # Generate attendance report URLs for each program
        attendance_links = {}
        for program in MENTORS.keys():
            # Create session and cumulative report links
            session_link = f"attendance_report.html?program={program.replace(' ', '_')}&type=session"
            cumulative_link = f"attendance_report.html?program={program.replace(' ', '_')}&type=cumulative"

            attendance_links[program] = {
                'session': session_link,
                'cumulative': cumulative_link
            }

        return attendance_links

    def send_mentor_notification(self, program_name, session_date=None):
        """Send attendance notification to program mentor."""

        try:
            # Get mentor info
            mentor_info = MENTORS.get(program_name)
            if not mentor_info:
                logger.error(f"No mentor found for program: {program_name}")
                return False

            # Get attendance data
            session_data = self.get_session_attendance(program_name, session_date)
            cumulative_data = self.get_cumulative_attendance(program_name)

            # Generate email content
            session_html = self.generate_attendance_html_table(session_data, "Session")
            cumulative_html = self.generate_attendance_html_table(cumulative_data, "Cumulative")

            # Create email
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"M3 Sep 2025 - {program_name} Attendance Report"
            msg['From'] = "genwise.automation@gmail.com"  # Configure this
            msg['To'] = mentor_info['email']

            # Add course admins to CC
            cc_emails = [admin['email'] for admin in COURSE_ADMINS]
            msg['Cc'] = ', '.join(cc_emails)

            # Email body
            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif;">
                <h2>GenWise M3 Sep 2025 - {program_name} Attendance Report</h2>

                <p>Dear {mentor_info['name']},</p>

                <p>Please find the attendance report for your {program_name} program below.</p>

                <p><strong>Please review the attendance data and:</strong></p>
                <ul>
                    <li>Follow up with participants who missed the session</li>
                    <li>Share absentee data with schools that have specifically requested this information</li>
                    <li>Contact course admins if you notice any concerning attendance patterns</li>
                </ul>

                {session_html}

                <br>

                {cumulative_html}

                <hr>
                <p style="font-size: 12px; color: #666;">
                    This is an automated report from the GenWise M3 Sep 2025 system.<br>
                    For questions, contact the course admins: janani@genwise.in, siddharth@genwise.in, sakshit.bio@gmail.com
                </p>
            </body>
            </html>
            """

            msg.attach(MIMEText(html_body, 'html'))

            # Send email (configure SMTP settings)
            logger.info(f"Attendance notification prepared for {mentor_info['name']} ({program_name})")
            logger.info(f"Would send to: {mentor_info['email']}")
            logger.info(f"Would CC: {', '.join(cc_emails)}")

            # TODO: Configure actual SMTP sending
            # self._send_email(msg)

            return True

        except Exception as e:
            logger.error(f"Error sending mentor notification: {e}")
            return False

    def generate_school_wise_report(self, session_number):
        """Generate school-wise report for session 3 or 6."""

        if session_number not in [3, 6]:
            logger.error("School-wise reports only generated for sessions 3 and 6")
            return False

        try:
            folder_name = f"Cum_Session_{session_number}"
            folder_path = os.path.join(SCHOOL_REPORTS_FOLDER, folder_name)
            os.makedirs(folder_path, exist_ok=True)

            # Generate report for each program
            for program in MENTORS.keys():
                cumulative_data = self.get_cumulative_attendance(program)

                if not cumulative_data:
                    continue

                # Group by school
                schools = {}
                for participant in cumulative_data:
                    school = participant['school']
                    if school not in schools:
                        schools[school] = []
                    schools[school].append(participant)

                # Create Excel-like report for each school
                for school, participants in schools.items():
                    if len(participants) == 0:
                        continue

                    # Create HTML report
                    html_report = self.create_school_report_html(school, program, participants, session_number)

                    # Save report
                    filename = f"{school.replace(' ', '_')}_{program.replace(' ', '_')}_Session_{session_number}.html"
                    filepath = os.path.join(folder_path, filename)

                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(html_report)

                    logger.info(f"Created school report: {filepath}")

            logger.info(f"School-wise reports for session {session_number} saved to: {folder_path}")
            return True

        except Exception as e:
            logger.error(f"Error generating school-wise report: {e}")
            return False

    def create_school_report_html(self, school, program, participants, session_number):
        """Create HTML report based on the provided template."""

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{school} - {program} - Session {session_number} Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #f2f2f2; font-weight: bold; }}
                .header {{ background-color: #4472C4; color: white; }}
                .present {{ background-color: #C6EFCE; }}
                .absent {{ background-color: #FFC7CE; }}
            </style>
        </head>
        <body>
            <h1>GenWise M3 Sep 2025 - Attendance Report</h1>
            <h2>{school} - {program}</h2>
            <h3>Cumulative Report through Session {session_number}</h3>

            <table>
                <thead>
                    <tr class="header">
                        <th>Student Name</th>
                        <th>Email</th>
                        <th>Session 1</th>
                        <th>Session 2</th>
                        <th>Session 3</th>
                        <th>OH 1</th>
                        <th>Assignment Submission</th>
                        <th>Total Sessions</th>
                        <th>Attendance Rate</th>
                    </tr>
                </thead>
                <tbody>
        """

        for participant in participants:
            # Calculate attendance for each session
            sessions = participant['sessions']
            session_1 = "P" if any(s['status'] == 'in_meeting' for s in sessions if '2025-09-13' in s['date']) else "A"
            session_2 = "P" if len([s for s in sessions if s['status'] == 'in_meeting']) > 1 else "A"
            session_3 = "TBD" if session_number < 3 else "P" if len([s for s in sessions if s['status'] == 'in_meeting']) > 2 else "A"
            oh_1 = "TBD"  # Teacher Hours data not available yet

            attendance_rate = f"{(participant['attended_sessions'] / participant['total_sessions'] * 100):.1f}%" if participant['total_sessions'] > 0 else "0%"

            # Color coding for attendance rate
            rate_class = "present" if participant['attended_sessions'] / participant['total_sessions'] >= 0.8 else "absent"

            html += f"""
                    <tr>
                        <td>{participant['name']}</td>
                        <td>{participant['email']}</td>
                        <td class="{'present' if session_1 == 'P' else 'absent'}">{session_1}</td>
                        <td class="{'present' if session_2 == 'P' else 'absent'}">{session_2}</td>
                        <td>{session_3}</td>
                        <td>{oh_1}</td>
                        <td></td>  <!-- Assignment submission - left blank for manual filling -->
                        <td>{participant['total_sessions']}</td>
                        <td class="{rate_class}">{attendance_rate}</td>
                    </tr>
            """

        html += """
                </tbody>
            </table>

            <br>
            <p><strong>Legend:</strong></p>
            <ul>
                <li>P = Present</li>
                <li>A = Absent</li>
                <li>OH = Office Hours (Teacher Hours)</li>
                <li>TBD = To Be Determined</li>
            </ul>

            <p><strong>Note:</strong> Assignment submission column is left blank for manual filling by course admins.</p>
        </body>
        </html>
        """

        return html

def main():
    """Test the notification system."""

    print("🔔 M3 Sep 2025 Mentor Notification System")
    print("=" * 50)

    system = M3NotificationSystem()

    # Test: Send notification for Primary Math
    print("\n📧 Testing mentor notification for Primary Math...")
    success = system.send_mentor_notification("Primary Math")

    if success:
        print("✅ Notification prepared successfully")
    else:
        print("❌ Failed to prepare notification")

    # Test: Generate school-wise report for session 3
    print("\n📊 Testing school-wise report generation for session 3...")
    success = system.generate_school_wise_report(3)

    if success:
        print("✅ School-wise reports generated successfully")
    else:
        print("❌ Failed to generate school-wise reports")

if __name__ == "__main__":
    main()