#!/usr/bin/env python3
"""
M3 Sep 2025 Attendance Dashboard Generator

Creates an HTML dashboard specifically for M3 courses with:
- Course-by-course dropdown selector
- Session-wise attendance view
- Cumulative attendance tracking
- Links to course-specific tabs
"""

import os
import sys
import json
import logging
from datetime import datetime
from typing import Dict, List, Set, Optional
from collections import defaultdict

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import config
from app.services.drive_manager import get_drive_service
from app.services.m3_detector import M3SessionDetector
from scripts.create_attendance_spreadsheet import AttendanceSpreadsheetManager
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class M3AttendanceDashboard:
    """Generate M3 Sep 2025 specific attendance dashboard for sessions from Sep 13, 2025 onwards."""

    M3_COURSES = {
        "Pri Math": {
            "full_name": "M3 Primary Mathematics Sep 2025",
            "mentor": "Amit Sriam",
            "color": "#4CAF50"
        },
        "MS Math": {
            "full_name": "M3 Middle School Mathematics Sep 2025",
            "mentor": "Saukhin Sarkar",
            "color": "#2196F3"
        },
        "Pri Science": {
            "full_name": "M3 Primary Science Sep 2025",
            "mentor": "Sangeetha Rao",
            "color": "#FF9800"
        },
        "MS Science": {
            "full_name": "M3 Middle School Science Sep 2025",
            "mentor": "Rachit",
            "color": "#9C27B0"
        }
    }

    def __init__(self):
        self.drive_service = get_drive_service()
        self.attendance_manager = AttendanceSpreadsheetManager()
        self.m3_detector = M3SessionDetector()
        self.m3_data = {}

        # Initialize Google Sheets service
        credentials = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
        )
        self.sheets_service = build('sheets', 'v4', credentials=credentials)

        # Get consolidated attendance spreadsheet ID
        attendance_sheet_id_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "attendance_sheet_id.txt"
        )
        with open(attendance_sheet_id_file, 'r') as f:
            self.attendance_sheet_id = f.read().strip()

        # Load processed meetings for date information
        self.processed_meetings = self.load_processed_meetings_data()

    def load_processed_meetings_data(self) -> Dict:
        """Load processed meetings data to get accurate dates."""
        processed_data = {}

        try:
            # Load admin processed meetings
            admin_file = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                "processed_admin_meetings.json"
            )
            if os.path.exists(admin_file):
                with open(admin_file, 'r') as f:
                    admin_data = json.load(f)
                    processed_data.update(admin_data)

            # Load personal processed meetings
            personal_file = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                "processed_meetings.json"
            )
            if os.path.exists(personal_file):
                with open(personal_file, 'r') as f:
                    personal_data = json.load(f)
                    processed_data.update(personal_data)

            logger.info(f"Loaded {len(processed_data)} processed meetings for date resolution")

        except Exception as e:
            logger.warning(f"Could not load processed meetings data: {e}")

        return processed_data

    def resolve_session_date(self, topic: str, spreadsheet_date: str) -> str:
        """Resolve session date using processed meetings data if spreadsheet date is missing."""

        # If spreadsheet has a valid date, use it
        if spreadsheet_date and len(spreadsheet_date) >= 10:  # YYYY-MM-DD format
            return spreadsheet_date

        # Look up date in processed meetings data
        for uuid, meeting_data in self.processed_meetings.items():
            if meeting_data.get('topic', '') == topic:
                meeting_date = meeting_data.get('date', '')
                if meeting_date:
                    logger.debug(f"Resolved date for '{topic}': {meeting_date}")
                    return meeting_date

        # No date found
        logger.debug(f"No date found for session: {topic}")
        return ''

    def collect_m3_attendance_data(self) -> Dict:
        """Collect attendance data for all M3 courses."""
        logger.info("Collecting M3 attendance data...")

        m3_data = {
            "courses": {},
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_sessions": 0,
            "total_participants": set()
        }

        # Get all attendance data
        try:
            # This would integrate with the existing attendance system
            # For now, we'll simulate the data structure
            for course_code, course_info in self.M3_COURSES.items():
                course_data = self.get_course_attendance_data(course_code)
                m3_data["courses"][course_code] = course_data
                m3_data["total_sessions"] += len(course_data["sessions"])
                m3_data["total_participants"].update(course_data["participants"])

            m3_data["total_participants"] = len(m3_data["total_participants"])

        except Exception as e:
            logger.error(f"Error collecting M3 attendance data: {e}")
            # Return empty structure on error
            for course_code in self.M3_COURSES.keys():
                m3_data["courses"][course_code] = {
                    "sessions": [],
                    "participants": [],
                    "total_sessions": 0,
                    "avg_attendance": 0
                }

        return m3_data

    def get_real_attendance_data(self) -> Dict:
        """Get real attendance data from consolidated attendance spreadsheet."""
        try:
            # Read all sheets from the consolidated attendance spreadsheet
            sheet_metadata = self.sheets_service.spreadsheets().get(
                spreadsheetId=self.attendance_sheet_id
            ).execute()

            sheets = sheet_metadata.get('sheets', [])
            all_sessions = []

            for sheet in sheets:
                sheet_name = sheet['properties']['title']
                logger.info(f"Reading attendance data from sheet: {sheet_name}")

                try:
                    # Read data from this sheet
                    result = self.sheets_service.spreadsheets().values().get(
                        spreadsheetId=self.attendance_sheet_id,
                        range=f"'{sheet_name}'!A:Z"
                    ).execute()

                    values = result.get('values', [])
                    if not values:
                        continue

                    # Process the attendance data
                    sessions_data = self.process_sheet_attendance_data(sheet_name, values)
                    all_sessions.extend(sessions_data)

                except Exception as e:
                    logger.warning(f"Could not read sheet {sheet_name}: {e}")
                    continue

            # Filter and organize M3 sessions
            m3_sessions = self.filter_m3_sessions(all_sessions)

            # Add recently processed M3 sessions that might not be in attendance data yet
            recent_m3_sessions = self.get_recent_processed_m3_sessions()
            m3_sessions.extend(recent_m3_sessions)

            return self.organize_m3_data_by_course(m3_sessions)

        except Exception as e:
            logger.error(f"Error reading attendance data: {e}")
            return {}

    def process_sheet_attendance_data(self, sheet_name: str, values: List[List]) -> List[Dict]:
        """Process attendance data from a single sheet."""
        sessions = []

        if not values or len(values) < 2:
            return sessions

        headers = values[0]

        # Find key columns (flexible header matching)
        topic_col = None
        date_col = None
        participant_col = None
        email_col = None
        duration_col = None

        for i, header in enumerate(headers):
            header_lower = header.lower()
            if 'topic' in header_lower or 'meeting' in header_lower or 'title' in header_lower:
                topic_col = i
            elif 'date' in header_lower or 'start' in header_lower:
                date_col = i
            elif 'participant' in header_lower or 'user' in header_lower or 'attendee' in header_lower:
                participant_col = i
            elif 'email' in header_lower:
                email_col = i
            elif 'duration' in header_lower or 'time' in header_lower:
                duration_col = i

        # Process each row
        for row in values[1:]:
            if len(row) <= max(filter(None, [topic_col, date_col, participant_col])):
                continue

            session_data = {
                'sheet_name': sheet_name,
                'topic': row[topic_col] if topic_col is not None and len(row) > topic_col else '',
                'date': row[date_col] if date_col is not None and len(row) > date_col else '',
                'participant': row[participant_col] if participant_col is not None and len(row) > participant_col else '',
                'email': row[email_col] if email_col is not None and len(row) > email_col else '',
                'duration': row[duration_col] if duration_col is not None and len(row) > duration_col else ''
            }

            if session_data['topic'] and session_data['participant']:
                sessions.append(session_data)

        return sessions

    def filter_m3_sessions(self, all_sessions: List[Dict]) -> List[Dict]:
        """Filter sessions to include only M3 Sep 2025 sessions from Sep 13, 2025 onwards."""
        m3_sessions = []
        cutoff_date = "2025-09-13"

        for session in all_sessions:
            topic = session.get('topic', '')
            spreadsheet_date = session.get('date', '')

            # Check if this is an M3 session
            m3_info = self.m3_detector.detect_m3_session(topic)

            if m3_info.is_m3:
                # Resolve the actual session date
                resolved_date = self.resolve_session_date(topic, spreadsheet_date)

                logger.info(f"🔍 M3 session found: {topic}")
                logger.info(f"   Spreadsheet date: '{spreadsheet_date}'")
                logger.info(f"   Resolved date: '{resolved_date}'")
                logger.info(f"   Cutoff date: '{cutoff_date}'")

                # Apply date filter for M3 Sep 2025 sessions
                if resolved_date and resolved_date >= cutoff_date:
                    session['m3_info'] = m3_info
                    session['resolved_date'] = resolved_date  # Update session with resolved date
                    m3_sessions.append(session)
                    logger.info(f"✅ M3 Sep 2025 session included: {topic} ({resolved_date}) → {m3_info.subject}")
                else:
                    logger.info(f"❌ M3 session excluded: {topic} (date: '{resolved_date}', needed: >= {cutoff_date})")

        logger.info(f"Found {len(m3_sessions)} M3 Sep 2025 sessions (from Sep 13 onwards) out of {len(all_sessions)} total sessions")
        return m3_sessions

    def get_recent_processed_m3_sessions(self) -> List[Dict]:
        """Get recently processed M3 sessions that might not be in attendance data yet."""
        recent_sessions = []
        cutoff_date = "2025-09-13"

        for uuid, meeting_data in self.processed_meetings.items():
            topic = meeting_data.get('topic', '')
            date = meeting_data.get('date', '')

            # Check if this is an M3 session
            m3_info = self.m3_detector.detect_m3_session(topic)

            if m3_info.is_m3 and date >= cutoff_date:
                # Create a session entry for this processed meeting
                session_entry = {
                    'topic': topic,
                    'date': date,
                    'resolved_date': date,
                    'm3_info': m3_info,
                    'participant': 'TBD (Processing)',  # Placeholder since we don't have attendance details
                    'uuid': uuid,
                    'source': 'processed_meetings'
                }
                recent_sessions.append(session_entry)
                logger.info(f"✅ Added recent processed M3 session: {topic} ({date}) → {m3_info.subject}")

        logger.info(f"Added {len(recent_sessions)} recently processed M3 sessions to dashboard")
        return recent_sessions

    def organize_m3_data_by_course(self, m3_sessions: List[Dict]) -> Dict:
        """Organize M3 sessions by course."""
        course_data = {}

        for course_code in self.M3_COURSES.keys():
            course_data[course_code] = {
                "sessions": [],
                "participants": set(),
                "total_sessions": 0,
                "avg_attendance": 0
            }

        # Group sessions by course and session
        session_groups = defaultdict(lambda: defaultdict(list))

        for session in m3_sessions:
            m3_info = session['m3_info']
            subject = m3_info.subject
            session_key = f"{m3_info.session_type} {m3_info.session_number}"

            if subject in course_data:
                session_groups[subject][session_key].append(session)

        # Build course data
        for course_code, sessions_by_session in session_groups.items():
            sessions_list = []
            all_participants = set()

            for session_key, session_participants in sessions_by_session.items():
                # Get session info from first participant
                first_session = session_participants[0]
                session_date = first_session.get('resolved_date') or first_session.get('date', '')

                # Collect all participants for this session
                participants = []
                for sp in session_participants:
                    participant_name = sp.get('participant', '')
                    if participant_name:
                        participants.append(participant_name)
                        all_participants.add(participant_name)

                sessions_list.append({
                    "session_id": f"{course_code}_{session_key.replace(' ', '_')}",
                    "session_name": session_key,
                    "date": session_date,
                    "participants": participants,
                    "attendance_count": len(participants),
                    "topic": first_session.get('topic', '')
                })

            # Sort sessions by date
            sessions_list.sort(key=lambda x: x.get('date', ''))

            course_data[course_code] = {
                "sessions": sessions_list,
                "participants": list(all_participants),
                "total_sessions": len(sessions_list),
                "avg_attendance": sum(s['attendance_count'] for s in sessions_list) / len(sessions_list) if sessions_list else 0
            }

        return course_data

    def get_course_attendance_data(self, course_code: str) -> Dict:
        """Get attendance data for a specific M3 course."""
        # Get real data instead of sample data
        if not hasattr(self, '_real_attendance_data'):
            self._real_attendance_data = self.get_real_attendance_data()

        return self._real_attendance_data.get(course_code, {
            "sessions": [],
            "participants": [],
            "total_sessions": 0,
            "avg_attendance": 0
        })

    def generate_course_selector(self) -> str:
        """Generate HTML for course selector dropdown."""
        options = ['<option value="">Select a course...</option>']

        for course_code, course_info in self.M3_COURSES.items():
            options.append(
                f'<option value="{course_code}" data-color="{course_info["color"]}">'
                f'{course_info["full_name"]}'
                f'</option>'
            )

        return f"""
        <div class="course-selector">
            <label for="courseSelect">Choose M3 Course:</label>
            <select id="courseSelect" onchange="showCourseData(this.value)">
                {''.join(options)}
            </select>
        </div>
        """

    def generate_course_attendance_view(self, course_code: str, course_data: Dict) -> str:
        """Generate HTML for a specific course's attendance view."""
        course_info = self.M3_COURSES.get(course_code, {})
        color = course_info.get("color", "#666")

        # Session-wise attendance
        session_rows = []
        for session in course_data["sessions"]:
            session_rows.append(f"""
                <tr>
                    <td>{session["session_name"]}</td>
                    <td>{session["date"]}</td>
                    <td>{session["attendance_count"]}</td>
                    <td>{", ".join(session["participants"][:3])}{'...' if len(session["participants"]) > 3 else ''}</td>
                </tr>
            """)

        # Participant summary
        participant_rows = []
        for participant in course_data["participants"]:
            # Calculate attendance percentage for this participant
            attended_sessions = sum(1 for session in course_data["sessions"]
                                  if participant in session["participants"])
            attendance_rate = (attended_sessions / len(course_data["sessions"]) * 100) if course_data["sessions"] else 0

            participant_rows.append(f"""
                <tr>
                    <td>{participant}</td>
                    <td>{attended_sessions}</td>
                    <td>{len(course_data["sessions"])}</td>
                    <td>
                        <div class="progress-bar">
                            <div class="progress-fill" style="width: {attendance_rate}%; background-color: {color}"></div>
                            <span class="progress-text">{attendance_rate:.1f}%</span>
                        </div>
                    </td>
                </tr>
            """)

        return f"""
        <div class="course-content" id="course-{course_code}" style="display: none;">
            <div class="course-header" style="border-left: 4px solid {color};">
                <h2>{course_info.get("full_name", course_code)}</h2>
                <p><strong>Mentor:</strong> {course_info.get("mentor", "Unknown")}</p>
                <p><strong>Total Sessions:</strong> {len(course_data["sessions"])}</p>
                <p><strong>Average Attendance:</strong> {course_data["avg_attendance"]:.1f}</p>
            </div>

            <div class="dashboard-section">
                <h3>📊 Session-wise Attendance</h3>
                <table class="attendance-table">
                    <thead>
                        <tr>
                            <th>Session</th>
                            <th>Date</th>
                            <th>Attendance</th>
                            <th>Participants</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(session_rows)}
                    </tbody>
                </table>
            </div>

            <div class="dashboard-section">
                <h3>👥 Cumulative Participant Attendance</h3>
                <table class="attendance-table">
                    <thead>
                        <tr>
                            <th>Participant</th>
                            <th>Sessions Attended</th>
                            <th>Total Sessions</th>
                            <th>Attendance Rate</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(participant_rows)}
                    </tbody>
                </table>
            </div>
        </div>
        """

    def generate_summary_stats(self, m3_data: Dict) -> str:
        """Generate summary statistics for all M3 courses."""
        return f"""
        <div class="summary-stats">
            <div class="stat-card">
                <h3>{len(m3_data["courses"])}</h3>
                <p>M3 Courses</p>
            </div>
            <div class="stat-card">
                <h3>{m3_data["total_sessions"]}</h3>
                <p>Total Sessions</p>
            </div>
            <div class="stat-card">
                <h3>{m3_data["total_participants"]}</h3>
                <p>Unique Participants</p>
            </div>
            <div class="stat-card">
                <h3>{m3_data["last_updated"][:10]}</h3>
                <p>Last Updated</p>
            </div>
        </div>
        """

    def generate_m3_dashboard(self) -> str:
        """Generate the complete M3 attendance dashboard HTML."""
        logger.info("Generating M3 attendance dashboard...")

        # Collect data
        m3_data = self.collect_m3_attendance_data()

        # Generate course content sections
        course_sections = []
        for course_code, course_data in m3_data["courses"].items():
            course_sections.append(
                self.generate_course_attendance_view(course_code, course_data)
            )

        # Generate the complete HTML
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>M3 Sep 2025 - Attendance Dashboard</title>
    <style>
        {self.get_dashboard_styles()}
    </style>
