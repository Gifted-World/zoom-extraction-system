#!/usr/bin/env python3
"""
Test script to isolate M3 detection issues.
This will test M3 detection without running the full extraction.
"""

import os
import sys
import json
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.m3_detector import M3SessionDetector

def test_m3_detection():
    """Test M3 detection with various session titles."""

    print("="*60)
    print("M3 DETECTION TEST")
    print("="*60)

    # Test cases matching Sep 20 sessions
    test_sessions = [
        {
            "uuid": "1UE3v1dwTWG7oniw19rv2g==",
            "topic": "M3 MS Science Sep 2025 - Session 1",
            "start_time": "2025-09-20T15:00:00Z"
        },
        {
            "uuid": "jpe0tmnQQKaLIETgF4Hefg==",
            "topic": "M3 Pri Science Sep 2025 - Session 1",
            "start_time": "2025-09-20T15:00:00Z"
        },
        {
            "uuid": "test123",
            "topic": "M3 Pri Math Sep 2025 - Session 2",
            "start_time": "2025-09-27T15:00:00Z"
        },
        {
            "uuid": "test456",
            "topic": "M3 MS Math Sep 2025 - Teacher Hour 1",
            "start_time": "2025-09-25T18:00:00Z"
        }
    ]

    # Initialize detector
    print("\n1. Initializing M3SessionDetector...")
    try:
        detector = M3SessionDetector()
        print("   ✅ Detector initialized successfully")
    except Exception as e:
        print(f"   ❌ Failed to initialize detector: {e}")
        print(f"   Exception type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        return

    # Test each session
    print("\n2. Testing session detection:")
    print("-" * 40)

    for session in test_sessions:
        print(f"\nSession: {session['topic']}")
        print(f"UUID: {session['uuid'][:10]}...")

        try:
            # Check if it's an M3 session
            is_m3 = detector.is_m3_session(session['topic'])
            print(f"Is M3 Session: {is_m3}")

            if is_m3:
                # Get M3 info
                m3_info = detector.get_m3_info(session['topic'], session['start_time'])
                if m3_info:
                    print(f"  Program: {m3_info.program}")
                    print(f"  Subject: {m3_info.subject}")
                    print(f"  Session Type: {m3_info.session_type}")
                    print(f"  Session Number: {m3_info.session_number}")
                    print(f"  Folder Path: {m3_info.folder_path}")

                    # Test if base_folder attribute exists
                    try:
                        base_folder = m3_info.base_folder
                        print(f"  Base Folder: {base_folder} ✅")
                    except AttributeError as e:
                        print(f"  ❌ AttributeError accessing base_folder: {e}")
                else:
                    print("  ⚠️  M3 info is None")

        except Exception as e:
            print(f"  ❌ Error processing session: {e}")
            print(f"     Exception type: {type(e).__name__}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*60)
    print("TEST COMPLETE")
    print("="*60)

def test_m3_base_folder_attribute():
    """Specifically test the base_folder attribute issue."""

    print("\n" + "="*60)
    print("M3 BASE_FOLDER ATTRIBUTE TEST")
    print("="*60)

    try:
        from app.services.m3_detector import M3SessionInfo

        # Create an M3SessionInfo instance directly
        print("\n1. Creating M3SessionInfo instance...")
        m3_info = M3SessionInfo(
            program="M3",
            subject="Science",
            level="MS",
            session_type="Session",
            session_number="1",
            date="2025-09-20",
            base_folder="M3 Sep 2025",
            folder_path="M3 Sep 2025/MS Science/Session 1"
        )
        print("   ✅ Instance created")

        # Test accessing attributes
        print("\n2. Testing attribute access:")
        attrs_to_test = [
            'program', 'subject', 'level', 'session_type',
            'session_number', 'date', 'base_folder', 'folder_path'
        ]

        for attr in attrs_to_test:
            try:
                value = getattr(m3_info, attr)
                print(f"   {attr}: {value} ✅")
            except AttributeError as e:
                print(f"   {attr}: ❌ AttributeError: {e}")

        # Test if BASE_FOLDER constant is accessible
        print("\n3. Testing BASE_FOLDER constant access:")
        try:
            constant = m3_info.BASE_FOLDER
            print(f"   m3_info.BASE_FOLDER: {constant} ✅")
        except AttributeError:
            print(f"   m3_info.BASE_FOLDER: ❌ Not found (expected)")

    except Exception as e:
        print(f"❌ Failed to test M3SessionInfo: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Run tests
    test_m3_detection()
    test_m3_base_folder_attribute()

    print("\n✅ All tests completed. Check output above for any errors.")