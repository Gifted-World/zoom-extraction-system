#!/usr/bin/env python3
"""
Fix duplicate course folders in admin directory.
Merges session folders from duplicates into originals and deletes empty duplicates.
"""

import os
import sys
import logging
from typing import Dict, List, Set
from collections import defaultdict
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

def list_course_folders(drive_service, parent_folder_id: str) -> List[Dict]:
    """List all course folders in the admin directory."""
    try:
        query = f"'{parent_folder_id}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"

        if config.USE_SHARED_DRIVE:
            results = drive_service.files().list(
                q=query,
                corpora="drive",
                driveId=config.GOOGLE_SHARED_DRIVE_ID,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
                fields="files(id,name,createdTime,modifiedTime)"
            ).execute()
        else:
            results = drive_service.files().list(
                q=query,
                fields="files(id,name,createdTime,modifiedTime)"
            ).execute()

        folders = results.get('files', [])
        logger.info(f"Found {len(folders)} course folders in admin directory")

        # Sort by creation time (older first)
        folders.sort(key=lambda x: x['createdTime'])

        return folders

    except Exception as e:
        logger.error(f"Error listing course folders: {e}")
        return []

def find_duplicates(folders: List[Dict]) -> Dict[str, List[Dict]]:
    """Find duplicate course folders grouped by name."""
    folder_groups = defaultdict(list)

    for folder in folders:
        folder_name = folder['name']
        folder_groups[folder_name].append(folder)

    # Return only groups with duplicates
    duplicates = {name: folders for name, folders in folder_groups.items() if len(folders) > 1}

    logger.info(f"Found duplicates for {len(duplicates)} course names:")
    for name, folder_list in duplicates.items():
        logger.info(f"  - {name}: {len(folder_list)} folders")
        for folder in folder_list:
            logger.info(f"    * {folder['id']} (created: {folder['createdTime']})")

    return duplicates

def list_session_folders(drive_service, course_folder_id: str) -> List[Dict]:
    """List all session folders within a course folder."""
    try:
        query = f"'{course_folder_id}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"

        if config.USE_SHARED_DRIVE:
            results = drive_service.files().list(
                q=query,
                corpora="drive",
                driveId=config.GOOGLE_SHARED_DRIVE_ID,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
                fields="files(id,name,createdTime)"
            ).execute()
        else:
            results = drive_service.files().list(
                q=query,
                fields="files(id,name,createdTime)"
            ).execute()

        return results.get('files', [])

    except Exception as e:
        logger.error(f"Error listing session folders: {e}")
        return []

def move_folder(drive_service, folder_id: str, old_parent_id: str, new_parent_id: str):
    """Move a folder from one parent to another."""
    try:
        if config.USE_SHARED_DRIVE:
            drive_service.files().update(
                fileId=folder_id,
                addParents=new_parent_id,
                removeParents=old_parent_id,
                supportsAllDrives=True
            ).execute()
        else:
            drive_service.files().update(
                fileId=folder_id,
                addParents=new_parent_id,
                removeParents=old_parent_id
            ).execute()

        logger.info(f"Moved folder {folder_id} from {old_parent_id} to {new_parent_id}")

    except Exception as e:
        logger.error(f"Error moving folder {folder_id}: {e}")
        raise

def delete_folder(drive_service, folder_id: str):
    """Delete an empty folder."""
    try:
        if config.USE_SHARED_DRIVE:
            drive_service.files().delete(
                fileId=folder_id,
                supportsAllDrives=True
            ).execute()
        else:
            drive_service.files().delete(fileId=folder_id).execute()

        logger.info(f"Deleted empty folder {folder_id}")

    except Exception as e:
        if "notFound" in str(e) or "404" in str(e):
            logger.info(f"Folder {folder_id} already deleted or not found - continuing")
        else:
            logger.error(f"Error deleting folder {folder_id}: {e}")
            # Don't raise - continue with other duplicates

def fix_duplicate_course_folders():
    """Main function to fix duplicate course folders."""
    logger.info("Starting duplicate folder cleanup in admin directory")

    drive_service = get_drive_service()

    # Step 1: List all course folders
    course_folders = list_course_folders(drive_service, ADMIN_FOLDER_ID)
    if not course_folders:
        logger.error("No course folders found in admin directory")
        return

    # Step 2: Find duplicates
    duplicates = find_duplicates(course_folders)
    if not duplicates:
        logger.info("No duplicate course folders found!")
        return

    # Step 3: Process each duplicate group
    for course_name, duplicate_folders in duplicates.items():
        logger.info(f"\nProcessing duplicates for: {course_name}")

        # Sort by creation time (oldest first)
        duplicate_folders.sort(key=lambda x: x['createdTime'])

        # Keep the oldest folder as the target
        target_folder = duplicate_folders[0]
        duplicate_to_merge = duplicate_folders[1:]

        logger.info(f"Target folder (keeping): {target_folder['id']} (created: {target_folder['createdTime']})")

        # Process each duplicate folder
        for dup_folder in duplicate_to_merge:
            logger.info(f"Processing duplicate: {dup_folder['id']} (created: {dup_folder['createdTime']})")

            # Get session folders from duplicate
            session_folders = list_session_folders(drive_service, dup_folder['id'])
            logger.info(f"  Found {len(session_folders)} session folders to move")

            # Move each session folder to target
            for session_folder in session_folders:
                logger.info(f"  Moving session: {session_folder['name']}")
                move_folder(
                    drive_service,
                    session_folder['id'],
                    dup_folder['id'],  # old parent
                    target_folder['id']  # new parent
                )

            # Delete the now-empty duplicate folder
            logger.info(f"  Deleting empty duplicate folder: {dup_folder['id']}")
            delete_folder(drive_service, dup_folder['id'])

    logger.info("\nDuplicate folder cleanup completed!")

if __name__ == "__main__":
    fix_duplicate_course_folders()