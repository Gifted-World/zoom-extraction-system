#!/usr/bin/env python3
"""
M3 Sep 2025 Dashboard - FIXED VERSION
Shows Sep 13 actual sessions + future M3 Sep 2025 scheduled sessions with proper participant rosters.
"""

import os
import sys
import pandas as pd
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build
from typing import Dict, List

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class M3Sep2025Dashboard:
    def __init__(self):
        self.attendance_sheet_id = '1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8'
        self.registration_sheet_id = '1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA'

        # Setup Google Sheets API
        creds = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
        )
        self.service = build('sheets', 'v4', credentials=creds)

    def get_sep13_sessions(self) -> Dict[str, List[Dict]]:
        """Get Sep 13 M3 sessions - the only actual M3 Sep 2025 sessions so far."""
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.attendance_sheet_id,
            range='Sheet1'
        ).execute()

        values = result.get('values', [])
        if not values:
            return {}

        df = pd.DataFrame(values[1:], columns=values[0])

        # Filter for Sep 13 sessions only
        sep13_sessions = df[df['Meeting Date'] == '2025-09-13']

        courses = {}
        for _, row in sep13_sessions.iterrows():
            topic = row['Meeting Topic']

            # Map to M3 Sep 2025 course names
            if 'Primary' in topic or 'Maths (Primary' in topic:
                course_key = 'Pri Math'
            elif 'Middle School' in topic or 'Math Teacher Training (Middle School)' in topic:
                course_key = 'MS Math'
            else:
                continue  # Skip non-M3 Sep 2025 sessions

            if course_key not in courses:
                courses[course_key] = []

            courses[course_key].append({
                'date': row['Meeting Date'],
                'participant_name': row['Participant Name'],
                'participant_email': row['Participant Email'],
                'topic': topic,
                'duration': row.get('Participant Duration (seconds)', '0')
            })

        return courses

    def get_m3_schedules(self) -> Dict[str, List[str]]:
        """Get M3 Sep 2025 session schedules - hardcoded from documented schedules."""
        # From CLAUDE.md and Registration Sheet
        math_dates = ['2025-09-13', '2025-09-27', '2025-10-25', '2025-11-08', '2025-11-22', '2025-12-06', '2026-01-03', '2026-01-17']
        science_dates = ['2025-09-20', '2025-10-11', '2025-11-01', '2025-11-15', '2025-11-29', '2026-01-10', '2026-01-31', '2026-02-14']

        return {
            'Pri Math': math_dates,
            'MS Math': math_dates,
            'Pri Science': science_dates,
            'MS Science': science_dates
        }

    def get_registered_participants(self, course: str) -> List[Dict]:
        """Get registered participants for M3 Sep 2025 course."""
        sheet_map = {
            'Pri Math': 'Primary Math participants',
            'MS Math': 'Middle school Math participants',
            'Pri Science': 'Primary Science participants',
            'MS Science': 'MS Science participants'
        }
        sheet_name = sheet_map.get(course, '')

        if not sheet_name:
            return []

        try:
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.registration_sheet_id,
                range=f'{sheet_name}!A:F'
            ).execute()

            values = result.get('values', [])
            if len(values) < 2:
                return []

            participants = []
            for row in values[1:]:  # Skip header
                if len(row) >= 2 and row[0] and row[1]:  # Must have email and name
                    participants.append({
                        'email': row[0].strip(),
                        'name': row[1].strip(),
                        'phone': row[2].strip() if len(row) > 2 else '',
                        'school': row[3].strip() if len(row) > 3 else '',
                    })

            return participants
        except Exception as e:
            print(f"Error getting participants for {course}: {e}")
            return []

    def fuzzy_name_match(self, name1: str, name2: str) -> bool:
        """Check if two names are likely the same person (handles different email scenarios)."""
        # Normalize names
        n1 = name1.lower().strip()
        n2 = name2.lower().strip()

        if n1 == n2:
            return True

        # Split into parts and check overlap
        parts1 = set(n1.split())
        parts2 = set(n2.split())

        # If they share 2+ name parts, likely same person
        if len(parts1.intersection(parts2)) >= 2:
            return True

        # Check for partial matches (e.g., "Shreya Katagade" matches "Shreya")
        for p1 in parts1:
            for p2 in parts2:
                if len(p1) >= 4 and len(p2) >= 4 and (p1 in p2 or p2 in p1):
                    return True

        return False

    def generate_course_matrix(self, course: str, actual_data: List[Dict],
                              schedule_dates: List[str], registered: List[Dict]) -> str:
        """Generate attendance matrix for M3 Sep 2025 course."""

        if not registered:
            return f'<div class="no-data">No registered participants found for {course}</div>'

        if not schedule_dates:
            return f'<div class="no-data">No scheduled sessions found for {course}</div>'

        # Create attendance lookup (email-based)
        attendance_lookup = {}
        for record in actual_data:
            key = f"{record['participant_email']}_{record['date']}"
            attendance_lookup[key] = record

        # Create name-based attendance lookup for smart matching
        name_attendance_lookup = {}
        for record in actual_data:
            key = f"{record['participant_name']}_{record['date']}"
            name_attendance_lookup[key] = record

        # Determine which dates are actual vs future
        actual_dates = sorted(set(record['date'] for record in actual_data))
        all_dates = sorted(schedule_dates)

        # Generate HTML
        html = f'''
        <div class="course-section" id="course-{course.replace(' ', '')}" style="display: none;">
            <div class="course-header">
                <h2>📊 {course} - M3 Sep 2025 Attendance Matrix</h2>
                <p><strong>Registered Participants:</strong> {len(registered)} | <strong>Sessions Completed:</strong> {len(actual_dates)} of {len(all_dates)}</p>
            </div>

            <div class="attendance-matrix">
                <table class="matrix-table">
                    <thead>
                        <tr>
                            <th class="serial-col">#</th>
                            <th class="participant-col">Participant</th>
                            <th class="email-col">Email</th>
                            <th class="school-col">School</th>'''

        # Add date columns
        for date in all_dates:
            try:
                date_display = datetime.strptime(date, '%Y-%m-%d').strftime('%m/%d')
            except:
                date_display = date

            is_actual = date in actual_dates
            status_class = 'session-happened' if is_actual else 'session-scheduled'
            html += f'<th class="date-col {status_class}">{date_display}</th>'

        html += '''
                            <th class="attendance-col">Attendance</th>
                        </tr>
                    </thead>
                    <tbody>'''

        # Add participant rows
        for i, participant in enumerate(registered, 1):
            if not participant['name'] or not participant['email']:
                continue

            html += f'''
                        <tr>
                            <td class="serial-number">{i}</td>
                            <td class="participant-name" title="{participant['name']}">{participant['name']}</td>
                            <td class="participant-email" title="{participant['email']}">{participant['email']}</td>
                            <td class="school-name" title="{participant['school']}">{participant['school']}</td>'''

            # Add attendance cells and calculate cumulative attendance
            attended_count = 0
            total_sessions = len(actual_dates)

            for date in all_dates:
                key = f"{participant['email']}_{date}"
                is_actual = date in actual_dates

                if is_actual:
                    if key in attendance_lookup:
                        html += '<td class="attendance-cell attended">✅</td>'
                        attended_count += 1
                    else:
                        # Check for name-based match for absentees
                        name_matched = False
                        for record in actual_data:
                            if record['date'] == date and self.fuzzy_name_match(participant['name'], record['participant_name']):
                                html += '<td class="attendance-cell attended">✅</td>'
                                attended_count += 1
                                name_matched = True
                                break

                        if not name_matched:
                            html += '<td class="attendance-cell absent">❌</td>'
                else:
                    html += '<td class="attendance-cell scheduled">⚪</td>'

            # Add cumulative attendance
            if total_sessions > 0:
                attendance_rate = (attended_count / total_sessions) * 100
                html += f'<td class="attendance-col">{attended_count}/{total_sessions} ({attendance_rate:.0f}%)</td>'
            else:
                html += '<td class="attendance-col">0/0 (0%)</td>'

            html += '</tr>'

        html += '''
                    </tbody>
                </table>
            </div>
        </div>'''

        return html

    def generate_dashboard(self):
        """Generate the M3 Sep 2025 dashboard."""
        print("Generating M3 Sep 2025 Dashboard (FIXED)...")

        # Get data
        actual_sessions = self.get_sep13_sessions()
        m3_schedules = self.get_m3_schedules()

        print(f"Found actual sessions: {list(actual_sessions.keys())}")
        print(f"M3 course schedules: {list(m3_schedules.keys())}")

        # Calculate statistics
        all_courses = sorted(set(list(actual_sessions.keys()) + list(m3_schedules.keys())))
        total_courses = len(all_courses)

        all_participants = set()
        for course_data in actual_sessions.values():
            for record in course_data:
                all_participants.add(record['participant_email'])

        total_attendance_records = sum(len(course_data) for course_data in actual_sessions.values())

        # Generate course options and matrices
        course_options = ""
        course_matrices = ""

        for course in all_courses:
            course_options += f'<option value="{course.replace(" ", "")}">{course}</option>'

            actual_data = actual_sessions.get(course, [])
            schedule_dates = m3_schedules.get(course, [])
            registered_participants = self.get_registered_participants(course)

            print(f"{course}: {len(registered_participants)} registered, {len(actual_data)} actual attendees")

            course_matrices += self.generate_course_matrix(
                course, actual_data, schedule_dates, registered_participants
            )

        # Create complete dashboard
        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>M3 Sep 2025 - Attendance Dashboard (FIXED)</title>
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
        .serial-col {{ width: 40px; text-align: center; }}
        .participant-col {{ width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
        .email-col {{ width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
        .school-col {{ width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
        .attendance-col {{ width: 80px; text-align: center; font-weight: bold; }}
        .date-col {{ width: 80px; text-align: center; }}
        .session-happened {{ background: #e8f5e8; }}
        .session-scheduled {{ background: #fff3cd; }}
        .attendance-cell {{ text-align: center; font-size: 18px; }}
        .attended {{ background: #d4edda; }}
        .absent {{ background: #f8d7da; }}
        .scheduled {{ background: #fff3cd; }}
        .legend {{ margin: 20px 0; padding: 15px; background: white; border-radius: 8px; }}
        .legend-item {{ display: inline-block; margin-right: 20px; }}
        .no-data {{ text-align: center; padding: 40px; color: #666; background: white; border-radius: 8px; }}
        .info-box {{ background: #d1ecf1; border: 1px solid #bee5eb; border-radius: 8px; padding: 15px; margin: 20px 0; }}
        .success-box {{ background: #d4edda; border: 1px solid #c3e6cb; border-radius: 8px; padding: 15px; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="dashboard-header">
        <h1 class="dashboard-title">📚 M3 Sep 2025 - Attendance Dashboard</h1>
        <p class="dashboard-subtitle">My Misconception Mentor | September 2025 Edition</p>
        <p class="dashboard-subtitle">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>


    <div class="course-selector">
        <label for="courseSelect"><strong>Select M3 Sep 2025 Course to View Attendance Matrix:</strong></label>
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
        <div class="legend-item">• ⚪ = Future scheduled session</div>
        <div class="legend-item">• Green headers = Sessions that occurred</div>
        <div class="legend-item">• Yellow headers = Scheduled sessions</div>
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
        output_file = 'm3_sep2025_dashboard.html'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)

        print(f"✅ M3 Sep 2025 dashboard (FIXED) generated: {output_file}")
        return output_file

if __name__ == "__main__":
    dashboard = M3Sep2025Dashboard()
    dashboard.generate_dashboard()