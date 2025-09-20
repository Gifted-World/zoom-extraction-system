#!/usr/bin/env python3
"""
Consolidated email notification system for both Personal and Admin extractions.
Sends a single email with details from both accounts.
"""

import os
import sys
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

def get_last_meeting_info(account_type: str) -> Dict:
    """Get information about the last meeting extracted for an account."""

    # Determine which processed file to check
    if account_type == "personal":
        processed_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "processed_meetings.json"
        )
    else:
        processed_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "processed_admin_meetings.json"
        )

    last_meeting = {
        "found": False,
        "title": "No meetings processed",
        "date": "N/A",
        "host": "N/A",
        "uuid": "N/A"
    }

    if os.path.exists(processed_file):
        try:
            with open(processed_file, 'r') as f:
                data = json.load(f)
                if data and isinstance(data, list):
                    # Get the last entry
                    last_entry = data[-1]
                    if isinstance(last_entry, dict):
                        last_meeting = {
                            "found": True,
                            "title": last_entry.get("topic", "Unknown"),
                            "date": last_entry.get("start_time", "Unknown")[:10] if last_entry.get("start_time") else "Unknown",
                            "host": last_entry.get("host_email", "Unknown"),
                            "uuid": last_entry.get("uuid", "Unknown")
                        }
        except Exception as e:
            print(f"Error reading processed file for {account_type}: {e}")

    return last_meeting

