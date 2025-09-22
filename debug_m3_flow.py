#!/usr/bin/env python3
"""
Debug M3 folder creation flow to find where the logic is bypassed.
"""
import sys
import os
sys.path.append('.')

from app.services.m3_detector import M3SessionDetector
from app.services.drive_manager import create_m3_folder_structure

def debug_m3_flow():
    print("🔍 DEBUGGING M3 FOLDER CREATION FLOW")
    print("=" * 50)

    # Test with the exact title from the logs (with session part)
    test_title = "M3 MS Science Sep 2025 - Session 1"
    print(f"Testing with title: {test_title}")
    print()

    # Step 1: M3 Detection
    print("STEP 1: M3 Detection")
    print("-" * 20)
    detector = M3SessionDetector()
    m3_info = detector.detect_m3_session(test_title)

    print(f"Is M3: {m3_info.is_m3}")
    print(f"Subject: {m3_info.subject}")
    print(f"Base folder: {m3_info.base_folder}")
    print(f"Folder path: {m3_info.folder_path}")

    # Check base folder logic
    is_folder_id = m3_info.base_folder.startswith('1') and len(m3_info.base_folder) > 20
    print(f"Base folder is ID: {is_folder_id}")
    print()

    # Step 2: Try folder structure creation
    print("STEP 2: Folder Structure Creation")
    print("-" * 35)

    try:
        # This should call our fixed logic
        folder_info = create_m3_folder_structure(test_title)
        print("✅ Folder structure created successfully!")
        print(f"Base folder ID: {folder_info.get('base_folder_id')}")
        print(f"Subject folder ID: {folder_info.get('subject_folder_id')}")
        print(f"Session folder ID: {folder_info.get('session_folder_id')}")

        # Check if these are new or reused
        session_folder_id = folder_info.get('session_folder_id')
        expected_old_id = "1aG8SCPRBsoXZ-Hll3cVr0tOisGBMgEAO"

        if session_folder_id == expected_old_id:
            print("❌ REUSED OLD FOLDER STRUCTURE - Fix not working!")
        else:
            print("✅ NEW FOLDER STRUCTURE - Fix working!")

    except Exception as e:
        print(f"❌ Error creating folder structure: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_m3_flow()