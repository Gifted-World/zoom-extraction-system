#!/usr/bin/env python3
"""
Email notification system for daily extraction runs.
"""

import os
import sys
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Dict, List, Optional

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

def send_extraction_report(
    account_type: str,
    sessions_processed: int,
    files_downloaded: List[str],
    errors: List[str],
    execution_time: float,
    recipient: str = "rajesh@genwise.in"
) -> bool:
    """Send email report of extraction results."""

    # Email configuration
    smtp_server = "smtp.gmail.com"
    smtp_port = 587

    # Get credentials from environment
    sender_email = os.getenv("GMAIL_USERNAME", "")
    sender_password = os.getenv("GMAIL_APP_PASSWORD", "")

    if not sender_email or not sender_password:
        print("Error: Gmail credentials not configured in environment")
        return False

    # Prepare email content
    subject = f"Zoom Extraction Report - {account_type.title()} - {datetime.now().strftime('%Y-%m-%d')}"

    # Build HTML email body
    status_color = "#ff4444" if errors else "#44ff44"
    status_text = "Failed" if errors else "Success"

    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #333; border-bottom: 2px solid #667eea; padding-bottom: 10px;">
            Zoom Extraction Report - {account_type.title()} Account
        </h2>

        <div style="background: #f5f5f5; padding: 15px; border-radius: 8px; margin: 20px 0;">
            <h3 style="margin-top: 0;">Execution Summary</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <tr>
                    <td style="padding: 8px; font-weight: bold;">Status:</td>
                    <td style="padding: 8px; color: {status_color}; font-weight: bold;">{status_text}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; font-weight: bold;">Account Type:</td>
                    <td style="padding: 8px;">{account_type.title()}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; font-weight: bold;">Execution Time:</td>
                    <td style="padding: 8px;">{datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; font-weight: bold;">Duration:</td>
                    <td style="padding: 8px;">{execution_time:.2f} seconds</td>
                </tr>
                <tr>
                    <td style="padding: 8px; font-weight: bold;">Sessions Processed:</td>
                    <td style="padding: 8px;">{sessions_processed}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; font-weight: bold;">Files Downloaded:</td>
                    <td style="padding: 8px;">{len(files_downloaded)}</td>
                </tr>
            </table>
        </div>
    """

    # Add files downloaded section
    if files_downloaded:
        html_body += """
        <div style="background: #e8f5e9; padding: 15px; border-radius: 8px; margin: 20px 0;">
            <h3 style="margin-top: 0; color: #2e7d32;">Files Downloaded</h3>
            <ul style="margin: 10px 0;">
        """
        for file in files_downloaded[:10]:  # Show first 10 files
            html_body += f"<li>{file}</li>"
        if len(files_downloaded) > 10:
            html_body += f"<li>... and {len(files_downloaded) - 10} more files</li>"
        html_body += "</ul></div>"

    # Add errors section if any
    if errors:
        html_body += """
        <div style="background: #ffebee; padding: 15px; border-radius: 8px; margin: 20px 0;">
            <h3 style="margin-top: 0; color: #c62828;">Errors Encountered</h3>
            <ul style="margin: 10px 0; color: #c62828;">
        """
        for error in errors[:5]:  # Show first 5 errors
            html_body += f"<li>{error}</li>"
        if len(errors) > 5:
            html_body += f"<li>... and {len(errors) - 5} more errors</li>"
        html_body += "</ul></div>"

    # Add dashboard links
    html_body += """
        <div style="background: #f5f5f5; padding: 15px; border-radius: 8px; margin: 20px 0;">
            <h3 style="margin-top: 0;">Quick Links</h3>
            <ul style="list-style: none; padding: 0;">
                <li style="padding: 5px 0;">
                    📊 <a href="https://docs.google.com/spreadsheets/d/1WYwqgV9Mz1WPGwEVlHFijF-hekM5YcZfA1vRKvUNvRY/edit"
                       style="color: #667eea; text-decoration: none;">Sessions Report</a>
                </li>
                <li style="padding: 5px 0;">
                    📋 <a href="https://docs.google.com/spreadsheets/d/1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8/edit"
                       style="color: #667eea; text-decoration: none;">Attendance Tracker</a>
                </li>
    """

    if account_type == "admin":
        html_body += """
                <li style="padding: 5px 0;">
                    📁 <a href="https://drive.google.com/drive/folders/1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"
                       style="color: #667eea; text-decoration: none;">Admin Drive Folder</a>
                </li>
        """
    else:
        html_body += """
                <li style="padding: 5px 0;">
                    📁 <a href="https://drive.google.com/drive/folders/19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9"
                       style="color: #667eea; text-decoration: none;">Personal Drive Folder</a>
                </li>
        """

    html_body += """
            </ul>
        </div>

        <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; font-size: 12px;">
            <p>This is an automated report from the GenWise Zoom Extraction System.</p>
            <p>Report generated at {timestamp}</p>
        </div>
    </body>
    </html>
    """.format(timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S IST'))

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
        print(f"Email report sent successfully to {recipient}")
        return True
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False

def send_simple_notification(
    subject: str,
    message: str,
    recipient: str = "rajesh@genwise.in"
) -> bool:
    """Send a simple text notification email."""

    # Email configuration
    smtp_server = "smtp.gmail.com"
    smtp_port = 587

    # Get credentials from environment
    sender_email = os.getenv("GMAIL_USERNAME", "")
    sender_password = os.getenv("GMAIL_APP_PASSWORD", "")

    if not sender_email or not sender_password:
        print("Error: Gmail credentials not configured")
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
        print("Error: Could not find Gmail credentials")
        return False

    # Create message
    msg = MIMEText(message)
    msg['Subject'] = subject
    msg['From'] = sender_email
    msg['To'] = recipient

    # Send email
    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        print(f"Notification sent to {recipient}")
        return True
    except Exception as e:
        print(f"Failed to send notification: {e}")
        return False

if __name__ == "__main__":
    # Test the email system
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "test":
        # Send test email
        result = send_simple_notification(
            subject="Test - Zoom Extraction Email System",
            message=f"This is a test email from the Zoom extraction system.\nTimestamp: {datetime.now()}",
            recipient="rajesh@genwise.in"
        )
        if result:
            print("Test email sent successfully!")
        else:
            print("Failed to send test email. Check credentials.")
    else:
        # Send sample report
        result = send_extraction_report(
            account_type="test",
            sessions_processed=0,
            files_downloaded=[],
            errors=[],
            execution_time=0.0,
            recipient="rajesh@genwise.in"
        )
        if result:
            print("Sample report sent successfully!")