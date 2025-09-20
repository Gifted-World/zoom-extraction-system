#!/usr/bin/env python3
"""
Script to move extracted folders from the wrong root directory to the correct account-specific directories.
Maintains exact folder structure: Course Name/Session_Date/files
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
        # Update the folder's parents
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

def determine_account_type(folder_name, session_folders):
    """Determine if this is an admin or personal account session based on content."""

    # Known personal account patterns
    personal_patterns = [
        "vishnu@genwise.in",
        "Vishnu Agnihotri",
        "Personal Meeting Room"
    ]

    # Check folder name
    for pattern in personal_patterns:
        if pattern.lower() in folder_name.lower():
            return "personal"

    # Check session folder names for personal indicators
    for session in session_folders:
        session_name = session.get('name', '')
        for pattern in personal_patterns:
            if pattern.lower() in session_name.lower():
                return "personal"

    # Default to admin for all others (sowmya, janani, etc.)
    return "admin"

def main():
    """Main function to move folders to correct locations."""

    # Configuration
    WRONG_ROOT_FOLDER = "1wsHGFOcWu1TMcFdOM1Sw0LI-wI4God_4"  # Current wrong location
    ADMIN_ROOT_FOLDER = "1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"   # Admin target
    PERSONAL_ROOT_FOLDER = "19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9" # Personal target

    print("🔄 Moving extracted folders to correct account-specific locations...")
    print(f"From: {WRONG_ROOT_FOLDER}")
    print(f"To Admin: {ADMIN_ROOT_FOLDER}")
    print(f"To Personal: {PERSONAL_ROOT_FOLDER}")
    print()

    # Initialize Drive service
    drive_service = get_drive_service()

    # Get all course folders from wrong location
    course_folders = get_folder_contents(drive_service, WRONG_ROOT_FOLDER)

    if not course_folders:
        print("No folders found in source location.")
        return

    print(f"Found {len(course_folders)} course folders to analyze...")

    moves_log = {
        "timestamp": datetime.now().isoformat(),
        "admin_moves": [],
        "personal_moves": [],
        "errors": []
    }

    for course_folder in course_folders:
        course_name = course_folder['name']
        course_id = course_folder['id']

        print(f"\n📁 Analyzing: {course_name}")

        # Get session folders within this course
        session_folders = get_folder_contents(drive_service, course_id)

        # Determine account type
        account_type = determine_account_type(course_name, session_folders)

        target_folder = ADMIN_ROOT_FOLDER if account_type == "admin" else PERSONAL_ROOT_FOLDER
        account_label = "ADMIN" if account_type == "admin" else "PERSONAL"

        print(f"   → Detected as {account_label} account")
        print(f"   → Moving to: {target_folder}")
        print(f"   → Contains {len(session_folders)} session folders")

        # Move the course folder
        success = move_folder(drive_service, course_id, WRONG_ROOT_FOLDER, target_folder)

        if success:
            print(f"   ✅ Successfully moved {course_name}")
            move_record = {
                "course_name": course_name,
                "course_id": course_id,
                "session_count": len(session_folders),
                "target_folder": target_folder
            }
            if account_type == "admin":
                moves_log["admin_moves"].append(move_record)
            else:
                moves_log["personal_moves"].append(move_record)
        else:
            print(f"   ❌ Failed to move {course_name}")
            moves_log["errors"].append({
                "course_name": course_name,
                "course_id": course_id,
                "error": "Move operation failed"
            })

    # Save move log
    log_file = f"logs/folder_moves_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    os.makedirs("logs", exist_ok=True)
    with open(log_file, 'w') as f:
        json.dump(moves_log, f, indent=2)

    print(f"\n📊 Move Summary:")
    print(f"   Admin folders moved: {len(moves_log['admin_moves'])}")
    print(f"   Personal folders moved: {len(moves_log['personal_moves'])}")
    print(f"   Errors: {len(moves_log['errors'])}")
    print(f"   Log saved to: {log_file}")

    print("\n✅ Folder relocation completed!")

if __name__ == "__main__":
    main()