#!/usr/bin/env python3
"""
Browse Google Drive folders recursively and clean up duplicate files.
Handles both admin and personal account folders.
"""

import os
import sys
import logging
from datetime import datetime
from typing import Dict, List, Set, Tuple
from collections import defaultdict

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from app.services.drive_manager import get_drive_service

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(f"logs/drive_cleanup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
    ]
)
logger = logging.getLogger(__name__)

class DriveCleanupManager:
    """Manage duplicate file cleanup in Google Drive folders."""

    def __init__(self):
        self.drive_service = get_drive_service()
        self.admin_folder_id = "1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"
        self.personal_folder_id = "19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9"
        self.duplicates_found = []
        self.files_deleted = []

    def get_all_files_recursive(self, folder_id: str, folder_name: str = "") -> List[Dict]:
        """Get all files recursively from a folder."""
        all_files = []

        try:
            # Get files in current folder
            query = f"'{folder_id}' in parents and trashed=false"
            results = self.drive_service.files().list(
                q=query,
                fields="files(id,name,mimeType,size,createdTime,modifiedTime,parents)",
                pageSize=1000
            ).execute()

            files = results.get('files', [])
            logger.info(f"Found {len(files)} items in folder: {folder_name or folder_id}")

            for file in files:
                file['folder_path'] = folder_name

                if file['mimeType'] == 'application/vnd.google-apps.folder':
                    # Recursively get files from subfolders
                    subfolder_path = f"{folder_name}/{file['name']}" if folder_name else file['name']
                    logger.info(f"Scanning subfolder: {subfolder_path}")
                    subfolder_files = self.get_all_files_recursive(file['id'], subfolder_path)
                    all_files.extend(subfolder_files)
                else:
                    # Regular file
                    all_files.append(file)

        except Exception as e:
            logger.error(f"Error scanning folder {folder_id}: {e}")

        return all_files

    def find_duplicates(self, files: List[Dict]) -> Dict[str, List[Dict]]:
        """Find duplicate files based on name and size."""
        file_groups = defaultdict(list)

        # Group files by name and size
        for file in files:
            # Skip folders
            if file['mimeType'] == 'application/vnd.google-apps.folder':
                continue

            key = (file['name'], file.get('size', '0'))
            file_groups[key].append(file)

        # Filter to only groups with duplicates
        duplicates = {key: files for key, files in file_groups.items() if len(files) > 1}

        return duplicates

    def analyze_duplicates(self, duplicates: Dict[str, List[Dict]]) -> None:
        """Analyze and log duplicate files."""
        total_duplicate_groups = len(duplicates)
        total_duplicate_files = sum(len(files) - 1 for files in duplicates.values())  # -1 because we keep one

        logger.info(f"Found {total_duplicate_groups} duplicate file groups")
        logger.info(f"Total duplicate files to clean: {total_duplicate_files}")

        for (name, size), files in duplicates.items():
            logger.info(f"\nDuplicate group: {name} ({size} bytes)")
            logger.info(f"  Occurrences: {len(files)}")

            for i, file in enumerate(files):
                folder_path = file.get('folder_path', 'Unknown')
                created = file.get('createdTime', 'Unknown')
                logger.info(f"    {i+1}. {folder_path} (created: {created[:10]})")

        self.duplicates_found.extend([
            {
                'name': name,
                'size': size,
                'count': len(files),
                'files': files
            } for (name, size), files in duplicates.items()
        ])

    def clean_duplicates(self, duplicates: Dict[str, List[Dict]], dry_run: bool = True) -> None:
        """Clean up duplicate files, keeping the most recent one."""
        logger.info(f"Cleaning duplicates (dry_run={dry_run})")

        for (name, size), files in duplicates.items():
            if len(files) <= 1:
                continue

            # Sort by creation time, keep the newest
            files_sorted = sorted(files, key=lambda f: f.get('createdTime', ''), reverse=True)
            files_to_keep = files_sorted[0]
            files_to_delete = files_sorted[1:]

            logger.info(f"\nProcessing duplicates of: {name}")
            logger.info(f"  Keeping: {files_to_keep.get('folder_path', 'Unknown')} (created: {files_to_keep.get('createdTime', 'Unknown')[:10]})")

            for file_to_delete in files_to_delete:
                folder_path = file_to_delete.get('folder_path', 'Unknown')
                created = file_to_delete.get('createdTime', 'Unknown')[:10]

                if dry_run:
                    logger.info(f"  [DRY RUN] Would delete: {folder_path} (created: {created})")
                else:
                    try:
                        self.drive_service.files().delete(fileId=file_to_delete['id']).execute()
                        logger.info(f"  ✅ Deleted: {folder_path} (created: {created})")
                        self.files_deleted.append({
                            'name': name,
                            'path': folder_path,
                            'id': file_to_delete['id'],
                            'created': created
                        })
                    except Exception as e:
                        logger.error(f"  ❌ Failed to delete {folder_path}: {e}")

    def cleanup_account_folder(self, folder_id: str, account_name: str, dry_run: bool = True) -> None:
        """Clean up duplicates in a specific account folder."""
        logger.info(f"\n{'='*60}")
        logger.info(f"Cleaning up {account_name} account folder: {folder_id}")
        logger.info(f"{'='*60}")

        # Get all files recursively
        logger.info("Scanning for all files...")
        all_files = self.get_all_files_recursive(folder_id, account_name)
        logger.info(f"Total files found: {len(all_files)}")

        # Find duplicates
        logger.info("Analyzing for duplicates...")
        duplicates = self.find_duplicates(all_files)

        if not duplicates:
            logger.info("✅ No duplicates found!")
            return

        # Analyze and log duplicates
        self.analyze_duplicates(duplicates)

        # Clean duplicates
        if duplicates:
            self.clean_duplicates(duplicates, dry_run=dry_run)

    def cleanup_all_folders(self, dry_run: bool = True) -> None:
        """Clean up duplicates in both admin and personal folders."""
        logger.info(f"Starting Google Drive duplicate cleanup (dry_run={dry_run})")
        logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # Clean admin folder
        self.cleanup_account_folder(self.admin_folder_id, "Admin", dry_run)

        # Clean personal folder
        self.cleanup_account_folder(self.personal_folder_id, "Personal", dry_run)

        # Summary
        logger.info(f"\n{'='*60}")
        logger.info("CLEANUP SUMMARY")
        logger.info(f"{'='*60}")
        logger.info(f"Duplicate groups found: {len(self.duplicates_found)}")

        if dry_run:
            total_would_delete = sum(dup['count'] - 1 for dup in self.duplicates_found)
            logger.info(f"Files that would be deleted: {total_would_delete}")
            logger.info("Re-run with --execute to actually delete files")
        else:
            logger.info(f"Files actually deleted: {len(self.files_deleted)}")

        logger.info("Cleanup completed!")

