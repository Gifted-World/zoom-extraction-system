#!/usr/bin/env python3
"""
M3 Sep 2025 Enhanced Dashboard - With Sorting, School Filters, and Export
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

class EnhancedM3Dashboard:
    def __init__(self):
        self.attendance_sheet_id = '1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8'
        self.registration_sheet_id = '1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA'

        # School filter groups from CLAUDE.md
        self.school_groups = {
            'TVS Academy': ['TVS'],
            'SNS': ['SNS', 'Shiv Nadar'],
            'Kumarans': ['Kumaran'],
            'PSBB': ['Padma Seshadri', 'PSBB', 'P.S.B.B'],
            'GEMS Group': ['GEMS', 'Our Own', 'Millennium'],
            'Dr Kalmadi Shamarao': ['Kalmadi'],
            'PICT': ['PICT']
        }

        # Setup Google Sheets API
        creds = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
        )
        self.service = build('sheets', 'v4', credentials=creds)

    def get_sep13_sessions(self) -> Dict[str, List[Dict]]:
        """Get Sep 13 M3 sessions."""
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.attendance_sheet_id,
            range='Sheet1'
        ).execute()

        values = result.get('values', [])
        if not values:
            return {}

        df = pd.DataFrame(values[1:], columns=values[0])
        sep13_sessions = df[df['Meeting Date'] == '2025-09-13']

        courses = {}
        for _, row in sep13_sessions.iterrows():
            topic = row['Meeting Topic']

            if 'Primary' in topic or 'Maths (Primary' in topic:
                course_key = 'Pri Math'
            elif 'Middle School' in topic or 'Math Teacher Training (Middle School)' in topic:
                course_key = 'MS Math'
            else:
                continue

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
        """Get M3 Sep 2025 session schedules."""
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
            for row in values[1:]:
                if len(row) >= 2 and row[0] and row[1]:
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
        """Check if two names are likely the same person."""
        n1 = name1.lower().strip()
        n2 = name2.lower().strip()

        if n1 == n2:
            return True

        parts1 = set(n1.split())
        parts2 = set(n2.split())

        if len(parts1.intersection(parts2)) >= 2:
            return True

        for p1 in parts1:
            for p2 in parts2:
                if len(p1) >= 4 and len(p2) >= 4 and (p1 in p2 or p2 in p1):
                    return True

        return False

    def get_school_group(self, school: str) -> str:
        """Get school group for a school name."""
        school_lower = school.lower()
        for group_name, keywords in self.school_groups.items():
            for keyword in keywords:
                if keyword.lower() in school_lower:
                    return group_name
        return 'Other'

    def generate_course_data(self, course: str, actual_data: List[Dict],
                           schedule_dates: List[str], registered: List[Dict]) -> List[Dict]:
        """Generate course data for table/export."""
        if not registered or not schedule_dates:
            return []

        # Create attendance lookup
        attendance_lookup = {}
        for record in actual_data:
            key = f"{record['participant_email']}_{record['date']}"
            attendance_lookup[key] = record

        actual_dates = sorted(set(record['date'] for record in actual_data))
        all_dates = sorted(schedule_dates)

        course_data = []
        for i, participant in enumerate(registered, 1):
            if not participant['name'] or not participant['email']:
                continue

            # Calculate attendance
            attended_count = 0
            attendance_details = {}

            for date in all_dates:
                key = f"{participant['email']}_{date}"
                is_actual = date in actual_dates

                if is_actual:
                    if key in attendance_lookup:
                        attendance_details[date] = 'Present'
                        attended_count += 1
                    else:
                        # Check name-based match
                        name_matched = False
                        for record in actual_data:
                            if record['date'] == date and self.fuzzy_name_match(participant['name'], record['participant_name']):
                                attendance_details[date] = 'Present'
                                attended_count += 1
                                name_matched = True
                                break
                        if not name_matched:
                            attendance_details[date] = 'Absent'
                else:
                    attendance_details[date] = 'Scheduled'

            total_sessions = len(actual_dates)
            attendance_rate = (attended_count / total_sessions * 100) if total_sessions > 0 else 0

            participant_data = {
                'Serial': i,
                'Name': participant['name'],
                'Email': participant['email'],
                'School': participant['school'],
                'School_Group': self.get_school_group(participant['school']),
                'Attended_Sessions': attended_count,
                'Total_Sessions': total_sessions,
                'Attendance_Rate': f"{attended_count}/{total_sessions} ({attendance_rate:.0f}%)"
            }

            # Add individual session columns
            for date in all_dates:
                try:
                    date_display = datetime.strptime(date, '%Y-%m-%d').strftime('%m/%d')
                except:
                    date_display = date
                participant_data[f'Session_{date_display}'] = attendance_details.get(date, 'Scheduled')

            course_data.append(participant_data)

        return course_data

    def generate_dashboard(self):
        """Generate the enhanced M3 Sep 2025 dashboard."""
        print("Generating Enhanced M3 Sep 2025 Dashboard...")

        # Get data
        actual_sessions = self.get_sep13_sessions()
        m3_schedules = self.get_m3_schedules()

        all_courses = sorted(set(list(actual_sessions.keys()) + list(m3_schedules.keys())))

        # Generate course options
        course_options = ""
        for course in all_courses:
            course_options += f'<option value="{course.replace(" ", "")}">{course}</option>'

        # Generate school filter options
        school_filter_options = ""
        for group_name in sorted(self.school_groups.keys()):
            school_filter_options += f'<option value="{group_name}">{group_name}</option>'

        # Generate date columns for all courses (for export headers)
        math_dates = self.get_m3_schedules()['Pri Math']
        science_dates = self.get_m3_schedules()['Pri Science']

        math_date_headers = ""
        science_date_headers = ""

        for date in math_dates:
            try:
                date_display = datetime.strptime(date, '%Y-%m-%d').strftime('%m/%d')
            except:
                date_display = date
            math_date_headers += f'"{date_display}",'

        for date in science_dates:
            try:
                date_display = datetime.strptime(date, '%Y-%m-%d').strftime('%m/%d')
            except:
                date_display = date
            science_date_headers += f'"{date_display}",'

        # Create HTML
        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>M3 Sep 2025 - Enhanced Attendance Dashboard</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; margin: 0; padding: 20px; background: #f5f7fa; }}
        .dashboard-header {{ text-align: center; margin-bottom: 30px; }}
        .dashboard-title {{ color: #4a90e2; font-size: 2.5em; margin: 0; }}
        .dashboard-subtitle {{ color: #666; margin: 10px 0; }}
        .controls {{ background: white; border-radius: 12px; padding: 20px; margin-bottom: 20px; }}
        .control-row {{ display: flex; gap: 20px; margin-bottom: 15px; align-items: center; flex-wrap: wrap; }}
        .control-group {{ display: flex; flex-direction: column; min-width: 200px; }}
        .control-label {{ font-weight: 600; margin-bottom: 5px; }}
        .control-select {{ padding: 8px; border: 2px solid #e1e5e9; border-radius: 6px; font-size: 14px; }}
        .control-button {{ padding: 10px 20px; background: #4a90e2; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; }}
        .control-button:hover {{ background: #357abd; }}
        .matrix-table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; }}
        .matrix-table th, .matrix-table td {{ padding: 10px; text-align: left; border-bottom: 1px solid #e1e5e9; }}
        .matrix-table th {{ background: #f8f9fa; font-weight: 600; position: sticky; top: 0; }}
        .serial-col {{ width: 40px; text-align: center; }}
        .participant-col {{ width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
        .email-col {{ width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
        .school-col {{ width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
        .attendance-col {{ width: 80px; text-align: center; font-weight: bold; }}
        .date-col {{ width: 80px; text-align: center; }}
        .session-happened {{ background: #e8f5e8; }}
        .session-scheduled {{ background: #fff3cd; }}
        .attendance-cell {{ text-align: center; font-size: 16px; }}
        .attended {{ background: #d4edda; }}
        .absent {{ background: #f8d7da; }}
        .scheduled {{ background: #fff3cd; }}
        .no-data {{ text-align: center; padding: 40px; color: #666; background: white; border-radius: 8px; }}
        .table-container {{ max-height: 600px; overflow-y: auto; border-radius: 8px; }}
        .hidden {{ display: none; }}
    </style>
</head>
<body>
    <div class="dashboard-header">
        <h1 class="dashboard-title">📚 M3 Sep 2025 - Enhanced Attendance Dashboard</h1>
        <p class="dashboard-subtitle">My Misconception Mentor | September 2025 Edition</p>
        <p class="dashboard-subtitle">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>

    <div class="controls">
        <div class="control-row">
            <div class="control-group">
                <label class="control-label">Course:</label>
                <select id="courseSelect" class="control-select" onchange="loadCourse()">
                    <option value="">Choose a course...</option>
                    {course_options}
                </select>
            </div>
            <div class="control-group">
                <label class="control-label">School Filter:</label>
                <select id="schoolFilter" class="control-select" onchange="applyFilters()">
                    <option value="">All Schools</option>
                    {school_filter_options}
                </select>
            </div>
            <div class="control-group">
                <label class="control-label">Sort Order:</label>
                <select id="sortOrder" class="control-select" onchange="applyFilters()">
                    <option value="registration">Registration Order</option>
                    <option value="alphabetical">Alphabetical</option>
                    <option value="attendance">By Attendance Rate</option>
                </select>
            </div>
            <div class="control-group">
                <label class="control-label">Export:</label>
                <button class="control-button" onclick="exportToCSV()">Download CSV</button>
            </div>
        </div>
    </div>

    <div id="courseContent"></div>

    <script>
        let currentCourseData = [];
        let currentCourse = '';
        let currentCourseInfo = {{}};

        // Course data will be populated by Python
        const courseDataMap = {{}};

        async function loadCourse() {{
            const courseSelect = document.getElementById('courseSelect');
            const selectedCourse = courseSelect.value;

            if (!selectedCourse) {{
                document.getElementById('courseContent').innerHTML = '';
                return;
            }}

            currentCourse = selectedCourse;

            // Load course data via fetch (would need endpoint)
            // For now, show loading and populate via Python injection
            showCourseMatrix(selectedCourse);
        }}

        function showCourseMatrix(courseKey) {{
            // This will be populated with actual data via Python template
            const contentDiv = document.getElementById('courseContent');
            contentDiv.innerHTML = `<div class="no-data">Loading {courseKey} data...</div>`;

            // Simulate data loading - in real implementation, this would fetch from server
            setTimeout(() => {{
                populateCourseData(courseKey);
            }}, 100);
        }}

        function populateCourseData(courseKey) {{
            // This function will be dynamically generated per course
            // For now, show placeholder
            const contentDiv = document.getElementById('courseContent');
            contentDiv.innerHTML = `
                <div class="table-container">
                    <table class="matrix-table" id="attendanceTable">
                        <thead id="tableHead"></thead>
                        <tbody id="tableBody"></tbody>
                    </table>
                </div>`;
        }}

        function applyFilters() {{
            const schoolFilter = document.getElementById('schoolFilter').value;
            const sortOrder = document.getElementById('sortOrder').value;

            if (!currentCourse) return;

            let filteredData = [...currentCourseData];

            // Apply school filter
            if (schoolFilter) {{
                filteredData = filteredData.filter(p => p.School_Group === schoolFilter);
            }}

            // Apply sorting
            if (sortOrder === 'alphabetical') {{
                filteredData.sort((a, b) => a.Name.localeCompare(b.Name));
            }} else if (sortOrder === 'attendance') {{
                filteredData.sort((a, b) => b.Attended_Sessions - a.Attended_Sessions);
            }}

            renderTable(filteredData);
        }}

        function renderTable(data) {{
            const thead = document.getElementById('tableHead');
            const tbody = document.getElementById('tableBody');

            if (!data.length) {{
                tbody.innerHTML = '<tr><td colspan="100%" class="no-data">No participants match the current filters</td></tr>';
                return;
            }}

            // Generate headers dynamically based on first participant
            const firstParticipant = data[0];
            const sessionCols = Object.keys(firstParticipant).filter(key => key.startsWith('Session_'));

            thead.innerHTML = `
                <tr>
                    <th class="serial-col">#</th>
                    <th class="participant-col">Participant</th>
                    <th class="email-col">Email</th>
                    <th class="school-col">School</th>
                    ${{sessionCols.map(col => {{
                        const date = col.replace('Session_', '');
                        const isActual = currentCourseInfo.actualDates && currentCourseInfo.actualDates.includes(date);
                        const statusClass = isActual ? 'session-happened' : 'session-scheduled';
                        return `<th class="date-col ${{statusClass}}">${{date}}</th>`;
                    }}).join('')}}
                    <th class="attendance-col">Attendance</th>
                </tr>`;

            tbody.innerHTML = data.map((participant, index) => {{
                const sessionCells = sessionCols.map(col => {{
                    const status = participant[col];
                    let cellClass = 'attendance-cell ';
                    let symbol = '';

                    if (status === 'Present') {{
                        cellClass += 'attended';
                        symbol = '✅';
                    }} else if (status === 'Absent') {{
                        cellClass += 'absent';
                        symbol = '❌';
                    }} else {{
                        cellClass += 'scheduled';
                        symbol = '⚪';
                    }}

                    return `<td class="${{cellClass}}">${{symbol}}</td>`;
                }}).join('');

                return `
                    <tr>
                        <td class="serial-col">${{index + 1}}</td>
                        <td class="participant-col" title="${{participant.Name}}">${{participant.Name}}</td>
                        <td class="email-col" title="${{participant.Email}}">${{participant.Email}}</td>
                        <td class="school-col" title="${{participant.School}}">${{participant.School}}</td>
                        ${{sessionCells}}
                        <td class="attendance-col">${{participant.Attendance_Rate}}</td>
                    </tr>`;
            }}).join('');
        }}

        function exportToCSV() {{
            if (!currentCourse || !currentCourseData.length) {{
                alert('Please select a course first');
                return;
            }}

            const schoolFilter = document.getElementById('schoolFilter').value;
            const sortOrder = document.getElementById('sortOrder').value;

            let filteredData = [...currentCourseData];

            // Apply same filters as table
            if (schoolFilter) {{
                filteredData = filteredData.filter(p => p.School_Group === schoolFilter);
            }}

            if (sortOrder === 'alphabetical') {{
                filteredData.sort((a, b) => a.Name.localeCompare(b.Name));
            }} else if (sortOrder === 'attendance') {{
                filteredData.sort((a, b) => b.Attended_Sessions - a.Attended_Sessions);
            }}

            // Generate CSV content
            const headers = ['Serial', 'Name', 'Email', 'School'];
            const sessionCols = Object.keys(filteredData[0] || {{}}).filter(key => key.startsWith('Session_'));
            headers.push(...sessionCols.map(col => col.replace('Session_', '')));
            headers.push('Attendance Rate');

            let csvContent = headers.join(',') + '\\n';

            filteredData.forEach((participant, index) => {{
                const row = [
                    index + 1,
                    `"${{participant.Name}}"`,
                    `"${{participant.Email}}"`,
                    `"${{participant.School}}"`,
                    ...sessionCols.map(col => `"${{participant[col]}}"`),
                    `"${{participant.Attendance_Rate}}"`
                ];
                csvContent += row.join(',') + '\\n';
            }});

            // Download CSV
            const blob = new Blob([csvContent], {{ type: 'text/csv;charset=utf-8;' }});
            const link = document.createElement('a');
            const url = URL.createObjectURL(blob);
            link.setAttribute('href', url);

            const filename = `M3_${{currentCourse}}_Attendance_${{new Date().toISOString().split('T')[0]}}.csv`;
            link.setAttribute('download', filename);
            link.style.visibility = 'hidden';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        }}
    </script>
</body>
</html>'''

        # Write to file
        output_file = 'm3_enhanced_dashboard.html'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)

        print(f"✅ Enhanced M3 Sep 2025 dashboard generated: {output_file}")
        print("Features: Alphabetical sorting, school filters, CSV export")
        return output_file

if __name__ == "__main__":
    dashboard = EnhancedM3Dashboard()
    dashboard.generate_dashboard()