def send_consolidated_report(
    personal_results: Dict,
    admin_results: Dict,
    recipient: str = "rajesh@genwise.in"
) -> bool:
    """Send consolidated email report for both Personal and Admin extractions."""

    # Email configuration
    smtp_server = "smtp.gmail.com"
    smtp_port = 587

    # Get credentials from environment
    sender_email = os.getenv("GMAIL_USERNAME", "")
    sender_password = os.getenv("GMAIL_APP_PASSWORD", "")

    if not sender_email or not sender_password:
        # Try to read from .env file
        env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
        if os.path.exists(env_file):
            with open(env_file, 'r') as f:
                for line in f:
                    if line.startswith('GMAIL_USERNAME='):
                        sender_email = line.split('=', 1)[1].strip().strip('"\'')
                    elif line.startswith('GMAIL_APP_PASSWORD='):
                        sender_password = line.split('=', 1)[1].strip().strip('"\'')

    if not sender_email or not sender_password:
        print("Error: Gmail credentials not configured")
        return False

    # Get last meeting info for each account
    personal_last = get_last_meeting_info("personal")
    admin_last = get_last_meeting_info("admin")

    # Prepare email content
    subject = f"Zoom Extraction Report - Consolidated - {datetime.now().strftime('%Y-%m-%d')}"

    # Determine overall status
    has_errors = personal_results.get("errors", []) or admin_results.get("errors", [])
    overall_status_color = "#ff4444" if has_errors else "#44ff44"
    overall_status_text = "Completed with Errors" if has_errors else "Success"

    # Build HTML email body
    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; max-width: 700px; margin: 0 auto;">
        <h2 style="color: #333; border-bottom: 3px solid #667eea; padding-bottom: 10px;">
            📹 Zoom Extraction Report - Consolidated
        </h2>

        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 15px; border-radius: 8px; margin: 20px 0;">
            <h3 style="margin: 0;">Overall Status: <span style="color: {overall_status_color};">{overall_status_text}</span></h3>
            <p style="margin: 5px 0;">Report Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}</p>
        </div>

        <!-- Personal Account Section -->
        <div style="background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #28a745;">
            <h3 style="margin-top: 0; color: #28a745;">📁 Personal Account</h3>

            <table style="width: 100%; border-collapse: collapse;">
                <tr style="background: #e9ecef;">
                    <td style="padding: 10px; font-weight: bold; width: 40%;">Sessions Processed:</td>
                    <td style="padding: 10px;">{personal_results.get('sessions_processed', 0)}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">Files Downloaded:</td>
                    <td style="padding: 10px;">{personal_results.get('files_downloaded', 0)}</td>
                </tr>
                <tr style="background: #e9ecef;">
                    <td style="padding: 10px; font-weight: bold;">Execution Time:</td>
                    <td style="padding: 10px;">{personal_results.get('execution_time', 0):.2f} seconds</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">Status:</td>
                    <td style="padding: 10px; color: {'#ff4444' if personal_results.get('errors') else '#44ff44'}; font-weight: bold;">
                        {'Failed' if personal_results.get('errors') else 'Success'}
                    </td>
                </tr>
            </table>

            <div style="background: #fff; padding: 15px; border-radius: 5px; margin-top: 15px;">
                <h4 style="margin-top: 0; color: #495057;">📌 Last Meeting Extracted</h4>
                {f'''
                <table style="width: 100%;">
                    <tr><td style="padding: 5px;"><strong>Title:</strong></td><td>{personal_last["title"]}</td></tr>
                    <tr><td style="padding: 5px;"><strong>Date:</strong></td><td>{personal_last["date"]}</td></tr>
                    <tr><td style="padding: 5px;"><strong>Host:</strong></td><td>{personal_last["host"]}</td></tr>
                </table>
                ''' if personal_last["found"] else '<p style="color: #6c757d;">No meetings processed in this run</p>'}
            </div>

            <p style="margin-top: 15px;">
                <a href="https://drive.google.com/drive/folders/19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9"
                   style="color: #667eea; text-decoration: none; font-weight: bold;">
                   → View Personal Drive Folder
                </a>
            </p>
        </div>

        <!-- Admin Account Section -->
        <div style="background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #007bff;">
            <h3 style="margin-top: 0; color: #007bff;">📁 Admin Accounts (3 users)</h3>

            <table style="width: 100%; border-collapse: collapse;">
                <tr style="background: #e9ecef;">
                    <td style="padding: 10px; font-weight: bold; width: 40%;">Sessions Processed:</td>
                    <td style="padding: 10px;">{admin_results.get('sessions_processed', 0)}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">Files Downloaded:</td>
                    <td style="padding: 10px;">{admin_results.get('files_downloaded', 0)}</td>
                </tr>
                <tr style="background: #e9ecef;">
                    <td style="padding: 10px; font-weight: bold;">Execution Time:</td>
                    <td style="padding: 10px;">{admin_results.get('execution_time', 0):.2f} seconds</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">Status:</td>
                    <td style="padding: 10px; color: {'#ff4444' if admin_results.get('errors') else '#44ff44'}; font-weight: bold;">
                        {'Failed' if admin_results.get('errors') else 'Success'}
                    </td>
                </tr>
            </table>

            <div style="background: #fff; padding: 15px; border-radius: 5px; margin-top: 15px;">
                <h4 style="margin-top: 0; color: #495057;">📌 Last Meeting Extracted</h4>
                {f'''
                <table style="width: 100%;">
                    <tr><td style="padding: 5px;"><strong>Title:</strong></td><td>{admin_last["title"]}</td></tr>
                    <tr><td style="padding: 5px;"><strong>Date:</strong></td><td>{admin_last["date"]}</td></tr>
                    <tr><td style="padding: 5px;"><strong>Host:</strong></td><td>{admin_last["host"]}</td></tr>
                </table>
                ''' if admin_last["found"] else '<p style="color: #6c757d;">No meetings processed in this run</p>'}
            </div>

            <p style="margin-top: 15px;">
                <a href="https://drive.google.com/drive/folders/1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"
                   style="color: #667eea; text-decoration: none; font-weight: bold;">
                   → View Admin Drive Folder
                </a>
            </p>
        </div>

        <!-- Summary Statistics -->
        <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); color: white; padding: 20px; border-radius: 8px; margin: 20px 0;">
            <h3 style="margin-top: 0;">📊 Combined Statistics</h3>
            <table style="width: 100%; color: white;">
                <tr>
                    <td style="padding: 8px;"><strong>Total Sessions:</strong></td>
                    <td>{personal_results.get('sessions_processed', 0) + admin_results.get('sessions_processed', 0)}</td>
                </tr>
                <tr>
                    <td style="padding: 8px;"><strong>Total Files:</strong></td>
                    <td>{personal_results.get('files_downloaded', 0) + admin_results.get('files_downloaded', 0)}</td>
                </tr>
                <tr>
                    <td style="padding: 8px;"><strong>Total Time:</strong></td>
                    <td>{personal_results.get('execution_time', 0) + admin_results.get('execution_time', 0):.2f} seconds</td>
                </tr>
            </table>
        </div>
    """

    # Add errors section if any
    all_errors = []
    if personal_results.get("errors"):
        all_errors.extend([f"[Personal] {e}" for e in personal_results["errors"]])
    if admin_results.get("errors"):
        all_errors.extend([f"[Admin] {e}" for e in admin_results["errors"]])

    if all_errors:
        html_body += """
        <div style="background: #ffebee; padding: 15px; border-radius: 8px; margin: 20px 0;">
            <h3 style="margin-top: 0; color: #c62828;">⚠️ Errors Encountered</h3>
            <ul style="margin: 10px 0; color: #c62828;">
        """
        for error in all_errors[:10]:  # Show first 10 errors
            html_body += f"<li>{error}</li>"
        if len(all_errors) > 10:
            html_body += f"<li>... and {len(all_errors) - 10} more errors</li>"
        html_body += "</ul></div>"

    # Add Quick Links section
    html_body += """
        <div style="background: #f5f5f5; padding: 20px; border-radius: 8px; margin: 20px 0;">
            <h3 style="margin-top: 0;">🔗 Quick Links</h3>
            <table style="width: 100%;">
                <tr>
                    <td style="padding: 10px;">
                        📊 <a href="https://docs.google.com/spreadsheets/d/1WYwqgV9Mz1WPGwEVlHFijF-hekM5YcZfA1vRKvUNvRY/edit"
                           style="color: #667eea; text-decoration: none;">Sessions Report</a>
                    </td>
                    <td style="padding: 10px;">
                        📋 <a href="https://docs.google.com/spreadsheets/d/1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8/edit"
                           style="color: #667eea; text-decoration: none;">Attendance Tracker</a>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 10px;">
                        📁 <a href="https://drive.google.com/drive/folders/1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"
                           style="color: #667eea; text-decoration: none;">Admin Folder</a>
                    </td>
                    <td style="padding: 10px;">
                        📁 <a href="https://drive.google.com/drive/folders/19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9"
                           style="color: #667eea; text-decoration: none;">Personal Folder</a>
                    </td>
                </tr>
            </table>
        </div>

        <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; font-size: 12px; text-align: center;">
            <p>This is an automated consolidated report from the GenWise Zoom Extraction System.</p>
            <p>Daily extractions run at 1 AM (Personal) and 3 AM (Admin) IST</p>
            <p>Report generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}</p>
        </div>
    </body>
    </html>
    """

    # Create message
    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = sender_email
    msg['To'] = recipient

    # Attach HTML content
    html_part = MIMEText(html_body, 'html')
    msg.attach(html_part)

    # Send email
    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        print(f"Consolidated email report sent successfully to {recipient}")
        return True
    except Exception as e:
        print(f"Failed to send consolidated email: {e}")
        return False

if __name__ == "__main__":
    # Test the consolidated email
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        # Test with sample data
        personal_results = {
            "sessions_processed": 2,
            "files_downloaded": 16,
            "execution_time": 120.5,
            "errors": []
        }

        admin_results = {
            "sessions_processed": 5,
            "files_downloaded": 40,
            "execution_time": 245.3,
            "errors": []
        }

        result = send_consolidated_report(
            personal_results=personal_results,
            admin_results=admin_results,
            recipient="rajesh@genwise.in"
        )

        if result:
            print("Test consolidated email sent successfully!")
        else:
            print("Failed to send test email.")
    else:
        print("Use 'python consolidated_email_notifier.py test' to send a test email")