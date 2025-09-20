#!/usr/bin/env python3
"""
Force delete specific duplicate folders that still exist.
"""

import os
import sys
import logging
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def get_drive_service():
    """Get authenticated Google Drive service."""
    credentials = service_account.Credentials.from_service_account_file(
        config.GOOGLE_CREDENTIALS_FILE,
        scopes=['https://www.googleapis.com/auth/drive']
    )
    return build('drive', 'v3', credentials=credentials)

def trash_folder(drive_service, folder_id: str, folder_name: str):
    """Move a folder to trash."""
    try:
        # First check if folder has any contents
        query = f"'{folder_id}' in parents and trashed = false"

        if config.USE_SHARED_DRIVE:
            results = drive_service.files().list(
                q=query,
                corpora="drive",
                driveId=config.GOOGLE_SHARED_DRIVE_ID,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
                fields="files(id,name)"
            ).execute()
        else:
            results = drive_service.files().list(
                q=query,
                fields="files(id,name)"
            ).execute()

        files = results.get('files', [])
        if files:
            logger.warning(f"Folder {folder_name} ({folder_id}) still contains {len(files)} items:")
            for file in files:
                logger.warning(f"  - {file['name']} ({file['id']})")
            return False

        # Move to trash
        if config.USE_SHARED_DRIVE:
            drive_service.files().update(
                fileId=folder_id,
                body={'trashed': True},
                supportsAllDrives=True
            ).execute()
        else:
            drive_service.files().update(
                fileId=folder_id,
                body={'trashed': True}
            ).execute()

        logger.info(f"✅ Moved '{folder_name}' to trash: {folder_id}")
        return True

    except Exception as e:
        if "404" in str(e) or "notFound" in str(e):
            logger.info(f"✅ Folder '{folder_name}' already deleted: {folder_id}")
            return True
        else:
            logger.error(f"❌ Error trashing folder '{folder_name}' ({folder_id}): {e}")
            return False

def main():
    """Main function to force delete duplicate folders."""
    logger.info("Force deleting remaining duplicate folders...")

    drive_service = get_drive_service()

    # Specific duplicate folder IDs to delete
    duplicates_to_delete = [
        ("11TgqyBJlUNLQPYMJ1LqD0FbdFOw2BvSp", "M3 (duplicate)"),
        ("1yOaI0l_CqX7dexaFtSxJfGWnKQRTVUsi", "My Misconception Mentor (duplicate)"),
        ("1UDaajA-cvjh8wMFbLWeROoS0LuaS0n6O", "Convocation Gifted Summer Program Online (duplicate)"),
        ("1Te9SsPGrb8DhIZ6XBY_KDP5gE5iPYfvu", "Think Like a Topper: Narrative Thinking for Exam Success (duplicate)")
    ]

    success_count = 0
    for folder_id, folder_name in duplicates_to_delete:
        if trash_folder(drive_service, folder_id, folder_name):
            success_count += 1

    logger.info(f"\nProcessed {len(duplicates_to_delete)} duplicate folders")
    logger.info(f"Successfully deleted: {success_count}")

    if success_count == len(duplicates_to_delete):
        logger.info("🎉 All duplicate folders have been deleted!")
    else:
        logger.warning(f"⚠️  {len(duplicates_to_delete) - success_count} folders could not be deleted")

if __name__ == "__main__":
    main()