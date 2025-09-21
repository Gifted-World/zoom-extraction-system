#!/usr/bin/env python3
"""
Enhanced M3 Dashboard with Course Dropdowns and Attendance Matrix
Shows roster participants with session-by-session attendance and cumulative rates.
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
from app.services.m3_detector import M3SessionDetector

class EnhancedM3Dashboard:
    def __init__(self):
        # Setup Google Sheets API
        self.creds = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
        )
        self.service = build('sheets', 'v4', credentials=self.creds)

        # Sheet IDs
        self.attendance_sheet_id = '1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8'
        self.registration_sheet_id = '1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA'

        # Initialize M3 detector
        self.m3_detector = M3SessionDetector()

        # Course mapping
        self.course_mapping = {
            'Pri Math': 'Primary Math participants',
            'MS Math': 'Middle school Math participants',
            'Pri Science': 'Primary Science participants',
            'MS Science': 'MS Science participants'
        }

    def get_schedules(self) -> Dict:
        """Get planned schedules for Math and Science courses."""
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.registration_sheet_id,
            range='Schedules!A1:Z50'
        ).execute()

        values = result.get('values', [])
        schedules = {'Math': [], 'Science': []}

        current_subject = None
        for row in values:
            if not row:
                continue

            if 'Math Teacher Training Schedule' in str(row[0]):
                current_subject = 'Math'
                continue
            elif 'Science Teacher Training Schedule' in str(row[0]):
                current_subject = 'Science'
                continue

            # Look for date rows
            if current_subject and len(row) >= 4 and row[0] not in ['Date', '']:
                try:
                    # Parse date from DD-MMM-YYYY format
                    date_str = row[0]
                    if '-' in date_str:
                        # Convert to YYYY-MM-DD format
                        day, month, year = date_str.split('-')
                        months = {'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12', 'Jan': '01', 'Feb': '02'}
                        if month in months:
                            formatted_date = f"{year}-{months[month]}-{day.zfill(2)}"
                            schedules[current_subject].append({
                                'date': formatted_date,
                                'original_date': date_str,
                                'day': row[1] if len(row) > 1 else '',
                                'primary_time': row[2] if len(row) > 2 else '',
                                'ms_time': row[3] if len(row) > 3 else ''
                            })
                except:
                    pass

        return schedules

    def get_roster_participants(self, course_code: str) -> List[Dict]:
        """Get registered participants for a course."""
        sheet_name = self.course_mapping.get(course_code, '')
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
            headers = values[0]

            for row in values[1:]:
                if len(row) >= 2:
                    participants.append({
                        'email': row[0] if len(row) > 0 else '',
                        'name': row[1] if len(row) > 1 else '',
                        'phone': row[2] if len(row) > 2 else '',
                        'school': row[3] if len(row) > 3 else '',
                        'course': row[4] if len(row) > 4 else ''
                    })

            return participants
        except Exception as e:
            print(f"Error getting roster for {course_code}: {e}")
            return []

    def get_attendance_data(self) -> pd.DataFrame:
        """Get attendance data from consolidated sheet."""
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.attendance_sheet_id,
            range='Sheet1'
        ).execute()

        values = result.get('values', [])
        if not values:
            return pd.DataFrame()

        df = pd.DataFrame(values[1:], columns=values[0])

        # Filter for M3 sessions from Sep 13 onwards
        m3_mask = df['Meeting Topic'].str.contains('M3|Misconception', case=False, na=False)
        m3_df = df[m3_mask]
        sep13_plus = m3_df[m3_df['Meeting Date'] >= '2025-09-13']

        return sep13_plus

    def create_attendance_matrix(self, course_code: str, roster: List[Dict],
                                attendance_df: pd.DataFrame, schedules: List[Dict]) -> str:
        """Create attendance matrix HTML for a course."""

        # Get attendance data for this course
        course_attendance = []
        for _, row in attendance_df.iterrows():
            topic = row['Meeting Topic']
            m3_info = self.m3_detector.detect_m3_session(topic)
            if m3_info.is_m3 and m3_info.subject == course_code:
                course_attendance.append({
                    'date': row['Meeting Date'],
                    'participant_name': row['Participant Name'],
                    'participant_email': row['Participant Email'],
                    'topic': topic,
                    'duration': row.get('Participant Duration (seconds)', '0')
                })

        # Create attendance lookup
        attendance_lookup = {}
        for att in course_attendance:
            key = f"{att['participant_email']}_{att['date']}"
            attendance_lookup[key] = att

        # Determine which dates have sessions vs scheduled
        attended_dates = sorted(set(att['date'] for att in course_attendance))
        scheduled_dates = [s['date'] for s in schedules if s['date'] >= '2025-09-13']

        # Combine and sort all relevant dates
        all_dates = sorted(set(attended_dates + scheduled_dates))

        # Create HTML table
        html = f'''
        <div class="course-section" id="course-{course_code}" style="display: none;">
            <div class="course-header">
                <h2>📊 {course_code} - Attendance Matrix</h2>
                <p><strong>Registered Participants:</strong> {len(roster)} | <strong>Sessions to Date:</strong> {len(attended_dates)}</p>
            </div>

            <div class="attendance-matrix">
                <table class="matrix-table">
                    <thead>
                        <tr>
                            <th class="participant-col">Participant</th>
                            <th class="email-col">Email</th>
                            <th class="school-col">School</th>'''

        # Add date columns
        for date in all_dates:
            # Clean date string (remove time if present)
            clean_date = date.split('T')[0] if 'T' in date else date
            try:
                date_display = datetime.strptime(clean_date, '%Y-%m-%d').strftime('%m/%d')
            except:
                date_display = clean_date
            is_past = date in attended_dates
            status_class = 'session-happened' if is_past else 'session-scheduled'
            html += f'<th class="date-col {status_class}">{date_display}</th>'

        html += '''<th class="cumulative-col">Attendance Rate</th>
                        </tr>
                    </thead>
                    <tbody>'''

        # Add participant rows
        for participant in roster:
            name = participant['name']
            email = participant['email']
            school = participant['school']

            # Calculate attendance for this participant
            attended_sessions = 0
            total_sessions = len(attended_dates)

            html += f'''
                        <tr>
                            <td class="participant-name">{name}</td>
                            <td class="participant-email">{email}</td>
                            <td class="participant-school">{school}</td>'''

            # Add attendance status for each date
            for date in all_dates:
                key = f"{email}_{date}"
                if date in attended_dates:
                    # Session happened - check attendance
                    if key in attendance_lookup:
                        attended_sessions += 1
                        duration = attendance_lookup[key].get('duration', '0')
                        html += '<td class="attended">✅</td>'
                    else:
                        html += '<td class="absent">❌</td>'
                else:
                    # Future session
                    html += '<td class="future">⏳</td>'

            # Calculate and add cumulative attendance rate
            rate = (attended_sessions / total_sessions * 100) if total_sessions > 0 else 0
            rate_class = 'high' if rate >= 80 else 'medium' if rate >= 60 else 'low'
            html += f'<td class="attendance-rate {rate_class}">{rate:.0f}%</td>'
            html += '</tr>'

        html += '''
                    </tbody>
                </table>
            </div>
        </div>'''

        return html

    def generate_dashboard(self):
        """Generate the complete enhanced M3 dashboard."""
        print("Generating Enhanced M3 Dashboard...")

        # Get data
        schedules = self.get_schedules()
        attendance_df = self.get_attendance_data()

        print(f"Found {len(attendance_df)} M3 attendance records from Sep 13+")

        # Generate course sections
        course_sections = []
        total_participants = 0

        for course_code in ['Pri Math', 'MS Math', 'Pri Science', 'MS Science']:
            roster = self.get_roster_participants(course_code)
            total_participants += len(roster)

            # Determine which schedule to use
            subject = 'Math' if 'Math' in course_code else 'Science'
            course_schedules = schedules.get(subject, [])

            matrix_html = self.create_attendance_matrix(
                course_code, roster, attendance_df, course_schedules
            )
            course_sections.append(matrix_html)

            print(f"{course_code}: {len(roster)} registered participants")

        # Create complete HTML dashboard
        html_content = f'''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>M3 Sep 2025 - Enhanced Attendance Dashboard</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f5f5; }}
        .container {{ max-width: 1400px; margin: 0 auto; padding: 20px; }}

        .header {{ background: white; padding: 30px; border-radius: 10px; text-align: center; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .header h1 {{ color: #667eea; margin-bottom: 10px; }}

        .controls {{ background: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .course-selector select {{ width: 100%; padding: 12px; border: 2px solid #ddd; border-radius: 5px; font-size: 16px; }}

        .stats {{ display: flex; gap: 20px; margin-bottom: 20px; }}
        .stat-card {{ background: white; padding: 20px; border-radius: 10px; text-align: center; flex: 1; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .stat-card h3 {{ font-size: 2.5em; color: #667eea; margin: 0; }}

        .course-section {{ background: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .course-header {{ margin-bottom: 20px; padding: 20px; background: #f8f9fa; border-radius: 5px; }}
        .course-header h2 {{ color: #333; margin-bottom: 10px; }}

        .attendance-matrix {{ overflow-x: auto; }}
        .matrix-table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
        .matrix-table th, .matrix-table td {{ padding: 8px; border: 1px solid #ddd; text-align: center; }}
        .matrix-table th {{ background: #f8f9fa; font-weight: bold; position: sticky; top: 0; }}

        .participant-col {{ min-width: 150px; text-align: left !important; }}
        .email-col {{ min-width: 180px; text-align: left !important; }}
        .school-col {{ min-width: 120px; text-align: left !important; }}
        .date-col {{ min-width: 60px; }}
        .cumulative-col {{ min-width: 80px; }}

        .session-happened {{ background: #e8f5e8; }}
        .session-scheduled {{ background: #e8f4f8; }}

        .attended {{ background: #d4edda; color: #155724; font-weight: bold; }}
        .absent {{ background: #f8d7da; color: #721c24; font-weight: bold; }}
        .future {{ background: #f0f0f0; color: #666; }}

        .attendance-rate.high {{ background: #d4edda; color: #155724; font-weight: bold; }}
        .attendance-rate.medium {{ background: #fff3cd; color: #856404; font-weight: bold; }}
        .attendance-rate.low {{ background: #f8d7da; color: #721c24; font-weight: bold; }}

        .no-selection {{ padding: 60px; text-align: center; color: #666; }}

        @media (max-width: 768px) {{
            .stats {{ flex-direction: column; }}
            .matrix-table {{ font-size: 12px; }}
            .matrix-table th, .matrix-table td {{ padding: 4px; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📚 M3 Sep 2025 - Enhanced Attendance Dashboard</h1>
            <p>My Misconception Mentor | September 2025 Edition</p>
            <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>

        <div class="stats">
            <div class="stat-card">
                <h3>4</h3>
                <p>M3 Courses</p>
            </div>
            <div class="stat-card">
                <h3>{total_participants}</h3>
                <p>Registered Participants</p>
            </div>
            <div class="stat-card">
                <h3>{len(attendance_df)}</h3>
                <p>Attendance Records</p>
            </div>
            <div class="stat-card">
                <h3>LIVE</h3>
                <p>Data Status</p>
            </div>
        </div>

        <div class="controls">
            <div class="course-selector">
                <label for="courseSelect">Select M3 Course to View Attendance Matrix:</label>
                <select id="courseSelect" onchange="showCourse(this.value)">
                    <option value="">Choose a course...</option>
                    <option value="Pri Math">Primary Mathematics</option>
                    <option value="MS Math">Middle School Mathematics</option>
                    <option value="Pri Science">Primary Science</option>
                    <option value="MS Science">Middle School Science</option>
                </select>
            </div>
        </div>

        <div id="course-content">
            {''.join(course_sections)}

            <div id="no-selection" class="no-selection">
                <h3>👆 Select a course above to view detailed attendance matrix</h3>
                <p>• ✅ = Attended session<br>• ❌ = Absent from session<br>• ⏳ = Future scheduled session</p>
            </div>
        </div>
    </div>

    <script>
        function showCourse(courseCode) {{
            // Hide all course sections
            const sections = document.querySelectorAll('.course-section');
            sections.forEach(section => section.style.display = 'none');

            // Hide/show no selection message
            const noSelection = document.getElementById('no-selection');

            if (courseCode === '') {{
                noSelection.style.display = 'block';
                return;
            }}

            noSelection.style.display = 'none';

            // Show selected course
            const selectedSection = document.getElementById('course-' + courseCode);
            if (selectedSection) {{
                selectedSection.style.display = 'block';
            }}
        }}

        // Initialize
        document.addEventListener('DOMContentLoaded', function() {{
            console.log('Enhanced M3 Dashboard loaded');
        }});
    </script>
</body>
</html>'''

        # Save dashboard
        output_file = 'enhanced_m3_dashboard.html'
        with open(output_file, 'w') as f:
            f.write(html_content)

        print(f"✅ Enhanced M3 Dashboard saved to: {output_file}")
        return output_file

def main():
    dashboard = EnhancedM3Dashboard()
    dashboard.generate_dashboard()

if __name__ == "__main__":
    main()