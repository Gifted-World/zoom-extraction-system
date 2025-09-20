#!/usr/bin/env python3
"""Quick fix for M3 dashboard to show real participant data."""

import os
import sys
import pandas as pd
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from app.services.m3_detector import M3SessionDetector

def main():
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
        range='Sheet1'
    ).execute()

    values = result.get('values', [])
    df = pd.DataFrame(values[1:], columns=values[0] if values else [])

    print("M3 Dashboard Fix - Analyzing attendance data...")

    # Filter for M3 sessions from Sep 13 onwards
    m3_mask = df['Meeting Topic'].str.contains('M3|Misconception', case=False, na=False)
    m3_sessions = df[m3_mask]

    sep13_plus = m3_sessions[m3_sessions['Meeting Date'] >= '2025-09-13']

    print(f"Found {len(sep13_plus)} M3 participant entries from Sep 13+")

    # Initialize M3 detector
    detector = M3SessionDetector()

    # Group by course
    courses = {'Pri Math': [], 'MS Math': [], 'Pri Science': [], 'MS Science': []}

    for _, row in sep13_plus.iterrows():
        topic = row['Meeting Topic']
        participant = row['Participant Name']
        date = row['Meeting Date']

        # Detect M3 course
        m3_info = detector.detect_m3_session(topic)
        if m3_info.is_m3 and m3_info.subject in courses:
            courses[m3_info.subject].append({
                'participant': participant,
                'topic': topic,
                'date': date
            })

    # Generate summary
    total_participants = set()
    total_sessions = set()

    print("\n🎯 CORRECTED M3 Dashboard Data:")
    print("=" * 50)

    for course, participants in courses.items():
        unique_participants = set(p['participant'] for p in participants)
        unique_sessions = set(f"{p['topic']}_{p['date']}" for p in participants)

        total_participants.update(unique_participants)
        total_sessions.update(unique_sessions)

        print(f"\n📚 {course}:")
        print(f"   Sessions: {len(unique_sessions)}")
        print(f"   Participants: {len(unique_participants)}")

        if unique_participants:
            print(f"   Sample participants: {list(unique_participants)[:5]}")
            if len(unique_participants) > 5:
                print(f"   ... and {len(unique_participants)-5} more")

    print(f"\n📊 OVERALL TOTALS:")
    print(f"   Total M3 Courses: 4")
    print(f"   Total Sessions: {len(total_sessions)}")
    print(f"   Total Unique Participants: {len(total_participants)}")

    print(f"\n❌ Dashboard currently shows: 1 unique participant")
    print(f"✅ Should show: {len(total_participants)} unique participants")

    # Create corrected HTML manually
    html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>M3 Sep 2025 - CORRECTED Attendance Dashboard</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{ background: white; padding: 30px; border-radius: 10px; text-align: center; margin-bottom: 20px; }}
        .stats {{ display: flex; gap: 20px; margin-bottom: 20px; }}
        .stat-card {{ background: white; padding: 20px; border-radius: 10px; text-align: center; flex: 1; }}
        .stat-card h3 {{ font-size: 2.5em; color: #667eea; margin: 0; }}
        .course-section {{ background: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }}
        .participant-list {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px; }}
        .participant {{ background: #e8f4f8; padding: 5px 10px; border-radius: 15px; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📚 M3 Sep 2025 - CORRECTED Attendance Dashboard</h1>
            <p>My Misconception Mentor | September 2025 Edition</p>
            <p>Data corrected: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>

        <div class="stats">
            <div class="stat-card">
                <h3>4</h3>
                <p>M3 Courses</p>
            </div>
            <div class="stat-card">
                <h3>{len(total_sessions)}</h3>
                <p>Total Sessions</p>
            </div>
            <div class="stat-card">
                <h3>{len(total_participants)}</h3>
                <p>Unique Participants</p>
            </div>
            <div class="stat-card">
                <h3>FIXED</h3>
                <p>Status</p>
            </div>
        </div>
"""

    # Add course sections
    for course, participants in courses.items():
        unique_participants = set(p['participant'] for p in participants)
        unique_sessions = set(f"{p['topic']}_{p['date']}" for p in participants)

        html_content += f"""
        <div class="course-section">
            <h2>📊 {course}</h2>
            <p><strong>Sessions:</strong> {len(unique_sessions)} | <strong>Participants:</strong> {len(unique_participants)}</p>
            <div class="participant-list">
"""
        for participant in sorted(unique_participants):
            html_content += f'<div class="participant">{participant}</div>'

        html_content += """
            </div>
        </div>
"""

    html_content += """
    </div>
</body>
</html>
"""

    # Save corrected dashboard
    output_file = 'corrected_m3_dashboard.html'
    with open(output_file, 'w') as f:
        f.write(html_content)

    print(f"\n✅ Corrected dashboard saved to: {output_file}")
    print(f"📂 Open in browser to see real participant data!")

if __name__ == "__main__":
    main()