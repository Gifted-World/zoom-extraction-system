#!/usr/bin/env python3
"""
Create M3 Dashboard showing ONLY actual attendance data.
Fixed version that doesn't mix roster/schedule data with actual sessions.
"""

import os
import sys
import pandas as pd
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build
from typing import Dict, List
from dataclasses import dataclass

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

@dataclass
class M3SessionInfo:
    is_m3: bool
    subject: str = ""
    level: str = ""

class M3SessionDetector:
    def detect_m3_session(self, topic: str) -> M3SessionInfo:
        """Detect M3 session and extract subject info."""
        if not topic:
            return M3SessionInfo(False)

        topic_lower = topic.lower()

        # Check if it's an M3 session
        if not any(keyword in topic_lower for keyword in ['m3', 'misconception', 'mentor']):
            return M3SessionInfo(False)

        # Determine subject and level
        if 'math' in topic_lower:
            if any(term in topic_lower for term in ['middle', 'ms']):
                return M3SessionInfo(True, "MS Math", "Middle School")
            elif any(term in topic_lower for term in ['primary', 'pri']):
                return M3SessionInfo(True, "Pri Math", "Primary")
            else:
                return M3SessionInfo(True, "Math", "")
        elif 'science' in topic_lower:
            if any(term in topic_lower for term in ['middle', 'ms']):
                return M3SessionInfo(True, "MS Science", "Middle School")
            elif any(term in topic_lower for term in ['primary', 'pri']):
                return M3SessionInfo(True, "Pri Science", "Primary")
            else:
                return M3SessionInfo(True, "Science", "")

        return M3SessionInfo(False)

