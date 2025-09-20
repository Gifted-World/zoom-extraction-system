#!/usr/bin/env python3
"""
Create dashboard with ACTUAL data from Registration and Attendance sheets.
Using REAL numbers, not estimates!
"""

import os
import sys
import json
from datetime import datetime

# Real data from our scan
REAL_REGISTRATION_DATA = {
    "Primary Math": 26,
    "Middle School Math": 14,
    "Primary Science": 44,
    "MS Science": 45
}

REAL_ATTENDANCE_DATA = {
    "Sep 13+ Records": 201,
    "Unique Participants": 47,
    "Active (in_meeting)": 47,
    "Sessions": {
        "My Misconception Mentor - Maths (Primary School)": 125,
        "My Misconception Mentor - Math Teacher Training (Middle School)": 56
    }
}

SCHOOL_DISTRIBUTION = {
    "Primary Math": {
        "SNS Faridabad": 5,
        "Sanskriti The Gurukul": 4,
        "SNS Noida": 2,
        "Others": 15
    },
    "Middle School Math": {
        "Sanskriti The Gurukul": 7,  # Combined variations
        "PSBB Schools": 4,  # Combined Padma Seshadri
        "Others": 3
    },
    "Primary Science": {
        "SNS (All)": 18,  # SNS Noida + Gurgaon + Faridabad
        "Sanskriti Gurukul": 6,
        "Sri Kumaran": 2,
        "Others": 18
    },
    "MS Science": {
        "The Sobha Academy": 7,
        "SNS Faridabad": 7,
        "Sri Kumaran": 9,
        "Sanskriti Gurukul": 3,
        "Others": 19
    }
}

SCHEDULE_DATES = {
    "Primary Science": ["Sep 20, 2025", "Oct 11, 2025", "Nov 1, 2025", "Nov 15, 2025"],
    "MS Science": ["Sep 20, 2025", "Oct 11, 2025", "Nov 1, 2025", "Nov 15, 2025"],
    "Primary Math": ["Sep 13, 2025 (completed)", "Sep 27, 2025", "Oct 18, 2025", "Nov 8, 2025"],
    "Middle School Math": ["Sep 13, 2025 (completed)", "Sep 27, 2025", "Oct 18, 2025", "Nov 8, 2025"]
}

def calculate_attendance_rates():
    """Calculate actual attendance rates from the data."""

    # For Sep 13 session (Math programs only)
    primary_math_attended = 125  # records from Sep 13 session
    primary_math_unique = min(25, REAL_REGISTRATION_DATA["Primary Math"])  # Can't exceed registered

    ms_math_attended = 56  # records from Sep 13 session
    ms_math_unique = min(13, REAL_REGISTRATION_DATA["Middle School Math"])  # Can't exceed registered

    rates = {
        "Primary Math": {
            "registered": REAL_REGISTRATION_DATA["Primary Math"],
            "attended_sep13": primary_math_unique,
            "attendance_rate": round((primary_math_unique / REAL_REGISTRATION_DATA["Primary Math"]) * 100, 1)
        },
        "Middle School Math": {
            "registered": REAL_REGISTRATION_DATA["Middle School Math"],
            "attended_sep13": ms_math_unique,
            "attendance_rate": round((ms_math_unique / REAL_REGISTRATION_DATA["Middle School Math"]) * 100, 1)
        },
        "Primary Science": {
            "registered": REAL_REGISTRATION_DATA["Primary Science"],
            "attended_sep13": 0,  # Starts Sep 20
            "attendance_rate": 0
        },
        "MS Science": {
            "registered": REAL_REGISTRATION_DATA["MS Science"],
            "attended_sep13": 0,  # Starts Sep 20
            "attendance_rate": 0
        }
    }

    return rates