def main():
    """Main execution function."""
    import argparse

    parser = argparse.ArgumentParser(description="Clean up duplicate files in Google Drive")
    parser.add_argument("--execute", action="store_true",
                      help="Actually delete files (default is dry run)")
    parser.add_argument("--admin-only", action="store_true",
                      help="Only clean admin folder")
    parser.add_argument("--personal-only", action="store_true",
                      help="Only clean personal folder")

    args = parser.parse_args()

    dry_run = not args.execute

    if dry_run:
        logger.info("🔍 DRY RUN MODE - No files will be deleted")
        logger.info("Use --execute flag to actually delete duplicate files")
    else:
        logger.warning("⚠️  EXECUTION MODE - Duplicate files will be PERMANENTLY deleted!")
        confirmation = input("Are you sure you want to proceed? (y/N): ")
        if confirmation.lower() != 'y':
            logger.info("Cleanup cancelled by user")
            return

    cleanup_manager = DriveCleanupManager()

    if args.admin_only:
        cleanup_manager.cleanup_account_folder(
            cleanup_manager.admin_folder_id, "Admin", dry_run
        )
    elif args.personal_only:
        cleanup_manager.cleanup_account_folder(
            cleanup_manager.personal_folder_id, "Personal", dry_run
        )
    else:
        cleanup_manager.cleanup_all_folders(dry_run)

if __name__ == "__main__":
    main()