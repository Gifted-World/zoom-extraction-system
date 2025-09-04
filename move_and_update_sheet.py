#!/usr/bin/env python3
"""
Move the Zoom Sessions sheet to target Google Drive folder and update it with all sessions.
"""

import os
import sys
import json
import logging
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import config
from scripts.simple_daily_extraction import SimpleZoomExtractor

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def move_sheet_to_target_folder():
    """Move the current sheet to the target Google Drive folder."""
    try:
        # Initialize services
        creds = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
        )
        drive_service = build('drive', 'v3', credentials=creds)
        
        current_sheet_id = config.ZOOM_REPORT_ID
        target_folder_id = config.GOOGLE_DRIVE_ROOT_FOLDER
        
        logger.info(f"Moving sheet {current_sheet_id} to folder {target_folder_id}")
        
        # Get current sheet info
        sheet_info = drive_service.files().get(
            fileId=current_sheet_id,
            fields='name,parents',
            supportsAllDrives=True
        ).execute()
        
        current_parents = sheet_info.get('parents', [])
        logger.info(f"Current sheet name: {sheet_info['name']}")
        logger.info(f"Current parents: {current_parents}")
        
        # Move to target folder
        if config.USE_SHARED_DRIVE:
            # For shared drives, we need to add the new parent and remove old ones
            drive_service.files().update(
                fileId=current_sheet_id,
                addParents=target_folder_id,
                removeParents=','.join(current_parents) if current_parents else '',
                supportsAllDrives=True
            ).execute()
        else:
            drive_service.files().update(
                fileId=current_sheet_id,
                addParents=target_folder_id,
                removeParents=','.join(current_parents) if current_parents else ''
            ).execute()
        
        logger.info(f"✅ Successfully moved sheet to target folder!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error moving sheet: {e}")
        return False

def update_sheet_with_all_sessions():
    """Update the sheet with all sessions from the target Google Drive folder."""
    try:
        logger.info("🔄 Updating sheet with all sessions from target folder...")
        
        # Initialize extractor
        extractor = SimpleZoomExtractor()
        
        # This will automatically update the sheet with all sessions from Drive
        sheet_url = extractor.update_session_report()
        
        if sheet_url:
            logger.info(f"✅ Sheet updated successfully!")
            logger.info(f"🔗 Sheet URL: {sheet_url}")
            return sheet_url
        else:
            logger.error("❌ Failed to update sheet")
            return None
            
    except Exception as e:
        logger.error(f"❌ Error updating sheet: {e}")
        return None

def main():
    """Main function."""
    logger.info("🚀 Starting sheet migration and update process...")
    
    # Step 1: Move sheet to target folder
    logger.info("\n📁 Step 1: Moving sheet to target Google Drive folder...")
    move_success = move_sheet_to_target_folder()
    
    if not move_success:
        logger.error("❌ Failed to move sheet. Aborting.")
        return
    
    # Step 2: Update sheet with all sessions
    logger.info("\n📊 Step 2: Updating sheet with all sessions...")
    sheet_url = update_sheet_with_all_sessions()
    
    if sheet_url:
        logger.info("\n🎉 Migration and update completed successfully!")
        logger.info(f"🔗 Your updated sheet: {sheet_url}")
        
        # Show folder info
        target_folder_url = f"https://drive.google.com/drive/folders/{config.GOOGLE_DRIVE_ROOT_FOLDER}"
        logger.info(f"📂 Target folder: {target_folder_url}")
    else:
        logger.error("\n❌ Failed to complete the process")

if __name__ == "__main__":
    main()