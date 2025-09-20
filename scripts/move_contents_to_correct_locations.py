#!/usr/bin/env python3
"""
Script to move contents from root folders that are misnamed/mislocated to correct account-specific directories.
Handles the case where the target folders already exist as source folders.
"""

import os
import sys
import json
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.drive_manager import get_drive_service

def get_folder_contents(drive_service, folder_id):
    """Get all folders in a directory."""
    try:
        query = f"parents in '{folder_id}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        results = drive_service.files().list(
            q=query,
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
            fields="files(id, name, parents)"
        ).execute()
        return results.get('files', [])
    except Exception as e:
        print(f"Error getting folder contents: {e}")
        return []

def move_folder(drive_service, folder_id, current_parent, new_parent):
    """Move a folder from current parent to new parent."""
    try:
        file = drive_service.files().update(
            fileId=folder_id,
            addParents=new_parent,
            removeParents=current_parent,
            supportsAllDrives=True,
            fields='id, parents'
        ).execute()
        return True
    except Exception as e:
        print(f"Error moving folder {folder_id}: {e}")
        return False

def main():
    """Main function to move contents from misnamed root folders."""

    # The problematic folders that are actually our target folders
    WRONG_ROOT_FOLDER = "1wsHGFOcWu1TMcFdOM1Sw0LI-wI4God_4"
    VISHNU_FOLDER_IN_WRONG_LOCATION = "19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9"  # This is our personal target
    JANANI_FOLDER_IN_WRONG_LOCATION = "1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"  # This is our admin target

    print("🔄 Moving contents from mislocated account folders...")
    print(f"Wrong root: {WRONG_ROOT_FOLDER}")
    print(f"Personal target (currently mislocated): {VISHNU_FOLDER_IN_WRONG_LOCATION}")
    print(f"Admin target (currently mislocated): {JANANI_FOLDER_IN_WRONG_LOCATION}")
    print()

    drive_service = get_drive_service()

    moves_log = {
        "timestamp": datetime.now().isoformat(),
        "moves": [],
        "errors": []
    }

    # Check if Vishnu@Genwise folder is under wrong root and move its contents
    all_folders_in_wrong_root = get_folder_contents(drive_service, WRONG_ROOT_FOLDER)

    # Find folders that match our target folder IDs (meaning they're in wrong location)
    vishnu_folder = None
    janani_folder = None

    for folder in all_folders_in_wrong_root:
        if folder['id'] == VISHNU_FOLDER_IN_WRONG_LOCATION:
            vishnu_folder = folder
        elif folder['id'] == JANANI_FOLDER_IN_WRONG_LOCATION:
            janani_folder = folder

    if vishnu_folder:
        print(f"📁 Found personal folder '{vishnu_folder['name']}' in wrong location")
        print("   → This folder IS the target personal directory - removing from wrong parent")

        # Remove it from wrong parent (making it a root folder in correct location)
        success = drive_service.files().update(
            fileId=vishnu_folder['id'],
            removeParents=WRONG_ROOT_FOLDER,
            supportsAllDrives=True
        ).execute()

        if success:
            print(f"   ✅ Personal folder now correctly located")
            moves_log["moves"].append({
                "folder_name": vishnu_folder['name'],
                "folder_id": vishnu_folder['id'],
                "action": "Removed from wrong parent",
                "type": "personal"
            })
        else:
            print(f"   ❌ Failed to fix personal folder location")
            moves_log["errors"].append({
                "folder_name": vishnu_folder['name'],
                "error": "Failed to remove from wrong parent"
            })

    if janani_folder:
        print(f"📁 Found admin folder '{janani_folder['name']}' in wrong location")
        print("   → This folder IS the target admin directory - removing from wrong parent")

        # Remove it from wrong parent (making it a root folder in correct location)
        success = drive_service.files().update(
            fileId=janani_folder['id'],
            removeParents=WRONG_ROOT_FOLDER,
            supportsAllDrives=True
        ).execute()

        if success:
            print(f"   ✅ Admin folder now correctly located")
            moves_log["moves"].append({
                "folder_name": janani_folder['name'],
                "folder_id": janani_folder['id'],
                "action": "Removed from wrong parent",
                "type": "admin"
            })
        else:
            print(f"   ❌ Failed to fix admin folder location")
            moves_log["errors"].append({
                "folder_name": janani_folder['name'],
                "error": "Failed to remove from wrong parent"
            })

    # Save move log
    log_file = f"logs/folder_fix_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    os.makedirs("logs", exist_ok=True)
    with open(log_file, 'w') as f:
        json.dump(moves_log, f, indent=2)

    print(f"\n📊 Fix Summary:")
    print(f"   Folders fixed: {len(moves_log['moves'])}")
    print(f"   Errors: {len(moves_log['errors'])}")
    print(f"   Log saved to: {log_file}")

    print("\n✅ Folder structure correction completed!")
    print("\n📋 Current status:")
    print(f"   Admin extractions → {JANANI_FOLDER_IN_WRONG_LOCATION}")
    print(f"   Personal extractions → {VISHNU_FOLDER_IN_WRONG_LOCATION}")

if __name__ == "__main__":
    main()