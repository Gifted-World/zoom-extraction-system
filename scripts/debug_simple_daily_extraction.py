#!/usr/bin/env python3
"""
DEBUG VERSION: Simple daily extraction script with enhanced logging.
This version includes detailed timestamp logging at every step to identify where hangs occur.
"""

import os
import sys
import json
import logging
import asyncio
import tempfile
import requests
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from googleapiclient.discovery import build
from google.oauth2 import service_account

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from app.services.zoom_client import get_oauth_token, list_recordings, download_transcript, get_meeting_participants
from app.services.drive_manager import create_folder_structure, upload_file, upload_content, get_drive_service

# Set up enhanced DEBUG logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s.%(msecs)03d - [%(levelname)s] - %(funcName)s:%(lineno)d - %(message)s",
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(f"/Users/rajeshpanchanathan/Documents/genwise/projects/zoom-extraction-system/logs/DEBUG_extraction_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
    ]
)
logger = logging.getLogger(__name__)

# Sheet configuration
SHEET_NAME = "Zoom Sessions Report"
SHEET_ID_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "zoom_sessions_sheet_id.txt")

def log_step(step_name: str, details: str = ""):
    """Log a step with timestamp and optional details."""
    logger.info(f"[STEP] {step_name} | {details}")
    print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {step_name} {details}")

def log_error(error_msg: str, exception: Exception = None):
    """Log an error with timestamp and exception details."""
    logger.error(f"[ERROR] {error_msg}")
    if exception:
        logger.error(f"[EXCEPTION] {type(exception).__name__}: {str(exception)}")
    print(f"[ERROR at {datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {error_msg}")

