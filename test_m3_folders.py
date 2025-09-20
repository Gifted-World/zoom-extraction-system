#!/usr/bin/env python3
"""
Test script for M3 folder creation functionality.
"""

import sys
import os
import asyncio
import logging

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.drive_manager import create_m3_folder_structure, create_m3_session_folder
from app.services.m3_detector import M3SessionDetector

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_m3_folder_creation():
    """Test M3 folder creation with sample titles."""

    # Test cases - these would create folders in the actual Google Drive
    test_cases = [
        "M3 Pri Math Sep 2025 - Session 1",
        "M3 MS Science Sep 2025 - Teacher's Hours 2",
        "M3 Pri Science Sep 2025 - Session 1",  # Should auto-create Pri Science folder
    ]

    print("M3 Folder Creation Test")
    print("=" * 50)
    print("⚠️  WARNING: This will create actual folders in Google Drive!")
    print("Make sure you want to proceed with the test.")

    proceed = input("Continue? (y/N): ")
    if proceed.lower() != 'y':
        print("Test cancelled.")
        return

    admin_folder_id = "1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"

    for title in test_cases:
        print(f"\nTesting: {title}")
        print("-" * 40)

        try:
            # Test M3 detection
            detector = M3SessionDetector()
            m3_info = detector.detect_m3_session(title)

            if not m3_info.is_m3:
                print("❌ Not detected as M3 session")
                continue

            print(f"✅ M3 detected: {m3_info.subject} - {m3_info.session_type} {m3_info.session_number}")
            print(f"   Folder path: {m3_info.folder_path}")

            # Test folder creation (DRY RUN - just validation)
            print("   📁 Testing folder structure logic...")

            if detector.needs_folder_creation(m3_info.subject):
                print(f"   🆕 Would create new subject folder: {m3_info.subject}")
            else:
                print(f"   ✅ Subject folder exists: {m3_info.subject}")

            # Comment out actual folder creation for safety
            # folder_info = create_m3_folder_structure(title, admin_folder_id)
            # print(f"   ✅ Folder created: {folder_info['session_folder_id']}")

        except Exception as e:
            print(f"   ❌ Error: {e}")

async def test_m3_async_creation():
    """Test async M3 session folder creation."""
    print("\nAsync M3 Session Folder Test")
    print("=" * 40)

    title = "M3 Pri Math Sep 2025 - Session 1"
    session_date = "2025-09-20"
    admin_folder_id = "1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"

    print(f"Testing async creation for: {title}")

    try:
        # Comment out for safety - uncomment to actually test
        # folder_info = await create_m3_session_folder(title, session_date, admin_folder_id)
        # print(f"✅ Async folder created successfully")
        # print(f"   Session folder ID: {folder_info['session_folder_id']}")
        # print(f"   Full path: {folder_info['folder_path']}")

        print("🔍 Dry run - async creation would work here")

    except Exception as e:
        print(f"❌ Async creation error: {e}")

if __name__ == "__main__":
    print("M3 Folder Creation Test Suite")
    print("=" * 60)

    # Run synchronous tests
    test_m3_folder_creation()

    # Run async tests
    print("\n" + "=" * 60)
    asyncio.run(test_m3_async_creation())

    print("\n" + "=" * 60)
    print("Test complete!")
    print("Uncomment actual folder creation lines to test with real Google Drive")