#!/usr/bin/env python3
"""
M3 Sep 2025 Final Dashboard - With all requested features
"""

import os
import sys
import pandas as pd
import json
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build
from typing import Dict, List

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class FinalM3Dashboard:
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
            'PICT': ['PICT'],
            'Sanskriti The Gurukul': ['Sanskriti', 'Gurukul', 'STG']
        }

        # Setup Google Sheets API
        creds = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
        )
        self.service = build('sheets', 'v4', credentials=creds)

    def get_sep13_sessions(self) -> Dict[str, List[Dict]]:
        """Get M3 sessions from Sep 13 and Sep 20."""
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.attendance_sheet_id,
            range='Sheet1'
        ).execute()

        values = result.get('values', [])
        if not values:
            return {}

        df = pd.DataFrame(values[1:], columns=values[0])
        # Include both Sep 13 and Sep 20 sessions
        m3_sessions = df[df['Meeting Date'].isin(['2025-09-13', '2025-09-20'])]

        courses = {}
        for _, row in m3_sessions.iterrows():
            topic = row['Meeting Topic']
            date = row['Meeting Date']

            # Detect course type from topic
            if 'Primary' in topic or 'Maths (Primary' in topic or 'Pri Math' in topic or 'Pri Science' in topic:
                if 'Math' in topic:
                    course_key = 'Pri Math'
                elif 'Science' in topic:
                    course_key = 'Pri Science'
                else:
                    continue
            elif 'Middle School' in topic or 'MS' in topic or 'Math Teacher Training (Middle School)' in topic:
                if 'Math' in topic:
                    course_key = 'MS Math'
                elif 'Science' in topic:
                    course_key = 'MS Science'
                else:
                    continue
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
                           schedule_dates: List[str], registered: List[Dict]) -> Dict:
        """Generate course data for JavaScript."""
        if not registered or not schedule_dates:
            return {'participants': [], 'dates': [], 'actualDates': []}

        # Create attendance lookup
        attendance_lookup = {}
        for record in actual_data:
            key = f"{record['participant_email']}_{record['date']}"
            attendance_lookup[key] = record

        actual_dates = sorted(set(record['date'] for record in actual_data))
        all_dates = sorted(schedule_dates)

        participants_data = []
        for i, participant in enumerate(registered, 1):
            if not participant['name'] or not participant['email']:
                continue

            # Calculate attendance
            attended_count = 0
            sessions = {}

            for date in all_dates:
                key = f"{participant['email']}_{date}"
                is_actual = date in actual_dates

                try:
                    date_display = datetime.strptime(date, '%Y-%m-%d').strftime('%m/%d')
                except:
                    date_display = date

                if is_actual:
                    if key in attendance_lookup:
                        sessions[date_display] = 'Present'
                        attended_count += 1
                    else:
                        # Check name-based match
                        name_matched = False
                        for record in actual_data:
                            if record['date'] == date and self.fuzzy_name_match(participant['name'], record['participant_name']):
                                sessions[date_display] = 'Present'
                                attended_count += 1
                                name_matched = True
                                break
                        if not name_matched:
                            sessions[date_display] = 'Absent'
                else:
                    sessions[date_display] = 'Scheduled'

            total_sessions = len(actual_dates)
            attendance_rate = (attended_count / total_sessions * 100) if total_sessions > 0 else 0

            participant_data = {
                'serial': i,
                'name': participant['name'],
                'email': participant['email'],
                'school': participant['school'],
                'schoolGroup': self.get_school_group(participant['school']),
                'attendedSessions': attended_count,
                'totalSessions': total_sessions,
                'attendanceRate': f"{attended_count}/{total_sessions} ({attendance_rate:.0f}%)",
                'sessions': sessions
            }

            participants_data.append(participant_data)

        # Format dates for display
        date_displays = []
        for date in all_dates:
            try:
                date_display = datetime.strptime(date, '%Y-%m-%d').strftime('%m/%d')
            except:
                date_display = date
            date_displays.append(date_display)

        actual_date_displays = []
        for date in actual_dates:
            try:
                date_display = datetime.strptime(date, '%Y-%m-%d').strftime('%m/%d')
            except:
                date_display = date
            actual_date_displays.append(date_display)

        return {
            'participants': participants_data,
            'dates': date_displays,
            'actualDates': actual_date_displays
        }

    def generate_dashboard(self):
        """Generate the final M3 Sep 2025 dashboard."""
        print("Generating Final M3 Sep 2025 Dashboard...")

        # Get data
        actual_sessions = self.get_sep13_sessions()
        m3_schedules = self.get_m3_schedules()

        all_courses = sorted(set(list(actual_sessions.keys()) + list(m3_schedules.keys())))

        # Collect all unique schools across all courses
        all_schools = set()
        for course in all_courses:
            registered_participants = self.get_registered_participants(course)
            for participant in registered_participants:
                if participant.get('school'):
                    all_schools.add(participant['school'].strip())

        # Generate course data
        course_data_js = {}
        for course in all_courses:
            actual_data = actual_sessions.get(course, [])
            schedule_dates = m3_schedules.get(course, [])
            registered_participants = self.get_registered_participants(course)

            course_data_js[course.replace(' ', '')] = self.generate_course_data(
                course, actual_data, schedule_dates, registered_participants
            )

        # Generate course options
        course_options = ""
        for course in all_courses:
            course_options += f'<option value="{course.replace(" ", "")}">{course}</option>'

        # Generate school filter options
        school_filter_options = ""

        # Add school group filters
        for group_name in sorted(self.school_groups.keys()):
            school_filter_options += f'<option value="GROUP:{group_name}">{group_name} (Group)</option>'

        # Add individual schools that don't belong to any group
        ungrouped_schools = []
        for school in sorted(all_schools):
            if school and self.get_school_group(school) == 'Other':
                ungrouped_schools.append(school)

        if ungrouped_schools:
            school_filter_options += '<option disabled>── Individual Schools ──</option>'
            for school in ungrouped_schools:
                school_filter_options += f'<option value="SCHOOL:{school}">{school}</option>'

        # Create HTML
        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>M3 Sep 2025 - Attendance Dashboard</title>
    <style>
        /* WordPress theme override - strongest possible selectors */
        html body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; margin: 0 !important; padding: 20px !important; background: #f5f7fa !important; }}

        /* Hide ALL possible WordPress footer elements */
        .site-footer, .colophon, footer.site-footer, #colophon,
        footer, #footer, .footer, .site-info, .site-footer-wrapper,
        #site-footer, .footer-widgets, .footer-content, .footer-area,
        .entry-footer, .post-footer, .page-footer {{ display: none !important; visibility: hidden !important; height: 0 !important; overflow: hidden !important; }}

        /* Dashboard styling with maximum specificity */
        html body .dashboard-header {{ text-align: left !important; margin-bottom: 30px !important; }}
        html body .dashboard-title {{ color: #4a90e2 !important; font-size: 2.5em !important; margin: 0 !important; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; }}
        html body .dashboard-subtitle {{ color: #666 !important; margin: 10px 0 !important; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; }}
        html body .controls {{ background: white !important; border-radius: 12px !important; padding: 20px !important; margin-bottom: 20px !important; }}
        html body .control-row {{ display: flex !important; gap: 20px !important; margin-bottom: 15px !important; align-items: center !important; flex-wrap: wrap !important; }}
        html body .control-group {{ display: flex !important; flex-direction: column !important; min-width: 200px !important; }}
        html body .control-label {{ font-weight: 600 !important; margin-bottom: 5px !important; color: #333 !important; }}
        html body .control-select {{ padding: 8px !important; border: 2px solid #e1e5e9 !important; border-radius: 6px !important; font-size: 14px !important; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; }}
        html body .control-button {{ padding: 10px 20px !important; background: #4a90e2 !important; color: white !important; border: none !important; border-radius: 6px !important; cursor: pointer !important; font-size: 14px !important; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; }}
        html body .control-button:hover {{ background: #357abd !important; }}
        html body .matrix-table {{ width: 100% !important; border-collapse: collapse !important; background: white !important; border-radius: 8px !important; overflow: hidden !important; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; }}
        html body .matrix-table th, html body .matrix-table td {{ padding: 10px !important; text-align: left !important; border-bottom: 1px solid #e1e5e9 !important; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; }}
        html body .matrix-table th {{ background: #f8f9fa !important; font-weight: 600 !important; position: sticky !important; top: 0 !important; color: #333 !important; }}
        html body .serial-col {{ width: 40px !important; text-align: center !important; }}
        html body .participant-col {{ width: 150px !important; overflow: hidden !important; text-overflow: ellipsis !important; white-space: nowrap !important; }}
        html body .email-col {{ width: 200px !important; overflow: hidden !important; text-overflow: ellipsis !important; white-space: nowrap !important; }}
        html body .school-col {{ width: 120px !important; overflow: hidden !important; text-overflow: ellipsis !important; white-space: nowrap !important; }}
        html body .attendance-col {{ width: 80px !important; text-align: center !important; font-weight: bold !important; }}
        html body .date-col {{ width: 80px !important; text-align: center !important; }}
        html body .session-happened {{ background: #e8f5e8 !important; }}
        html body .session-scheduled {{ background: #fff3cd !important; }}
        html body .attendance-cell {{ text-align: center !important; font-size: 16px !important; }}
        html body .attended {{ background: #d4edda !important; }}
        html body .absent {{ background: #f8d7da !important; }}
        html body .scheduled {{ background: #fff3cd !important; }}
        html body .no-data {{ text-align: center !important; padding: 40px !important; color: #666 !important; background: white !important; border-radius: 8px !important; }}
        html body .table-container {{ max-height: 600px !important; overflow-y: auto !important; border-radius: 8px !important; }}
        html body .school-visible .school-col {{ width: 200px !important; }}
        html body .summary-row {{ background: #f0f8ff !important; font-weight: bold !important; border-top: 2px solid #4a90e2 !important; }}
        html body .summary-row td {{ background: #f0f8ff !important; font-weight: bold !important; }}

        /* WordPress theme color overrides */
        html body h1, html body h2, html body h3, html body h4, html body h5, html body h6 {{ color: inherit !important; }}
        html body a {{ color: inherit !important; }}
        html body p {{ color: inherit !important; }}
        html body div {{ color: inherit !important; }}
        html body span {{ color: inherit !important; }}
        html body label {{ color: inherit !important; }}
        html body td {{ color: inherit !important; }}
        html body th {{ color: inherit !important; }}

        /* Remove all WordPress margins/padding that interfere */
        html body * {{ box-sizing: border-box !important; }}
    </style>
</head>
<body>
    <div class="dashboard-header">
        <h1 class="dashboard-title">M3 Sep 2025 - Attendance Dashboard</h1>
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
        const courseDataMap = {json.dumps(course_data_js, indent=2)};

        let currentCourseData = [];
        let currentCourse = '';
        let currentCourseInfo = {{}};

        function loadCourse() {{
            const courseSelect = document.getElementById('courseSelect');
            const selectedCourse = courseSelect.value;

            if (!selectedCourse) {{
                // Check if a school filter is selected for cross-course view
                const schoolFilter = document.getElementById('schoolFilter').value;
                if (schoolFilter) {{
                    showCrossCourseView(schoolFilter);
                }} else {{
                    document.getElementById('courseContent').innerHTML = '';
                    currentCourse = '';
                    currentCourseData = [];
                    populateAllSchoolsDropdown();
                }}
                return;
            }}

            currentCourse = selectedCourse;
            currentCourseInfo = courseDataMap[selectedCourse] || {{}};
            currentCourseData = currentCourseInfo.participants || [];

            updateSchoolDropdown(currentCourseData);
            showCourseMatrix();
            applyFilters();
        }}

        function showCourseMatrix() {{
            const contentDiv = document.getElementById('courseContent');

            if (!currentCourseData.length) {{
                contentDiv.innerHTML = '<div class="no-data">No data available for selected course</div>';
                return;
            }}

            contentDiv.innerHTML = `
                <div class="table-container">
                    <table class="matrix-table" id="attendanceTable">
                        <thead id="tableHead"></thead>
                        <tbody id="tableBody"></tbody>
                    </table>
                </div>`;
        }}

        function applyFilters() {{
            const courseSelect = document.getElementById('courseSelect');
            const schoolFilter = document.getElementById('schoolFilter').value;

            // If no course selected but school filter selected, show cross-course view
            if (!courseSelect.value && schoolFilter) {{
                showCrossCourseView(schoolFilter);
                return;
            }}

            if (!currentCourse || !currentCourseData.length) return;

            const sortOrder = document.getElementById('sortOrder').value;

            let filteredData = [...currentCourseData];

            // Apply school filter
            if (schoolFilter) {{
                if (schoolFilter.startsWith('GROUP:')) {{
                    const groupName = schoolFilter.replace('GROUP:', '');
                    filteredData = filteredData.filter(p => p.schoolGroup === groupName);
                }} else if (schoolFilter.startsWith('SCHOOL:')) {{
                    const schoolName = schoolFilter.replace('SCHOOL:', '');
                    filteredData = filteredData.filter(p => p.school === schoolName);
                }}
            }}

            // Apply sorting
            if (sortOrder === 'alphabetical') {{
                filteredData.sort((a, b) => a.name.localeCompare(b.name));
            }} else if (sortOrder === 'attendance') {{
                filteredData.sort((a, b) => b.attendedSessions - a.attendedSessions);
            }}

            renderTable(filteredData, schoolFilter);
        }}

        function renderTable(data, showSchool) {{
            const thead = document.getElementById('tableHead');
            const tbody = document.getElementById('tableBody');
            const table = document.getElementById('attendanceTable');

            if (showSchool) {{
                table.classList.add('school-visible');
            }} else {{
                table.classList.remove('school-visible');
            }}

            if (!data.length) {{
                tbody.innerHTML = '<tr><td colspan="100%" class="no-data">No participants match the current filters</td></tr>';
                return;
            }}

            // Generate headers
            const dates = currentCourseInfo.dates || [];
            const actualDates = currentCourseInfo.actualDates || [];

            const schoolHeader = showSchool ? '<th class="school-col">School</th>' : '';
            const dateHeaders = dates.map(date => {{
                const isActual = actualDates.includes(date);
                const statusClass = isActual ? 'session-happened' : 'session-scheduled';
                return `<th class="date-col ${{statusClass}}">${{date}}</th>`;
            }}).join('');

            thead.innerHTML = `
                <tr>
                    <th class="serial-col">#</th>
                    <th class="participant-col">Participant</th>
                    <th class="email-col">Email</th>
                    ${{schoolHeader}}
                    ${{dateHeaders}}
                    <th class="attendance-col">Attendance</th>
                </tr>`;

            // Generate participant rows
            const participantRows = data.map((participant, index) => {{
                const schoolCell = showSchool ? `<td class="school-col" title="${{participant.school}}">${{participant.school}}</td>` : '';

                const sessionCells = dates.map(date => {{
                    const status = participant.sessions[date] || 'Scheduled';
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
                        <td class="participant-col" title="${{participant.name}}">${{participant.name}}</td>
                        <td class="email-col" title="${{participant.email}}">${{participant.email}}</td>
                        ${{schoolCell}}
                        ${{sessionCells}}
                        <td class="attendance-col">${{participant.attendanceRate}}</td>
                    </tr>`;
            }}).join('');

            // Generate summary row
            const schoolSummaryCell = showSchool ? '<td class="school-col">TOTAL</td>' : '';
            const summaryCells = dates.map(date => {{
                const isActual = actualDates.includes(date);
                if (!isActual) {{
                    return '<td class="attendance-cell scheduled">⚪</td>';
                }}

                const attendedCount = data.filter(p => p.sessions[date] === 'Present').length;
                const totalRegistered = data.length;
                const percentage = totalRegistered > 0 ? Math.round((attendedCount / totalRegistered) * 100) : 0;

                return `<td class="attendance-cell attended">${{attendedCount}}/${{totalRegistered}} (${{percentage}}%)</td>`;
            }}).join('');

            const summaryRow = `
                <tr class="summary-row">
                    <td class="serial-col">∑</td>
                    <td class="participant-col">Session Summary</td>
                    <td class="email-col">-</td>
                    ${{schoolSummaryCell}}
                    ${{summaryCells}}
                    <td class="attendance-col">-</td>
                </tr>`;

            tbody.innerHTML = participantRows + summaryRow;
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
                if (schoolFilter.startsWith('GROUP:')) {{
                    const groupName = schoolFilter.replace('GROUP:', '');
                    filteredData = filteredData.filter(p => p.schoolGroup === groupName);
                }} else if (schoolFilter.startsWith('SCHOOL:')) {{
                    const schoolName = schoolFilter.replace('SCHOOL:', '');
                    filteredData = filteredData.filter(p => p.school === schoolName);
                }}
            }}

            if (sortOrder === 'alphabetical') {{
                filteredData.sort((a, b) => a.name.localeCompare(b.name));
            }} else if (sortOrder === 'attendance') {{
                filteredData.sort((a, b) => b.attendedSessions - a.attendedSessions);
            }}

            // Generate CSV content
            const dates = currentCourseInfo.dates || [];
            const headers = ['Serial', 'Name', 'Email', 'School', ...dates, 'Attendance Rate'];

            let csvContent = headers.join(',') + '\\n';

            filteredData.forEach((participant, index) => {{
                const sessionValues = dates.map(date => participant.sessions[date] || 'Scheduled');
                const row = [
                    index + 1,
                    `"${{participant.name}}"`,
                    `"${{participant.email}}"`,
                    `"${{participant.school}}"`,
                    ...sessionValues.map(val => `"${{val}}"`),
                    `"${{participant.attendanceRate}}"`
                ];
                csvContent += row.join(',') + '\\n';
            }});

            // Download CSV
            const blob = new Blob([csvContent], {{ type: 'text/csv;charset=utf-8;' }});
            const link = document.createElement('a');
            const url = URL.createObjectURL(blob);
            link.setAttribute('href', url);

            const filterSuffix = schoolFilter ? `_${{schoolFilter.replace(/\\s+/g, '_')}}` : '';
            const filename = `M3_${{currentCourse}}${{filterSuffix}}_Attendance_${{new Date().toISOString().split('T')[0]}}.csv`;
            link.setAttribute('download', filename);
            link.style.visibility = 'hidden';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        }}

        function populateAllSchoolsDropdown() {{
            const schoolFilter = document.getElementById('schoolFilter');
            const currentValue = schoolFilter.value;

            // Clear and rebuild with all schools across all courses
            schoolFilter.innerHTML = '<option value="">All Schools</option>';

            const allSchools = new Set();
            const allSchoolGroups = new Set();

            // Collect schools from all courses
            Object.values(courseDataMap).forEach(courseInfo => {{
                if (courseInfo.participants) {{
                    courseInfo.participants.forEach(participant => {{
                        if (participant.school) {{
                            allSchools.add(participant.school);
                        }}
                        if (participant.schoolGroup && participant.schoolGroup !== 'Other') {{
                            allSchoolGroups.add(participant.schoolGroup);
                        }}
                    }});
                }}
            }});

            // Add school group filters
            const schoolGroups = ['TVS Academy', 'SNS', 'Kumarans', 'PSBB', 'GEMS Group', 'Dr Kalmadi Shamarao', 'PICT', 'Sanskriti The Gurukul'];
            const availableGroups = schoolGroups.filter(group => allSchoolGroups.has(group));

            if (availableGroups.length > 0) {{
                availableGroups.forEach(group => {{
                    const option = document.createElement('option');
                    option.value = `GROUP:${{group}}`;
                    option.textContent = `${{group}} (Group)`;
                    schoolFilter.appendChild(option);
                }});
            }}

            // Add individual schools that don't belong to any group
            const ungroupedSchools = [];
            Object.values(courseDataMap).forEach(courseInfo => {{
                if (courseInfo.participants) {{
                    courseInfo.participants.forEach(participant => {{
                        if (participant.school && participant.schoolGroup === 'Other') {{
                            ungroupedSchools.push(participant.school);
                        }}
                    }});
                }}
            }});

            const uniqueUngroupedSchools = [...new Set(ungroupedSchools)].sort();

            if (uniqueUngroupedSchools.length > 0) {{
                const separator = document.createElement('option');
                separator.disabled = true;
                separator.textContent = '── Individual Schools ──';
                schoolFilter.appendChild(separator);

                uniqueUngroupedSchools.forEach(school => {{
                    const option = document.createElement('option');
                    option.value = `SCHOOL:${{school}}`;
                    option.textContent = school;
                    schoolFilter.appendChild(option);
                }});
            }}

            // Restore previous selection if still valid
            if (currentValue) {{
                const optionExists = Array.from(schoolFilter.options).some(option => option.value === currentValue);
                if (optionExists) {{
                    schoolFilter.value = currentValue;
                }}
            }}
        }}

        function showCrossCourseView(schoolFilter) {{
            const contentDiv = document.getElementById('courseContent');

            // Collect participants from all courses that match the school filter
            const matchingParticipants = {{}};

            Object.entries(courseDataMap).forEach(([courseKey, courseInfo]) => {{
                if (!courseInfo.participants) return;

                let filteredParticipants = [];

                if (schoolFilter.startsWith('GROUP:')) {{
                    const groupName = schoolFilter.replace('GROUP:', '');
                    filteredParticipants = courseInfo.participants.filter(p => p.schoolGroup === groupName);
                }} else if (schoolFilter.startsWith('SCHOOL:')) {{
                    const schoolName = schoolFilter.replace('SCHOOL:', '');
                    filteredParticipants = courseInfo.participants.filter(p => p.school === schoolName);
                }}

                if (filteredParticipants.length > 0) {{
                    matchingParticipants[courseKey] = {{
                        participants: filteredParticipants,
                        dates: courseInfo.dates,
                        actualDates: courseInfo.actualDates
                    }};
                }}
            }});

            if (Object.keys(matchingParticipants).length === 0) {{
                contentDiv.innerHTML = '<div class="no-data">No participants found for selected school/group</div>';
                return;
            }}

            // Generate cross-course view HTML
            let html = '<div class="cross-course-view">';

            Object.entries(matchingParticipants).forEach(([courseKey, courseData]) => {{
                const courseName = courseKey.replace(/([A-Z])/g, ' $1').trim();

                html += `
                    <div class="course-section" style="margin-bottom: 40px;">
                        <h3 style="color: #4a90e2; border-bottom: 2px solid #4a90e2; padding-bottom: 10px;">
                            📊 ${{courseName}} - ${{courseData.participants.length}} Participants
                        </h3>
                        <div class="table-container" style="max-height: 400px; overflow-y: auto;">
                            <table class="matrix-table">
                                <thead>
                                    <tr>
                                        <th class="serial-col">#</th>
                                        <th class="participant-col">Participant</th>
                                        <th class="email-col">Email</th>
                                        <th class="school-col">School</th>`;

                // Add date headers
                courseData.dates.forEach(date => {{
                    const isActual = courseData.actualDates.includes(date);
                    const statusClass = isActual ? 'session-happened' : 'session-scheduled';
                    html += `<th class="date-col ${{statusClass}}">${{date}}</th>`;
                }});

                html += `<th class="attendance-col">Attendance</th>
                                    </tr>
                                </thead>
                                <tbody>`;

                // Add participant rows
                courseData.participants.forEach((participant, index) => {{
                    html += `
                        <tr>
                            <td class="serial-col">${{index + 1}}</td>
                            <td class="participant-col" title="${{participant.name}}">${{participant.name}}</td>
                            <td class="email-col" title="${{participant.email}}">${{participant.email}}</td>
                            <td class="school-col" title="${{participant.school}}">${{participant.school}}</td>`;

                    // Add session cells
                    courseData.dates.forEach(date => {{
                        const status = participant.sessions[date] || 'Scheduled';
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

                        html += `<td class="${{cellClass}}">${{symbol}}</td>`;
                    }});

                    html += `<td class="attendance-col">${{participant.attendanceRate}}</td>
                        </tr>`;
                }});

                html += '</tbody></table></div></div>';
            }});

            html += '</div>';
            contentDiv.innerHTML = html;
        }}

        function updateSchoolDropdown(participantsData) {{
            const schoolFilter = document.getElementById('schoolFilter');
            const currentValue = schoolFilter.value;

            // Clear current options except "All Schools"
            schoolFilter.innerHTML = '<option value="">All Schools</option>';

            if (!participantsData.length) {{
                return;
            }}

            // Collect unique schools and school groups from current course
            const courseSchools = new Set();
            const courseSchoolGroups = new Set();

            participantsData.forEach(participant => {{
                if (participant.school) {{
                    courseSchools.add(participant.school);
                }}
                if (participant.schoolGroup && participant.schoolGroup !== 'Other') {{
                    courseSchoolGroups.add(participant.schoolGroup);
                }}
            }});

            // Add school group filters that exist in this course
            const schoolGroups = ['TVS Academy', 'SNS', 'Kumarans', 'PSBB', 'GEMS Group', 'Dr Kalmadi Shamarao', 'PICT', 'Sanskriti The Gurukul'];
            const availableGroups = schoolGroups.filter(group => courseSchoolGroups.has(group));

            if (availableGroups.length > 0) {{
                availableGroups.forEach(group => {{
                    const option = document.createElement('option');
                    option.value = `GROUP:${{group}}`;
                    option.textContent = `${{group}} (Group)`;
                    schoolFilter.appendChild(option);
                }});
            }}

            // Add individual schools that don't belong to any group
            const ungroupedSchools = Array.from(courseSchools).filter(school => {{
                return participantsData.some(p => p.school === school && p.schoolGroup === 'Other');
            }});

            if (ungroupedSchools.length > 0) {{
                const separator = document.createElement('option');
                separator.disabled = true;
                separator.textContent = '── Individual Schools ──';
                schoolFilter.appendChild(separator);

                ungroupedSchools.sort().forEach(school => {{
                    const option = document.createElement('option');
                    option.value = `SCHOOL:${{school}}`;
                    option.textContent = school;
                    schoolFilter.appendChild(option);
                }});
            }}

            // Restore previous selection if still valid
            if (currentValue) {{
                const optionExists = Array.from(schoolFilter.options).some(option => option.value === currentValue);
                if (optionExists) {{
                    schoolFilter.value = currentValue;
                }} else {{
                    schoolFilter.value = ''; // Reset to "All Schools"
                }}
            }}
        }}

        // Initialize with all schools dropdown when page loads
        document.addEventListener('DOMContentLoaded', function() {{
            populateAllSchoolsDropdown();
        }});
    </script>
</body>
</html>'''

        # Write to file
        output_file = 'm3_final_dashboard.html'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)

        print(f"✅ Final M3 Sep 2025 dashboard generated: {output_file}")
        print("✨ Features:")
        print("  - Alphabetical sorting")
        print("  - School group filters (TVS, SNS, PSBB, GEMS, etc.)")
        print("  - CSV export with applied filters")
        print("  - Smart name matching for attendance")
        print("  - Responsive design with sticky headers")
        return output_file

if __name__ == "__main__":
    dashboard = FinalM3Dashboard()
    dashboard.generate_dashboard()