class SimpleZoomExtractor:
    def __init__(self):
        log_step("INIT START", "Creating SimpleZoomExtractor instance")
        self.accounts = self._setup_accounts()
        self.temp_dir = tempfile.mkdtemp()
        self.drive_service = None
        self.sheets_service = None
        self._init_sheets_service()
        log_step("INIT COMPLETE", f"Temp dir: {self.temp_dir}")

    def _setup_accounts(self) -> List[Dict[str, str]]:
        """Setup admin accounts for processing."""
        log_step("SETUP ACCOUNTS", "Configuring 3 admin accounts")
        accounts = [
            {
                "client_id": config.ZOOM_CLIENT_ID,
                "client_secret": config.ZOOM_CLIENT_SECRET,
                "account_id": config.ZOOM_ACCOUNT_ID,
                "account_type": "admin",
                "users": ["sowmya@genwise.in", "janani@genwise.in", "rajesh@genwise.in"]
            }
        ]
        log_step("ACCOUNTS CONFIGURED", f"{len(accounts)} account(s) ready")
        return accounts

    def _init_sheets_service(self):
        """Initialize Google Sheets service."""
        log_step("SHEETS INIT START", "Setting up Google Sheets service")
        try:
            credentials = service_account.Credentials.from_service_account_file(
                config.GOOGLE_CREDENTIALS_FILE,
                scopes=['https://www.googleapis.com/auth/spreadsheets']
            )
            self.sheets_service = build('sheets', 'v4', credentials=credentials)
            log_step("SHEETS INIT COMPLETE", "Google Sheets service ready")
        except Exception as e:
            log_error("Failed to initialize Sheets service", e)
            self.sheets_service = None

    def get_or_create_sheet_id(self) -> Optional[str]:
        """Get existing sheet ID or create a new sheet."""
        log_step("GET SHEET ID", "Checking for existing sheet ID")

        # Check if sheet ID file exists
        if os.path.exists(SHEET_ID_FILE):
            with open(SHEET_ID_FILE, 'r') as f:
                sheet_id = f.read().strip()
                if sheet_id:
                    log_step("SHEET ID FOUND", f"ID: {sheet_id}")
                    return sheet_id

        log_step("CREATE NEW SHEET", "No existing sheet found, creating new")
        # Create new sheet
        if not self.sheets_service:
            log_error("Cannot create sheet - Sheets service not initialized")
            return None

        try:
            spreadsheet = {
                'properties': {
                    'title': f'Zoom Sessions Report - {datetime.now().strftime("%Y-%m-%d")}'
                },
                'sheets': [{
                    'properties': {
                        'title': SHEET_NAME
                    }
                }]
            }

            result = self.sheets_service.spreadsheets().create(body=spreadsheet).execute()
            sheet_id = result['spreadsheetId']

            # Save sheet ID for future use
            with open(SHEET_ID_FILE, 'w') as f:
                f.write(sheet_id)

            log_step("SHEET CREATED", f"New sheet ID: {sheet_id}")
            return sheet_id

        except Exception as e:
            log_error("Failed to create sheet", e)
            return None

    def update_sheet(self, meeting_data: Dict[str, Any], folder_id: str):
        """Update Google Sheets with session data."""
        log_step("UPDATE SHEET START", f"Meeting: {meeting_data.get('topic', 'Unknown')}")

        sheet_id = self.get_or_create_sheet_id()
        if not sheet_id:
            log_error("No sheet ID available")
            return

        try:
            # Prepare row data
            row_data = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                meeting_data.get('topic', ''),
                meeting_data.get('start_time', ''),
                str(meeting_data.get('duration', 0)),
                meeting_data.get('host_email', ''),
                f"https://drive.google.com/drive/folders/{folder_id}",
                meeting_data.get('recording_count', 0),
                'Completed'
            ]

            # Append row to sheet
            body = {'values': [row_data]}

            self.sheets_service.spreadsheets().values().append(
                spreadsheetId=sheet_id,
                range=f"{SHEET_NAME}!A:H",
                valueInputOption='RAW',
                body=body
            ).execute()

            log_step("SHEET UPDATED", f"Added row for meeting {meeting_data.get('uuid', '')[:8]}...")

        except Exception as e:
            log_error(f"Failed to update sheet for meeting {meeting_data.get('topic', '')}", e)

    async def process_recording(self, meeting_data: Dict[str, Any], oauth_token: str, account_type: str) -> bool:
        """Process a single recording with enhanced logging."""
        meeting_topic = meeting_data.get('topic', 'Unknown')
        meeting_uuid = meeting_data.get('uuid', 'Unknown')

        log_step("PROCESS RECORDING START", f"Topic: {meeting_topic}, UUID: {meeting_uuid[:8]}...")

        try:
            # Create folder structure
            log_step("CREATE FOLDER", f"Starting folder creation for: {meeting_topic}")
            start_time = time.time()

            folder_data = await create_folder_structure(
                meeting_topic=meeting_topic,
                session_date=meeting_data.get('start_time', ''),
                account_type=account_type
            )

            log_step("FOLDER CREATED", f"Folder ID: {folder_data['folder_id']} (took {time.time()-start_time:.2f}s)")

            # Get recording files
            log_step("GET RECORDING FILES", f"Fetching files for UUID: {meeting_uuid[:8]}...")
            recording_files = meeting_data.get('recording_files', [])

            for idx, file_info in enumerate(recording_files):
                file_type = file_info.get('file_type', '')
                log_step(f"PROCESS FILE {idx+1}/{len(recording_files)}", f"Type: {file_type}")

                try:
                    # Map file types to our naming convention
                    if file_type == 'TRANSCRIPT':
                        filename = 'transcript.vtt'
                    elif file_type == 'CHAT':
                        filename = 'chat_log.txt'
                    elif file_type == 'SUMMARY':
                        filename = 'ai_summary.json'
                    elif file_type == 'MP4':
                        filename = 'recording_with_speaker.mp4'
                    elif file_type == 'M4A':
                        filename = 'audio_recording.m4a'
                    elif file_type == 'TIMELINE':
                        filename = 'TIMELINE_timeline.txt'
                    else:
                        filename = f'{file_type.lower()}_file'

                    # Download and upload file
                    download_url = file_info.get('download_url')
                    if download_url:
                        log_step(f"DOWNLOAD FILE", f"Downloading {filename}")
                        start_dl = time.time()

                        # Add timeout to download request
                        response = requests.get(
                            download_url,
                            headers={'Authorization': f'Bearer {oauth_token}'},
                            timeout=60  # 60 second timeout per file
                        )

                        if response.status_code == 200:
                            log_step(f"DOWNLOAD COMPLETE", f"{filename} downloaded in {time.time()-start_dl:.2f}s")

                            # Upload to Drive
                            log_step(f"UPLOAD FILE", f"Uploading {filename} to Drive")
                            start_ul = time.time()

                            file_path = os.path.join(self.temp_dir, filename)
                            with open(file_path, 'wb') as f:
                                f.write(response.content)

                            upload_file(file_path, folder_data['folder_id'], filename)
                            log_step(f"UPLOAD COMPLETE", f"{filename} uploaded in {time.time()-start_ul:.2f}s")

                            # Clean up temp file
                            os.remove(file_path)
                        else:
                            log_error(f"Download failed for {filename}: HTTP {response.status_code}")

                except Exception as file_error:
                    log_error(f"Error processing file {file_type}", file_error)
                    continue

            # Update sheet
            log_step("UPDATE SHEET", "Adding session to Google Sheets")
            self.update_sheet(meeting_data, folder_data['folder_id'])

            log_step("RECORDING PROCESSED", f"Successfully completed: {meeting_topic}")
            return True

        except Exception as e:
            log_error(f"Failed to process recording: {meeting_topic}", e)
            return False

    async def run_extraction(self):
        """Run the extraction process with enhanced logging and timeouts."""
        log_step("EXTRACTION START", f"Starting at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        sessions_processed = 0
        errors = []

        for account in self.accounts:
            log_step("PROCESS ACCOUNT", f"Type: {account['account_type']}")

            # Get OAuth token
            log_step("GET OAUTH TOKEN", "Requesting token from Zoom")
            try:
                oauth_token = get_oauth_token(
                    account['client_id'],
                    account['client_secret'],
                    account['account_id']
                )
                log_step("OAUTH SUCCESS", "Token obtained")
            except Exception as e:
                log_error("Failed to get OAuth token", e)
                errors.append(f"OAuth failed: {str(e)}")
                continue

            # Process each user
            for user_email in account['users']:
                log_step("PROCESS USER", f"Email: {user_email}")

                try:
                    # Get recordings from Sep 20 to today (extended range to catch M3 sessions)
                    log_step("FETCH RECORDINGS", f"Getting recordings for {user_email} from Sep 20")

                    yesterday = "2025-09-20"  # Target Sep 20 M3 sessions
                    today = datetime.now().strftime('%Y-%m-%d')

                    recordings = list_recordings(
                        oauth_token=oauth_token,
                        from_date=yesterday,
                        to_date=today,
                        user_id=user_email
                    )

                    log_step("RECORDINGS FOUND", f"Found {len(recordings.get('meetings', []))} meeting(s)")

                    # Process each recording
                    for idx, meeting in enumerate(recordings.get('meetings', [])):
                        log_step(f"MEETING {idx+1}/{len(recordings.get('meetings', []))}",
                                f"Topic: {meeting.get('topic', 'Unknown')}")

                        success = await self.process_recording(
                            meeting_data=meeting,
                            oauth_token=oauth_token,
                            account_type=account['account_type']
                        )

                        if success:
                            sessions_processed += 1
                        else:
                            errors.append(f"Failed: {meeting.get('topic', 'Unknown')}")

                except Exception as user_error:
                    log_error(f"Error processing user {user_email}", user_error)
                    errors.append(f"User {user_email}: {str(user_error)}")

        log_step("EXTRACTION COMPLETE", f"Processed {sessions_processed} sessions, {len(errors)} errors")

        if errors:
            log_step("ERRORS SUMMARY", f"{len(errors)} error(s) occurred")
            for error in errors[:5]:  # Show first 5 errors
                logger.error(f"  - {error}")

        return sessions_processed, errors

async def main():
    """Main execution with timeout protection."""
    log_step("MAIN START", "Debug extraction script started")

    try:
        extractor = SimpleZoomExtractor()
        sessions, errors = await extractor.run_extraction()

        log_step("MAIN COMPLETE", f"Finished: {sessions} sessions, {len(errors)} errors")

        # Print summary
        print(f"\n{'='*60}")
        print(f"DEBUG EXTRACTION COMPLETE")
        print(f"Sessions processed: {sessions}")
        print(f"Errors: {len(errors)}")
        print(f"Log file: logs/DEBUG_extraction_{datetime.now().strftime('%Y%m%d')}*.log")
        print(f"{'='*60}\n")

        return 0 if len(errors) == 0 else 1

    except Exception as e:
        log_error("Fatal error in main", e)
        return 1

if __name__ == "__main__":
    import asyncio
    sys.exit(asyncio.run(main()))