class AccurateM3Dashboard:
    def __init__(self):
        self.attendance_sheet_id = '1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8'
        self.m3_detector = M3SessionDetector()

        # Setup Google Sheets API
        creds = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
        )
        self.service = build('sheets', 'v4', credentials=creds)

    def get_actual_m3_data(self) -> Dict[str, List[Dict]]:
        """Get ONLY actual M3 session data - no synthetic roster/schedule mixing."""
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.attendance_sheet_id,
            range='Sheet1'
        ).execute()

        values = result.get('values', [])
        if not values:
            return {}

        df = pd.DataFrame(values[1:], columns=values[0])

        # Group actual M3 sessions by subject
        m3_courses = {}

        for _, row in df.iterrows():
            topic = row['Meeting Topic']
            m3_info = self.m3_detector.detect_m3_session(topic)

            if m3_info.is_m3:
                subject = m3_info.subject
                if subject not in m3_courses:
                    m3_courses[subject] = []

                m3_courses[subject].append({
                    'date': row['Meeting Date'],
                    'participant_name': row['Participant Name'],
                    'participant_email': row['Participant Email'],
                    'topic': topic,
                    'duration': row.get('Participant Duration (seconds)', '0')
                })

        return m3_courses

    def generate_course_matrix(self, course_code: str, course_data: List[Dict]) -> str:
        """Generate attendance matrix using ONLY actual session data."""
        if not course_data:
            return f'<div class="no-data">No actual session data found for {course_code}</div>'

        # Get unique participants and dates from ACTUAL attendance data
        participants = {}
        session_dates = set()

        for record in course_data:
            email = record['participant_email']
            if email not in participants:
                participants[email] = record['participant_name']
            session_dates.add(record['date'])

        sorted_dates = sorted(session_dates)
        sorted_participants = sorted(participants.items())

        # Create attendance lookup
        attendance_lookup = {}
        for record in course_data:
            key = f"{record['participant_email']}_{record['date']}"
            attendance_lookup[key] = record

        # Generate HTML
        html = f'''
        <div class="course-section" id="course-{course_code.replace(' ', '')}" style="display: none;">
            <div class="course-header">
                <h2>📊 {course_code} - Actual Attendance Matrix</h2>
                <p><strong>Actual Participants:</strong> {len(participants)} | <strong>Actual Sessions:</strong> {len(sorted_dates)}</p>
            </div>

            <div class="attendance-matrix">
                <table class="matrix-table">
                    <thead>
                        <tr>
                            <th class="participant-col">Participant</th>
                            <th class="email-col">Email</th>'''

        # Add date columns
        for date in sorted_dates:
            try:
                date_display = datetime.strptime(date, '%Y-%m-%d').strftime('%m/%d')
            except:
                date_display = date.split('T')[0] if 'T' in date else date
            html += f'<th class="date-col session-happened">{date_display}</th>'

        html += '''
                        </tr>
                    </thead>
                    <tbody>'''

        # Add participant rows
        for email, name in sorted_participants:
            html += f'''
                        <tr>
                            <td class="participant-name">{name}</td>
                            <td class="participant-email">{email}</td>'''

            # Add attendance cells
            for date in sorted_dates:
                key = f"{email}_{date}"
                if key in attendance_lookup:
                    html += '<td class="attendance-cell attended">✅</td>'
                else:
                    html += '<td class="attendance-cell absent">❌</td>'

            html += '</tr>'

        html += '''
                    </tbody>
                </table>
            </div>
        </div>'''

        return html

    def generate_dashboard(self):
        """Generate the complete dashboard."""
        # Get actual M3 data
        m3_data = self.get_actual_m3_data()

        # Calculate statistics
        total_courses = len(m3_data)
        total_participants = len(set(
            record['participant_email']
            for course_data in m3_data.values()
            for record in course_data
        ))
        total_records = sum(len(course_data) for course_data in m3_data.values())

        # Generate course options
        course_options = ""
        for course in sorted(m3_data.keys()):
            course_options += f'<option value="{course.replace(" ", "")}">{course}</option>'

        # Generate course matrices
        course_matrices = ""
        for course, course_data in m3_data.items():
            course_matrices += self.generate_course_matrix(course, course_data)

        # Create complete dashboard
        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>M3 Sep 2025 - Accurate Attendance Dashboard</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; margin: 0; padding: 20px; background: #f5f7fa; }}
        .dashboard-header {{ text-align: center; margin-bottom: 30px; }}
        .dashboard-title {{ color: #4a90e2; font-size: 2.5em; margin: 0; }}
        .dashboard-subtitle {{ color: #666; margin: 10px 0; }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }}
        .stat-card {{ background: white; border-radius: 12px; padding: 20px; text-align: center; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .stat-number {{ font-size: 2.5em; font-weight: bold; color: #4a90e2; margin: 0; }}
        .stat-label {{ color: #666; margin-top: 5px; }}
        .course-selector {{ background: white; border-radius: 12px; padding: 20px; margin-bottom: 20px; }}
        .course-select {{ width: 100%; padding: 12px; border: 2px solid #e1e5e9; border-radius: 8px; font-size: 16px; }}
        .matrix-table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; }}
        .matrix-table th, .matrix-table td {{ padding: 12px; text-align: left; border-bottom: 1px solid #e1e5e9; }}
        .matrix-table th {{ background: #f8f9fa; font-weight: 600; }}
        .participant-col {{ min-width: 200px; }}
        .email-col {{ min-width: 250px; }}
        .date-col {{ width: 80px; text-align: center; }}
        .session-happened {{ background: #e8f5e8; }}
        .attendance-cell {{ text-align: center; font-size: 18px; }}
        .attended {{ background: #d4edda; }}
        .absent {{ background: #f8d7da; }}
        .legend {{ margin: 20px 0; padding: 15px; background: white; border-radius: 8px; }}
        .legend-item {{ display: inline-block; margin-right: 20px; }}
        .no-data {{ text-align: center; padding: 40px; color: #666; background: white; border-radius: 8px; }}
        .warning {{ background: #fff3cd; border: 1px solid #ffeaa7; border-radius: 8px; padding: 15px; margin: 20px 0; }}
        .warning-title {{ font-weight: bold; color: #856404; }}
    </style>
</head>
<body>
    <div class="dashboard-header">
        <h1 class="dashboard-title">📚 M3 Sep 2025 - Accurate Attendance Dashboard</h1>
        <p class="dashboard-subtitle">Real Data Only | September 2025 Edition</p>
        <p class="dashboard-subtitle">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>

    <div class="warning">
        <div class="warning-title">⚠️ Data Accuracy Note</div>
        This dashboard shows ONLY actual recorded sessions and participants. No synthetic roster or scheduling data is mixed in.
    </div>

    <div class="stats-grid">
        <div class="stat-card">
            <div class="stat-number">{total_courses}</div>
            <div class="stat-label">Actual M3 Courses</div>
        </div>
        <div class="stat-card">
            <div class="stat-number">{total_participants}</div>
            <div class="stat-label">Unique Participants</div>
        </div>
        <div class="stat-card">
            <div class="stat-number">{total_records}</div>
            <div class="stat-label">Attendance Records</div>
        </div>
        <div class="stat-card">
            <div class="stat-number">REAL</div>
            <div class="stat-label">Data Status</div>
        </div>
    </div>

    <div class="course-selector">
        <label for="courseSelect"><strong>Select M3 Course to View Attendance Matrix:</strong></label>
        <select id="courseSelect" class="course-select" onchange="showCourse()">
            <option value="">Choose a course...</option>
            {course_options}
        </select>
    </div>

    {course_matrices}

    <div class="legend">
        <div style="margin-bottom: 10px;">👆 Select a course above to view detailed attendance matrix</div>
        <div class="legend-item">• ✅ = Attended session</div>
        <div class="legend-item">• ❌ = Absent from session</div>
        <div class="legend-item">• Green headers = Actual sessions that occurred</div>
    </div>

    <script>
        function showCourse() {{
            const select = document.getElementById('courseSelect');
            const selectedValue = select.value;

            // Hide all course sections
            const sections = document.querySelectorAll('.course-section');
            sections.forEach(section => section.style.display = 'none');

            // Show selected course
            if (selectedValue) {{
                const targetSection = document.getElementById('course-' + selectedValue);
                if (targetSection) {{
                    targetSection.style.display = 'block';
                }}
            }}
        }}
    </script>
</body>
</html>'''

        # Write to file
        output_file = 'accurate_dashboard.html'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)

        print(f"✅ Accurate M3 dashboard generated: {output_file}")
        print(f"📊 Found {total_courses} actual M3 courses with {total_participants} unique participants")
        return output_file

if __name__ == "__main__":
    dashboard = AccurateM3Dashboard()
    dashboard.generate_dashboard()