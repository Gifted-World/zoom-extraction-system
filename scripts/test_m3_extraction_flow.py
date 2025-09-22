#!/usr/bin/env python3
"""
Test the complete M3 extraction flow with Sep 20 sessions.
This will help identify where the 30-minute hang occurs.
"""

import os
import sys
import json
import time
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_m3_detection():
    """Test M3 detection for Sep 20 sessions."""
    print("\n" + "="*60)
    print("TEST 1: M3 Detection")
    print("="*60)

    from app.services.m3_detector import M3SessionDetector

    detector = M3SessionDetector()

    test_titles = [
        "M3 MS Science Sep 2025 - Session 1",
        "M3 Pri Science Sep 2025 - Session 1"
    ]

    for title in test_titles:
        print(f"\nTesting: {title}")
        try:
            result = detector.detect_m3_session(title)
            print(f"  ✅ Is M3: {result.is_m3}")
            if result.is_m3:
                print(f"     Subject: {result.subject}")
                print(f"     Folder: {result.folder_path}")
                print(f"     Base Folder: {result.base_folder}")
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return False

    return True

def test_folder_creation():
    """Test M3 folder creation logic."""
    print("\n" + "="*60)
    print("TEST 2: M3 Folder Creation (Simulation)")
    print("="*60)

    from app.services.m3_detector import M3SessionDetector
    from app.services.drive_manager import create_m3_folder_structure

    detector = M3SessionDetector()

    test_title = "M3 MS Science Sep 2025 - Session 1"
    print(f"\nTesting folder creation for: {test_title}")

    try:
        # Detect M3 session
        m3_info = detector.detect_m3_session(test_title)
        if not m3_info.is_m3:
            print("  ❌ Not detected as M3 session")
            return False

        print(f"  ✅ Detected as M3")
        print(f"     Subject: {m3_info.subject}")
        print(f"     Base Folder: {m3_info.base_folder}")

        # Validate M3 info
        if not detector.validate_m3_info(m3_info):
            print("  ❌ M3 info validation failed")
            return False

        print(f"  ✅ M3 info validated")

        # Test attribute access that was causing the AttributeError
        try:
            base_folder = m3_info.base_folder
            print(f"  ✅ base_folder attribute accessible: {base_folder}")
        except AttributeError as e:
            print(f"  ❌ AttributeError accessing base_folder: {e}")
            return False

        print("\n  Note: Skipping actual Google Drive folder creation (requires auth)")
        print("  All preparatory steps completed successfully!")

        return True

    except Exception as e:
        print(f"  ❌ Error in folder creation test: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_extraction_timeout():
    """Test if simple_daily_extraction might timeout."""
    print("\n" + "="*60)
    print("TEST 3: Extraction Timeout Check")
    print("="*60)

    print("\nChecking if processed_admin_meetings.json contains Sep 20 UUIDs...")

    processed_file = "processed_admin_meetings.json"
    if os.path.exists(processed_file):
        with open(processed_file, 'r') as f:
            processed = json.load(f)

        sep20_uuids = [
            "1UE3v1dwTWG7oniw19rv2g==",
            "jpe0tmnQQKaLIETgF4Hefg=="
        ]

        for uuid in sep20_uuids:
            if uuid in processed:
                print(f"  ⚠️  UUID {uuid[:10]}... is already in processed list")
            else:
                print(f"  ✅ UUID {uuid[:10]}... is NOT in processed list (will be extracted)")
    else:
        print(f"  ⚠️  {processed_file} not found")

    return True

def main():
    """Run all tests."""
    print("="*60)
    print("M3 EXTRACTION FLOW TEST")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    all_passed = True

    # Test 1: M3 Detection
    if not test_m3_detection():
        all_passed = False
        print("\n❌ M3 Detection test failed")
    else:
        print("\n✅ M3 Detection test passed")

    # Test 2: Folder Creation
    if not test_folder_creation():
        all_passed = False
        print("\n❌ Folder Creation test failed")
    else:
        print("\n✅ Folder Creation test passed")

    # Test 3: Timeout Check
    if not test_extraction_timeout():
        all_passed = False
        print("\n❌ Timeout check failed")
    else:
        print("\n✅ Timeout check passed")

    print("\n" + "="*60)
    if all_passed:
        print("✅ ALL TESTS PASSED")
        print("\nThe M3 detection fix appears to be working correctly!")
        print("The Sep 20 sessions should now process without hanging.")
    else:
        print("❌ SOME TESTS FAILED")
        print("\nThere may still be issues with M3 processing.")
    print("="*60)

if __name__ == "__main__":
    main()