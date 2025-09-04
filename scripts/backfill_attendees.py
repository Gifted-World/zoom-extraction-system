#!/usr/bin/env python3
"""
Backfill attendees.json for existing sessions.
"""

import os
import sys
import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from app.services.zoom_client import get_meeting_participants, get_meeting_details_from_uuid
from app.services.drive_manager import get_drive_service, upload_content
from scripts.simple_daily_extraction import SimpleZoomExtractor

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(f"logs/backfill_attendees_{datetime.now().strftime('%Y%m%d')}.log")
    ]
)
logger = logging.getLogger(__name__)

class AttendeeBackfiller:
    def __init__(self, test_folder_name: str = None):
        self.test_folder_name = test_folder_name
        self.extractor = SimpleZoomExtractor()
        self.extractor._init_sheets_service()

    async def backfill_attendees(self):
        try:
            logger.info("Starting attendee backfill process...")

            # Get all sessions from Google Drive
            all_sessions = self.extractor.get_all_sessions_from_drive()
            if not all_sessions:
                logger.info("No sessions found in Google Drive.")
                return

            if self.test_folder_name:
                logger.info(f"Running in test mode for folder: {self.test_folder_name}")
                sessions_to_process = [s for s in all_sessions if s.get('meeting_topic') and self.test_folder_name in s.get('meeting_topic')]
            else:
                sessions_to_process = all_sessions

            if not sessions_to_process:
                logger.warning(f"No sessions found matching the test folder name: {self.test_folder_name}")
                return

            for session in sessions_to_process:
                await self.process_session(session)

            logger.info("Attendee backfill process completed.")

        except Exception as e:
            logger.error(f"Error during attendee backfill process: {e}")

    async def process_session(self, session: Dict[str, Any]):
        try:
            meeting_uuid = session.get("meeting_uuid")
            account_type = session.get("account_type", "primary")
            session_folder_id = session.get("session_folder_id")

            if not meeting_uuid:
                logger.warning(f"Skipping session due to missing meeting_uuid: {session.get('meeting_topic')}")
                return

            meeting_details = await get_meeting_details_from_uuid(meeting_uuid, account_type)
            meeting_id = meeting_details.get("id")

            if not all([meeting_id, session_folder_id]):
                logger.warning(f"Skipping session due to missing data: {session.get('meeting_topic')}")
                return

            logger.info(f"Processing session: {session.get('meeting_topic')}")

            # Get meeting participants
            participants = await get_meeting_participants(meeting_id, account_type)
            if not participants or not participants.get("participants"):
                logger.warning(f"No participants found for meeting: {meeting_id}")
                return

            # Upload attendees.json to Google Drive
            file_id = await upload_content(
                content=json.dumps(participants.get("participants"), indent=2),
                folder_id=session_folder_id,
                file_name=config.FOLDER_STRUCTURE["files"]["attendees"],
                mime_type="application/json"
            )
            attendees_url = file_id.get("webViewLink", "")
            logger.info(f"Uploaded attendees.json: {attendees_url}")

            # Update Google Sheet
            self.update_sheet_for_session(meeting_uuid, attendees_url)

        except Exception as e:
            logger.error(f"Error processing session {session.get('meeting_topic')}: {e}")

    def update_sheet_for_session(self, meeting_uuid: str, attendees_url: str):
        try:
            sheet_id = self.extractor.get_or_create_sheet()
            if not sheet_id:
                logger.error("Failed to get or create sheet.")
                return

            # Find the row with the matching meeting UUID
            result = self.extractor.sheets_service.spreadsheets().values().get(
                spreadsheetId=sheet_id,
                range='G:G'  # Meeting UUID column
            ).execute()
            
            values = result.get('values', [])
            row_index = -1
            for i, row in enumerate(values):
                if row and row[0] == meeting_uuid:
                    row_index = i + 1
                    break

            if row_index == -1:
                logger.warning(f"Could not find session with UUID {meeting_uuid} in the sheet.")
                return

            # Update the Attendees URL cell (assuming it's column M)
            self.extractor.sheets_service.spreadsheets().values().update(
                spreadsheetId=sheet_id,
                range=f'M{row_index}',
                valueInputOption='RAW',
                body={'values': [[attendees_url]]}
            ).execute()

            logger.info(f"Updated sheet for session: {meeting_uuid}")

        except Exception as e:
            logger.error(f"Error updating sheet for session {meeting_uuid}: {e}")

async def main():
    if '--get-most-recent' in sys.argv:
        extractor = SimpleZoomExtractor()
        all_sessions = extractor.get_all_sessions_from_drive()
        if all_sessions:
            all_sessions.sort(key=lambda x: x.get('date'), reverse=True)
            print(all_sessions[0].get('meeting_topic'))
        else:
            print("No sessions found.")
        return

    # To run for a specific test folder, pass the folder name as an argument
    # For example: python scripts/backfill_attendees.py "My Test Folder"
    test_folder_name = sys.argv[1] if len(sys.argv) > 1 else None
    backfiller = AttendeeBackfiller(test_folder_name)
    await backfiller.backfill_attendees()

if __name__ == "__main__":
    asyncio.run(main())
