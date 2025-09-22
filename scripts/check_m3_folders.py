#!/usr/bin/env python3
"""
Check M3 folder structure in Google Drive to verify correct organization.
"""

import os
import sys
from googleapiclient.discovery import build
from google.oauth2 import service_account

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

def get_drive_service():
    """Get Google Drive service using the same credentials as the extraction scripts."""
    credentials = service_account.Credentials.from_service_account_file(
        config.GOOGLE_CREDENTIALS_FILE,
        scopes=['https://www.googleapis.com/auth/drive']
    )
    return build('drive', 'v3', credentials=credentials)

def get_folder_info(service, folder_id):
    """Get folder information including name and parent."""
    try:
        folder = service.files().get(fileId=folder_id, fields='id,name,parents').execute()
        return folder
    except Exception as e:
        print(f"Error getting folder {folder_id}: {e}")
        return None

def list_folder_contents(service, folder_id, indent=""):
    """List contents of a folder recursively."""
    try:
        query = f"'{folder_id}' in parents and trashed=false"
        results = service.files().list(
            q=query,
            fields="files(id,name,mimeType,size)"
        ).execute()

        items = results.get('files', [])

        for item in items:
            size_info = ""
            if item.get('size'):
                size_mb = int(item['size']) / (1024 * 1024)
                size_info = f" ({size_mb:.1f} MB)"

            if item['mimeType'] == 'application/vnd.google-apps.folder':
                print(f"{indent}📁 {item['name']}/")
                # Recursively list folder contents
                list_folder_contents(service, item['id'], indent + "  ")
            else:
                print(f"{indent}📄 {item['name']}{size_info}")

    except Exception as e:
        print(f"{indent}❌ Error listing folder contents: {e}")

def main():
    """Check M3 folder structure."""
    print("🔍 CHECKING M3 FOLDER STRUCTURE IN GOOGLE DRIVE")
    print("=" * 60)

    try:
        service = get_drive_service()

        # Admin root folder
        admin_root = config.PRIMARY_DRIVE_FOLDER_ID
        print(f"\n📂 Admin Root Folder: {admin_root}")

        # Get admin root info
        root_info = get_folder_info(service, admin_root)
        if root_info:
            print(f"   Name: {root_info['name']}")

        # List contents to find M3 Sep 2025 folder
        print(f"\n📋 Contents of Admin Root:")
        list_folder_contents(service, admin_root)

        # Check specific M3 session folders
        m3_session_folders = [
            ("M3 MS Science Session 1", "1aG8SCPRBsoXZ-Hll3cVr0tOisGBMgEAO"),
            ("M3 Pri Science Session 1", "1YNnMA0rILNXX3XW3q7628e_XUNGpzBnx")
        ]

        print(f"\n🎯 CHECKING SPECIFIC M3 SESSION FOLDERS:")
        print("=" * 60)

        for name, folder_id in m3_session_folders:
            print(f"\n📁 {name} ({folder_id}):")

            # Get folder info to see its path
            folder_info = get_folder_info(service, folder_id)
            if folder_info:
                print(f"   Folder Name: {folder_info['name']}")

                # Get parent folder info
                if folder_info.get('parents'):
                    parent_id = folder_info['parents'][0]
                    parent_info = get_folder_info(service, parent_id)
                    if parent_info:
                        print(f"   Parent: {parent_info['name']} ({parent_id})")

                        # Get grandparent folder info
                        if parent_info.get('parents'):
                            grandparent_id = parent_info['parents'][0]
                            grandparent_info = get_folder_info(service, grandparent_id)
                            if grandparent_info:
                                print(f"   Grandparent: {grandparent_info['name']} ({grandparent_id})")

                # List files in this folder
                print(f"   Contents:")
                list_folder_contents(service, folder_id, "     ")
            else:
                print(f"   ❌ Could not access folder")

        print(f"\n✅ Drive structure check complete!")

    except Exception as e:
        print(f"❌ Error accessing Google Drive: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()