</head>
<body>
    <div class="container">
        <header class="dashboard-header">
            <h1>📚 M3 Sep 2025 - Attendance Dashboard</h1>
            <p>My Misconception Mentor | September 2025 Edition</p>
            <p class="last-updated">Last updated: {m3_data["last_updated"]}</p>
        </header>

        {self.generate_summary_stats(m3_data)}

        <div class="dashboard-controls">
            {self.generate_course_selector()}
        </div>

        <div class="course-container">
            {''.join(course_sections)}

            <div id="no-selection" class="no-selection">
                <h3>👆 Select a course above to view attendance details</h3>
                <p>Choose from Primary Math, Middle School Math, Primary Science, or Middle School Science.</p>
            </div>
        </div>

        <footer class="dashboard-footer">
            <p>Generated by GenWise Zoom Extraction System</p>
            <p>Dashboard auto-updates after each daily extraction</p>
        </footer>
    </div>

    <script>
        {self.get_dashboard_javascript()}
    </script>
</body>
</html>
        """

        return html_content

    def get_dashboard_styles(self) -> str:
        """Get CSS styles for the M3 dashboard."""
        return """
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }

        .dashboard-header {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            text-align: center;
            margin-bottom: 30px;
        }

        .dashboard-header h1 {
            color: #667eea;
            margin-bottom: 10px;
        }

        .last-updated {
            color: #666;
            font-size: 0.9em;
            margin-top: 10px;
        }

        .summary-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            text-align: center;
        }

        .stat-card h3 {
            font-size: 2.5em;
            color: #667eea;
            margin-bottom: 5px;
        }

        .dashboard-controls {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            margin-bottom: 30px;
        }

        .course-selector label {
            display: block;
            margin-bottom: 10px;
            font-weight: bold;
            color: #333;
        }

        .course-selector select {
            width: 100%;
            padding: 12px;
            border: 2px solid #ddd;
            border-radius: 5px;
            font-size: 16px;
            background: white;
        }

        .course-selector select:focus {
            outline: none;
            border-color: #667eea;
        }

        .course-container {
            background: white;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            overflow: hidden;
        }

        .course-content {
            padding: 30px;
        }

        .course-header {
            padding: 20px;
            margin-bottom: 30px;
            background: #f8f9fa;
            border-radius: 5px;
        }

        .course-header h2 {
            margin-bottom: 10px;
        }

        .dashboard-section {
            margin-bottom: 40px;
        }

        .dashboard-section h3 {
            margin-bottom: 20px;
            color: #333;
        }

        .attendance-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }

        .attendance-table th,
        .attendance-table td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }

        .attendance-table th {
            background: #f8f9fa;
            font-weight: bold;
            color: #333;
        }

        .attendance-table tr:hover {
            background: #f8f9fa;
        }

        .progress-bar {
            position: relative;
            background: #e0e0e0;
            border-radius: 10px;
            height: 25px;
            min-width: 120px;
        }

        .progress-fill {
            height: 100%;
            border-radius: 10px;
            transition: width 0.3s ease;
        }

        .progress-text {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            font-weight: bold;
            color: white;
            text-shadow: 1px 1px 2px rgba(0,0,0,0.5);
            font-size: 0.9em;
        }

        .no-selection {
            padding: 60px 30px;
            text-align: center;
            color: #666;
        }

        .no-selection h3 {
            margin-bottom: 15px;
            color: #333;
        }

        .dashboard-footer {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            text-align: center;
            margin-top: 30px;
            color: #666;
        }

        .dashboard-footer p {
            margin-bottom: 5px;
        }

        @media (max-width: 768px) {
            .container {
                padding: 10px;
            }

            .summary-stats {
                grid-template-columns: repeat(2, 1fr);
            }

            .attendance-table {
                font-size: 0.9em;
            }

            .attendance-table th,
            .attendance-table td {
                padding: 8px;
            }
        }
        """

    def get_dashboard_javascript(self) -> str:
        """Get JavaScript for the M3 dashboard."""
        return """
        function showCourseData(courseCode) {
            // Hide all course content
            const allContent = document.querySelectorAll('.course-content');
            allContent.forEach(content => {
                content.style.display = 'none';
            });

            // Hide/show no selection message
            const noSelection = document.getElementById('no-selection');

            if (courseCode === '') {
                noSelection.style.display = 'block';
                return;
            }

            noSelection.style.display = 'none';

            // Show selected course content
            const selectedContent = document.getElementById(`course-${courseCode}`);
            if (selectedContent) {
                selectedContent.style.display = 'block';
            }
        }

        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', function() {
            console.log('M3 Attendance Dashboard loaded');

            // Auto-refresh every 5 minutes
            setInterval(function() {
                location.reload();
            }, 300000);
        });
        """

    def save_dashboard(self, filename: str = "m3_attendance_dashboard.html") -> str:
        """Save the M3 dashboard to an HTML file."""
        try:
            html_content = self.generate_m3_dashboard()

            file_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                filename
            )

            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(html_content)

            logger.info(f"M3 dashboard saved to: {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"Error saving M3 dashboard: {e}")
            raise

def main():
    """Main execution function."""
    dashboard = M3AttendanceDashboard()

    try:
        file_path = dashboard.save_dashboard()
        print(f"✅ M3 Attendance Dashboard generated successfully!")
        print(f"📁 Saved to: {file_path}")
        print(f"🌐 Open the file in your browser to view the dashboard")

    except Exception as e:
        print(f"❌ Error generating M3 dashboard: {e}")
        return 1

    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())