#!/usr/bin/env python3
"""
Verify that duplicate folder cleanup was successful.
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

ADMIN_FOLDER_ID = "1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"

def get_drive_service():
    """Get authenticated Google Drive service."""
    credentials = service_account.Credentials.from_service_account_file(
        config.GOOGLE_CREDENTIALS_FILE,
        scopes=['https://www.googleapis.com/auth/drive']
    )
    return build('drive', 'v3', credentials=credentials)

def verify_folder_exists(drive_service, folder_id: str) -> bool:
    """Check if a folder exists and is accessible."""
    try:
        if config.USE_SHARED_DRIVE:
            result = drive_service.files().get(
                fileId=folder_id,
                supportsAllDrives=True,
                fields="id,name,trashed"
            ).execute()
        else:
            result = drive_service.files().get(
                fileId=folder_id,
                fields="id,name,trashed"
            ).execute()

        if result.get('trashed', False):
            return False
        return True
    except Exception as e:
        if "404" in str(e) or "notFound" in str(e):
            return False
        logger.error(f"Error checking folder {folder_id}: {e}")
        return False

def main():
    """Main verification function."""
    logger.info("Verifying duplicate folder cleanup...")

    drive_service = get_drive_service()

    # List of duplicate folder IDs that should have been deleted
    duplicate_folder_ids = [
        "11TgqyBJlUNLQPYMJ1LqD0FbdFOw2BvSp",  # M3 duplicate
        "1yOaI0l_CqX7dexaFtSxJfGWnKQRTVUsi",  # My Misconception Mentor duplicate
        "1UDaajA-cvjh8wMFbLWeROoS0LuaS0n6O",  # Convocation duplicate
        "1Te9SsPGrb8DhIZ6XBY_KDP5gE5iPYfvu"   # Think Like a Topper duplicate
    ]

    course_names = [
        "M3",
        "My Misconception Mentor",
        "Convocation Gifted Summer Program Online",
        "Think Like a Topper: Narrative Thinking for Exam Success"
    ]

    all_clean = True

    for i, folder_id in enumerate(duplicate_folder_ids):
        course_name = course_names[i]
        exists = verify_folder_exists(drive_service, folder_id)

        if exists:
            logger.error(f"❌ Duplicate folder for '{course_name}' still exists: {folder_id}")
            all_clean = False
        else:
            logger.info(f"✅ Duplicate folder for '{course_name}' successfully deleted: {folder_id}")

    # Now list current course folders to verify no duplicates remain
    logger.info("\nListing current course folders in admin directory...")

    query = f"'{ADMIN_FOLDER_ID}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"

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

    folders = results.get('files', [])
    course_names_found = [folder['name'] for folder in folders]

    # Check for any remaining duplicates
    from collections import Counter
    name_counts = Counter(course_names_found)
    duplicates_found = {name: count for name, count in name_counts.items() if count > 1}

    if duplicates_found:
        logger.error(f"❌ Still found duplicates: {duplicates_found}")
        all_clean = False
    else:
        logger.info("✅ No duplicate course names found!")

    logger.info(f"\nTotal course folders: {len(folders)}")
    logger.info("Course folders:")
    for folder in sorted(folders, key=lambda x: x['name']):
        logger.info(f"  - {folder['name']}")

    if all_clean:
        logger.info("\n🎉 SUCCESS: All duplicate folders have been successfully cleaned up!")
    else:
        logger.error("\n❌ CLEANUP INCOMPLETE: Some issues remain")

if __name__ == "__main__":
    main()