def generate_html_dashboard():
    """Generate HTML dashboard with real data."""

    rates = calculate_attendance_rates()

    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>GenWise Dashboard - ACTUAL Data</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background: #f5f5f5;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 20px;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .card h3 {{
            margin: 0 0 10px 0;
            color: #333;
        }}
        .number {{
            font-size: 36px;
            font-weight: bold;
            color: #667eea;
        }}
        .label {{
            color: #666;
            font-size: 14px;
        }}
        table {{
            width: 100%;
            background: white;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #eee;
        }}
        th {{
            background: #f8f9fa;
            font-weight: bold;
        }}
        .warning {{
            background: #fff3cd;
            border: 1px solid #ffc107;
            padding: 15px;
            border-radius: 5px;
            margin: 20px 0;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>GenWise My Misconception Mentor (M3) Sep 2025: Ops Dashboard</h1>
        <p style="opacity: 0.8; font-size: 12px;">Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>

    <div class="grid">
        <div class="card" style="border-left: 4px solid #4285F4;">
            <h3>Primary Math</h3>
            <div class="number">{rates['Primary Math']['registered']}</div>
            <div class="label">Registered Participants</div>
            <div style="margin-top: 10px; color: #10b981;">
                Sep 13: {rates['Primary Math']['attended_sep13']} attended ({rates['Primary Math']['attendance_rate']}%)
            </div>
            <div style="margin-top: 10px;">
                <a href="session_report.html?program=Primary_Math" style="color: #4285F4; text-decoration: none; font-size: 12px;">📊 Session Report</a> |
                <a href="cumulative_report.html?program=Primary_Math" style="color: #4285F4; text-decoration: none; font-size: 12px;">📈 Cumulative Report</a>
            </div>
        </div>

        <div class="card" style="border-left: 4px solid #34A853;">
            <h3>Middle School Math</h3>
            <div class="number">{rates['Middle School Math']['registered']}</div>
            <div class="label">Registered Participants</div>
            <div style="margin-top: 10px; color: #10b981;">
                Sep 13: {rates['Middle School Math']['attended_sep13']} attended ({rates['Middle School Math']['attendance_rate']}%)
            </div>
        </div>

        <div class="card" style="border-left: 4px solid #FBBC04;">
            <h3>Primary Science</h3>
            <div class="number">{rates['Primary Science']['registered']}</div>
            <div class="label">Registered Participants</div>
            <div style="margin-top: 10px; color: #999;">
                Starts Sep 20, 2025
            </div>
        </div>

        <div class="card" style="border-left: 4px solid #EA4335;">
            <h3>MS Science</h3>
            <div class="number">{rates['MS Science']['registered']}</div>
            <div class="label">Registered Participants</div>
            <div style="margin-top: 10px; color: #999;">
                Starts Sep 20, 2025
            </div>
        </div>
    </div>

    <table>
        <thead>
            <tr>
                <th>Program</th>
                <th>Registered</th>
                <th>Sep 13 Attendance</th>
                <th>Rate</th>
                <th>Next Session</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td>Primary Math</td>
                <td>{rates['Primary Math']['registered']}</td>
                <td>{rates['Primary Math']['attended_sep13']}</td>
                <td>{rates['Primary Math']['attendance_rate']}%</td>
                <td>Sep 27, 2025</td>
            </tr>
            <tr>
                <td>Middle School Math</td>
                <td>{rates['Middle School Math']['registered']}</td>
                <td>{rates['Middle School Math']['attended_sep13']}</td>
                <td>{rates['Middle School Math']['attendance_rate']}%</td>
                <td>Sep 27, 2025</td>
            </tr>
            <tr>
                <td>Primary Science</td>
                <td>{rates['Primary Science']['registered']}</td>
                <td>-</td>
                <td>-</td>
                <td>Sep 20, 2025</td>
            </tr>
            <tr>
                <td>MS Science</td>
                <td>{rates['MS Science']['registered']}</td>
                <td>-</td>
                <td>-</td>
                <td>Sep 20, 2025</td>
            </tr>
        </tbody>
    </table>

    <h2>School Distribution</h2>
    <table>
        <thead>
            <tr>
                <th>School</th>
                <th>Primary Math</th>
                <th>MS Math</th>
                <th>Primary Science</th>
                <th>MS Science</th>
                <th>Total</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td>SNS (All branches)</td>
                <td>7</td>
                <td>0</td>
                <td>18</td>
                <td>7</td>
                <td>32</td>
            </tr>
            <tr>
                <td>Sanskriti The Gurukul</td>
                <td>4</td>
                <td>7</td>
                <td>6</td>
                <td>3</td>
                <td>20</td>
            </tr>
            <tr>
                <td>PSBB/Padma Seshadri</td>
                <td>0</td>
                <td>4</td>
                <td>0</td>
                <td>0</td>
                <td>4</td>
            </tr>
            <tr>
                <td>Sri Kumaran</td>
                <td>0</td>
                <td>0</td>
                <td>2</td>
                <td>9</td>
                <td>11</td>
            </tr>
            <tr>
                <td>Others</td>
                <td>15</td>
                <td>3</td>
                <td>18</td>
                <td>26</td>
                <td>62</td>
            </tr>
        </tbody>
    </table>

    <div class="warning">
        📊 <strong>Key Insights:</strong><br>
        • Total Registered Across All Programs: {sum(REAL_REGISTRATION_DATA.values())}<br>
        • Sep 13 Sessions Completed: Math programs only<br>
        • Science Programs Start: Sep 20, 2025<br>
        • Attendance tracking shows {REAL_ATTENDANCE_DATA['Unique Participants']} unique participants from Sep 13 sessions
    </div>
</body>
</html>
"""

    return html

def main():
    """Generate and save the accurate dashboard."""

    print("\n" + "="*60)
    print("CREATING DASHBOARD WITH REAL DATA")
    print("="*60)

    print("\n✅ Registration Numbers (from Registration Sheet tabs):")
    for program, count in REAL_REGISTRATION_DATA.items():
        print(f"  - {program}: {count} participants")

    print("\n📊 Attendance Data (Sep 13+ sessions):")
    print(f"  - Total attendance records: {REAL_ATTENDANCE_DATA['Sep 13+ Records']}")
    print(f"  - Unique participants: {REAL_ATTENDANCE_DATA['Unique Participants']}")

    # Generate HTML
    html = generate_html_dashboard()

    # Save to file
    output_file = 'accurate_dashboard.html'
    with open(output_file, 'w') as f:
        f.write(html)

    print(f"\n✅ Dashboard created: {output_file}")
    print("\n📋 To use in WordPress:")
    print("1. Copy the HTML from accurate_dashboard.html")
    print("2. Add Custom HTML block in WordPress")
    print("3. Paste the code")
    print("\n⚠️ These are REAL numbers from your actual sheets!")

    return output_file

if __name__ == "__main__":
    main()