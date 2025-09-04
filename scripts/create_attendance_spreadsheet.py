#!/usr/bin/env python3
"""
Create consolidated attendance spreadsheet with meeting_uuid, dates, user details, and duration data.
"""

import os
import sys
import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
from googleapiclient.discovery import build
from google.oauth2 import service_account

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from app.services.drive_manager import get_drive_service
from scripts.simple_daily_extraction import SimpleZoomExtractor

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(f"/Users/rajeshpanchanathan/Documents/genwise/projects/zoom-extraction-system/logs/attendance_spreadsheet_{datetime.now().strftime('%Y%m%d')}.log")
    ]
)
logger = logging.getLogger(__name__)

# Attendance sheet configuration
ATTENDANCE_SHEET_NAME = "Consolidated Attendance Report"
ATTENDANCE_SHEET_ID_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "attendance_sheet_id.txt")

class AttendanceSpreadsheetManager:
    def __init__(self):
        self.extractor = SimpleZoomExtractor()
        self.extractor._init_sheets_service()
        self.drive_service = get_drive_service()
        self.sheets_service = self.extractor.sheets_service

    def get_or_create_attendance_sheet(self) -> str:
        """Get existing attendance sheet ID or create a new one."""
        
        # Check if we have a stored sheet ID
        if os.path.exists(ATTENDANCE_SHEET_ID_FILE):
            with open(ATTENDANCE_SHEET_ID_FILE, 'r') as f:
                sheet_id = f.read().strip()
            
            # Verify the sheet still exists
            try:
                self.sheets_service.spreadsheets().get(spreadsheetId=sheet_id).execute()
                logger.info(f"Using existing attendance sheet: {sheet_id}")
                return sheet_id
            except Exception as e:
                logger.warning(f"Existing attendance sheet not found: {e}")
        
        # Create a new sheet
        return self.create_new_attendance_sheet()

    def create_new_attendance_sheet(self) -> str:
        """Create a new consolidated attendance Google Sheet."""
        try:
            # Create sheet directly in target folder using Drive API
            file_metadata = {
                'name': ATTENDANCE_SHEET_NAME,
                'mimeType': 'application/vnd.google-apps.spreadsheet',
                'parents': [config.GOOGLE_DRIVE_ROOT_FOLDER]
            }
            
            if config.USE_SHARED_DRIVE:
                file = self.drive_service.files().create(
                    body=file_metadata,
                    supportsAllDrives=True
                ).execute()
            else:
                file = self.drive_service.files().create(
                    body=file_metadata
                ).execute()
            
            spreadsheet_id = file['id']
            
            # Create header row for attendance data
            headers = [
                'Meeting UUID',
                'Meeting Topic',
                'Meeting Date',
                'Meeting Duration (minutes)',
                'Host Name',
                'Host Email',
                'Account Type',
                'Participant Name',
                'Participant Email', 
                'Join Time',
                'Leave Time',
                'Participant Duration (seconds)',
                'Status',
                'User ID',
                'Participant ID'
            ]
            
            body = {'values': [headers]}
            
            self.sheets_service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range='A1',
                valueInputOption='RAW',
                body=body
            ).execute()
            
            # Format the header row
            format_body = {
                'requests': [
                    {
                        'repeatCell': {
                            'range': {
                                'sheetId': 0,
                                'startRowIndex': 0,
                                'endRowIndex': 1
                            },
                            'cell': {
                                'userEnteredFormat': {
                                    'backgroundColor': {'red': 0.2, 'green': 0.6, 'blue': 0.2},
                                    'textFormat': {
                                        'foregroundColor': {'red': 1.0, 'green': 1.0, 'blue': 1.0},
                                        'bold': True
                                    }
                                }
                            },
                            'fields': 'userEnteredFormat(backgroundColor,textFormat)'
                        }
                    }
                ]
            }
            
            self.sheets_service.spreadsheets().batchUpdate(
                spreadsheetId=spreadsheet_id,
                body=format_body
            ).execute()
            
            # Make the sheet publicly viewable
            self.drive_service.permissions().create(
                fileId=spreadsheet_id,
                body={'role': 'reader', 'type': 'anyone'},
                supportsAllDrives=True
            ).execute()
            
            # Store the sheet ID
            with open(ATTENDANCE_SHEET_ID_FILE, 'w') as f:
                f.write(spreadsheet_id)
            
            logger.info(f"Created new attendance sheet: {spreadsheet_id}")
            return spreadsheet_id
            
        except Exception as e:
            logger.error(f"Error creating new attendance sheet: {e}")
            return ""

    def get_existing_attendance_records(self, sheet_id: str) -> set:
        """Get existing attendance records (meeting_uuid + participant combination) from the sheet."""
        try:
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=sheet_id,
                range='A:O'  # All columns
            ).execute()
            
            values = result.get('values', [])
            # Skip header row and create unique keys
            existing_records = set()
            for row in values[1:]:  # Skip header
                if len(row) >= 8:  # Ensure we have meeting_uuid and participant name
                    meeting_uuid = row[0] if len(row) > 0 else ""
                    participant_name = row[7] if len(row) > 7 else ""
                    join_time = row[9] if len(row) > 9 else ""
                    if meeting_uuid and participant_name:
                        # Create unique key with join_time to handle multiple entries per participant
                        unique_key = f"{meeting_uuid}|{participant_name}|{join_time}"
                        existing_records.add(unique_key)
            
            return existing_records
            
        except Exception as e:
            logger.error(f"Error getting existing attendance records from sheet: {e}")
            return set()

    def extract_attendance_data_from_sessions(self) -> List[Dict]:
        """Extract attendance data from all sessions in Google Drive."""
        attendance_records = []
        
        try:
            # Get all sessions from Google Drive
            all_sessions = self.extractor.get_all_sessions_from_drive()
            logger.info(f"Found {len(all_sessions)} sessions to process for attendance")
            
            for session in all_sessions:
                try:
                    # Get session folder ID
                    session_folder_id = session.get('session_folder_id')
                    if not session_folder_id:
                        continue
                        
                    # Look for attendees.json file in the session folder and nested date folders
                    attendees_files = []
                    
                    def find_attendees_and_metadata_files(folder_id, depth=0):
                        """Recursively search for attendees.json files and their corresponding metadata"""
                        if depth > 2:  # Limit recursion depth for performance
                            return []
                            
                        if config.USE_SHARED_DRIVE:
                            query = f"parents in '{folder_id}' and trashed = false"
                            results = self.drive_service.files().list(
                                q=query,
                                corpora="drive",
                                driveId=config.GOOGLE_SHARED_DRIVE_ID,
                                includeItemsFromAllDrives=True,
                                supportsAllDrives=True,
                                fields="files(id,name,mimeType)"
                            ).execute()
                        else:
                            query = f"parents in '{folder_id}' and trashed = false"
                            results = self.drive_service.files().list(
                                q=query,
                                fields="files(id,name,mimeType)"
                            ).execute()
                        
                        files = results.get('files', [])
                        found_data = []
                        
                        # Check if there's an attendees.json in current folder
                        attendees_in_folder = [f for f in files if f['name'] == 'attendees.json']
                        metadata_in_folder = [f for f in files if f['name'] in ['session_metadata.json', 'meeting_metadata.json']]
                        
                        if attendees_in_folder:
                            # Found attendees file, look for metadata in same folder
                            metadata_file = metadata_in_folder[0] if metadata_in_folder else None
                            found_data.append({
                                'attendees_file': attendees_in_folder[0],
                                'metadata_file': metadata_file,
                                'folder_id': folder_id
                            })
                        
                        # Recursively search in subfolders
                        for file in files:
                            if file['mimeType'] == 'application/vnd.google-apps.folder':
                                found_data.extend(find_attendees_and_metadata_files(file['id'], depth + 1))
                        
                        return found_data
                    
                    attendees_data_list = find_attendees_and_metadata_files(session_folder_id)
                    
                    if not attendees_data_list:
                        logger.debug(f"No attendees.json found for session: {session.get('meeting_topic', 'Unknown')}")
                        continue
                        
                    # Process each attendees file found (one per folder level)
                    for data_entry in attendees_data_list:
                        attendees_file = data_entry['attendees_file']
                        metadata_file = data_entry['metadata_file']
                        
                        # Get attendees content
                        attendees_content = self.extractor.get_file_content(attendees_file['id'])
                        if not attendees_content:
                            continue
                            
                        try:
                            attendees_list = json.loads(attendees_content)
                        except json.JSONDecodeError:
                            logger.warning(f"Invalid JSON in attendees file for session: {session.get('meeting_topic', 'Unknown')}")
                            continue
                        
                        # Get metadata if available
                        metadata = {}
                        if metadata_file:
                            metadata_content = self.extractor.get_file_content(metadata_file['id'])
                            if metadata_content:
                                try:
                                    metadata = json.loads(metadata_content)
                                except json.JSONDecodeError:
                                    logger.warning(f"Invalid JSON in metadata file")
                        
                        # Extract session info from metadata or use defaults
                        meeting_uuid = metadata.get('meeting_uuid', session.get('meeting_uuid', ''))
                        meeting_topic = metadata.get('meeting_topic', session.get('meeting_topic', ''))
                        meeting_date = metadata.get('meeting_date', session.get('date', ''))
                        if not meeting_date and metadata.get('start_time'):
                            meeting_date = metadata.get('start_time')[:10]  # Extract date part
                        meeting_duration = metadata.get('duration', session.get('duration_minutes', ''))
                        host_name = metadata.get('host_name', session.get('host_name', ''))
                        host_email = metadata.get('host_email', session.get('host_email', ''))
                        
                        # Process each participant - FILTER OUT WAITING ROOM
                        for participant in attendees_list:
                            # Skip participants who were only in waiting room
                            if participant.get('status') == 'in_waiting_room':
                                continue
                                
                            record = {
                                'meeting_uuid': meeting_uuid,
                                'meeting_topic': meeting_topic,
                                'meeting_date': meeting_date,
                                'meeting_duration_minutes': str(meeting_duration),
                                'host_name': host_name,
                                'host_email': host_email,
                                'account_type': self._determine_account_type(host_email),
                                'participant_name': participant.get('name', ''),
                                'participant_email': participant.get('user_email', ''),
                                'join_time': participant.get('join_time', ''),
                                'leave_time': participant.get('leave_time', ''),
                                'participant_duration_seconds': participant.get('duration', ''),
                                'status': participant.get('status', ''),
                                'user_id': participant.get('user_id', ''),
                                'participant_id': participant.get('id', participant.get('participant_user_id', ''))
                            }
                            attendance_records.append(record)
                        
                except Exception as e:
                    logger.error(f"Error processing session {session.get('meeting_topic', 'Unknown')}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error extracting attendance data from sessions: {e}")
            
        logger.info(f"Extracted {len(attendance_records)} attendance records")
        return attendance_records

    def _determine_account_type(self, host_email: str) -> str:
        """Determine account type based on host email."""
        # You can customize this logic based on your email patterns
        if 'genwise.in' in host_email:
            return 'primary'
        else:
            return 'personal'

    def append_new_attendance_records(self, sheet_id: str, new_records: List[Dict]) -> int:
        """Append new attendance records to the sheet."""
        if not new_records:
            return 0
            
        try:
            # Prepare rows for new records
            rows = []
            for record in new_records:
                row = [
                    record.get('meeting_uuid', ''),
                    record.get('meeting_topic', ''),
                    record.get('meeting_date', ''),
                    record.get('meeting_duration_minutes', ''),
                    record.get('host_name', ''),
                    record.get('host_email', ''),
                    record.get('account_type', ''),
                    record.get('participant_name', ''),
                    record.get('participant_email', ''),
                    record.get('join_time', ''),
                    record.get('leave_time', ''),
                    record.get('participant_duration_seconds', ''),
                    record.get('status', ''),
                    record.get('user_id', ''),
                    record.get('participant_id', '')
                ]
                rows.append(row)
            
            # Append to the sheet
            body = {'values': rows}
            
            self.sheets_service.spreadsheets().values().append(
                spreadsheetId=sheet_id,
                range='A1',
                valueInputOption='RAW',
                body=body
            ).execute()
            
            logger.info(f"Appended {len(new_records)} new attendance records to sheet")
            return len(new_records)
            
        except Exception as e:
            logger.error(f"Error appending attendance records to sheet: {e}")
            return 0

    def update_attendance_spreadsheet(self) -> str:
        """Update the consolidated attendance spreadsheet with all attendance data."""
        try:
            logger.info("Updating consolidated attendance spreadsheet...")
            
            # Get or create the attendance sheet
            sheet_id = self.get_or_create_attendance_sheet()
            if not sheet_id:
                logger.error("Failed to get or create attendance sheet")
                return ""
            
            # Get all attendance data from sessions
            all_attendance_records = self.extract_attendance_data_from_sessions()
            logger.info(f"Found {len(all_attendance_records)} total attendance records")
            
            # Get existing records from sheet
            existing_records = self.get_existing_attendance_records(sheet_id)
            logger.info(f"Found {len(existing_records)} existing records in sheet")
            
            # Filter out records that already exist
            new_records = []
            for record in all_attendance_records:
                # Create unique key
                unique_key = f"{record['meeting_uuid']}|{record['participant_name']}|{record['join_time']}"
                if unique_key not in existing_records:
                    new_records.append(record)
            
            # Append new records
            records_added = self.append_new_attendance_records(sheet_id, new_records)
            
            sheet_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"
            
            if records_added > 0:
                logger.info(f"Added {records_added} new attendance records to spreadsheet: {sheet_url}")
            else:
                logger.info(f"No new attendance records to add. Spreadsheet: {sheet_url}")
            
            return sheet_url
            
        except Exception as e:
            logger.error(f"Error updating attendance spreadsheet: {e}")
            return ""

async def main():
    """Main function to create/update consolidated attendance spreadsheet."""
    manager = AttendanceSpreadsheetManager()
    sheet_url = manager.update_attendance_spreadsheet()
    
    if sheet_url:
        print(f"✅ Consolidated attendance spreadsheet updated: {sheet_url}")
    else:
        print("❌ Failed to update consolidated attendance spreadsheet")

if __name__ == "__main__":
    asyncio.run(main())