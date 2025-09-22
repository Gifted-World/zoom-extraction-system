#!/usr/bin/env python3
"""
M3 Sep 2025 Session Detection and Folder Management

This module handles the detection and organization of M3 (My Misconception Mentor)
September 2025 course sessions with specialized folder structures.
"""

import re
import os
import logging
from typing import Optional, Dict, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class M3SessionInfo:
    """Information about a detected M3 session."""
    is_m3: bool
    subject: str  # "Pri Math", "MS Math", "Pri Science", "MS Science"
    session_type: str  # "Session", "Teacher Hour"
    session_number: int
    folder_path: str  # e.g., "M3 Sep 2025/Pri Math/Session 1"
    original_title: str
    base_folder: str  # e.g., "M3 Sep 2025"

class M3SessionDetector:
    """Detects and processes M3 Sep 2025 sessions."""

    # M3 detection patterns - Updated to match real session titles
    M3_PATTERN_1 = r"M3 - (Middle school|Primary school) (Math|Science) - (.*)"  # "M3 - Middle school Math - Teacher Hour"
    M3_PATTERN_2 = r"My Misconception Mentor - (Math|Science).*\((Middle School|Primary School)\)"  # "My Misconception Mentor - Math Teacher Training (Middle School)"
    M3_PATTERN_3 = r"My Misconception Mentor - (Math|Science).*Teacher Training.*"  # Alternative format
    M3_PATTERN_4 = r"M3 (MS|Pri) (Math|Science) Sep 2025 - (.*)"  # "M3 MS Science Sep 2025 - Session 1" format
    M3_PATTERN_5 = r"M3 (MS|Pri) (Math|Science) Sep 2025$"        # "M3 MS Science Sep 2025" format (no session part)
    TEACHER_HOUR_PATTERN = r"Teacher'?s?\s*Hours?"
    BASE_FOLDER = "M3 Sep 2025"  # Display name for folder path
    BASE_FOLDER_ID = "1_QeC9LekPdwZRoIq7Kw2O-r7Knkeeivw"  # Specific M3 Sep 2025 folder ID

    # Subject mapping - Updated for real title formats
    SUBJECT_MAP = {
        ("Pri", "Math"): "Pri Math",
        ("Pri", "Science"): "Pri Science",
        ("MS", "Math"): "MS Math",
        ("MS", "Science"): "MS Science",
        # New mappings for real titles
        ("Primary school", "Math"): "Pri Math",
        ("Primary school", "Science"): "Pri Science",
        ("Middle school", "Math"): "MS Math",
        ("Middle school", "Science"): "MS Science",
        ("Primary School", "Math"): "Pri Math",
        ("Primary School", "Science"): "Pri Science",
        ("Middle School", "Math"): "MS Math",
        ("Middle School", "Science"): "MS Science"
    }

    # Mentor mapping for notifications
    MENTORS = {
        "Pri Math": {
            "name": "Amit Sriam",
            "email": "27amitd@gmail.com"
        },
        "MS Math": {
            "name": "Saukhin Sarkar",
            "email": "saukhin.sarkar@gmail.com"
        },
        "Pri Science": {
            "name": "Sangeetha Rao",
            "email": "sangeetsr@gmail.com"
        },
        "MS Science": {
            "name": "Rachit",
            "email": "originrachit@gmail.com"
        }
    }

    # Subjects that have been manually created
    EXISTING_SUBJECTS = {"Pri Math", "MS Math"}

    def __init__(self):
        """Initialize the M3 session detector."""
        self.pattern_1 = re.compile(self.M3_PATTERN_1, re.IGNORECASE)
        self.pattern_2 = re.compile(self.M3_PATTERN_2, re.IGNORECASE)
        self.pattern_3 = re.compile(self.M3_PATTERN_3, re.IGNORECASE)
        self.pattern_4 = re.compile(self.M3_PATTERN_4, re.IGNORECASE)
        self.pattern_5 = re.compile(self.M3_PATTERN_5, re.IGNORECASE)
        self.teacher_hour_pattern = re.compile(self.TEACHER_HOUR_PATTERN, re.IGNORECASE)

    def detect_m3_session(self, title: str, session_date: str = None) -> M3SessionInfo:
        """
        Detect if a session title is an M3 Sep 2025 session.
        Updated to handle real title formats being processed.

        Args:
            title: The Zoom session title
            session_date: Optional session date in YYYY-MM-DD format (for extracting day number)

        Returns:
            M3SessionInfo object with detection results
        """
        logger.debug(f"Analyzing title: {title}")

        title_clean = title.strip()

        # Try Pattern 1: "M3 - Middle school Math - Teacher Hour"
        match1 = self.pattern_1.search(title_clean)
        if match1:
            level_raw = match1.group(1)  # "Middle school" or "Primary school"
            subject = match1.group(2)   # "Math" or "Science"
            session_info = match1.group(3)  # "Teacher Hour" or other

            # Extract session number from session_info if present
            session_number = self._extract_session_number(session_info, title_clean)
            session_type = self.normalize_session_type(session_info)

            full_subject = self.SUBJECT_MAP.get((level_raw, subject), f"{level_raw} {subject}")
            folder_path = f"{self.BASE_FOLDER}/{full_subject}/{session_type} {session_number}"

            return self._create_m3_info(True, full_subject, session_type, session_number, folder_path, title)

        # Try Pattern 4: "M3 MS Science Sep 2025 - Session 1"
        match4 = self.pattern_4.search(title_clean)
        if match4:
            level_raw = match4.group(1)  # "MS" or "Pri"
            subject = match4.group(2)    # "Math" or "Science"
            session_info = match4.group(3)  # "Session 1" or "Teacher Hour 1"

            # Extract session number
            session_number = self._extract_session_number(session_info, title_clean)

            # Determine session type
            if self.teacher_hour_pattern.search(session_info):
                session_type = "Teacher Hour"
            else:
                session_type = "Session"

            full_subject = self.SUBJECT_MAP.get((level_raw, subject), f"{level_raw} {subject}")
            folder_path = f"{self.BASE_FOLDER}/{full_subject}/{session_type} {session_number}"

            return self._create_m3_info(True, full_subject, session_type, session_number, folder_path, title)

        # Try Pattern 5: "M3 MS Science Sep 2025" (no session part)
        match5 = self.pattern_5.search(title_clean)
        if match5:
            level_raw = match5.group(1)  # "MS" or "Pri"
            subject = match5.group(2)    # "Math" or "Science"

            # For titles without session info, use date to determine session number
            if session_date:
                # Extract day from date (e.g., "2025-09-20" -> 20)
                try:
                    day = int(session_date.split('-')[2])
                    session_number = day
                except (ValueError, IndexError):
                    session_number = self._extract_session_number("", title_clean, default=1)
            else:
                session_number = self._extract_session_number("", title_clean, default=1)

            session_type = "Session"  # Default session type

            full_subject = self.SUBJECT_MAP.get((level_raw, subject), f"{level_raw} {subject}")
            folder_path = f"{self.BASE_FOLDER}/{full_subject}/{session_type} {session_number}"

            return self._create_m3_info(True, full_subject, session_type, session_number, folder_path, title)

        # Try Pattern 2: "My Misconception Mentor - Math Teacher Training (Middle School)"
        match2 = self.pattern_2.search(title_clean)
        if match2:
            subject = match2.group(1)   # "Math" or "Science"
            level_raw = match2.group(2) # "Middle School" or "Primary School"

            session_number = self._extract_session_number("", title_clean, default=1)
            session_type = "Session"  # Default for "My Misconception Mentor" format

            full_subject = self.SUBJECT_MAP.get((level_raw, subject), f"{level_raw} {subject}")
            folder_path = f"{self.BASE_FOLDER}/{full_subject}/{session_type} {session_number}"

            return self._create_m3_info(True, full_subject, session_type, session_number, folder_path, title)

        # Try Pattern 3: "My Misconception Mentor - Maths (Primary School)"
        if "My Misconception Mentor" in title_clean and ("Math" in title_clean or "Science" in title_clean):
            # Extract subject
            subject = "Math" if "Math" in title_clean else "Science"

            # Extract level from parentheses
            level_match = re.search(r'\((Primary School|Middle School)\)', title_clean)
            if level_match:
                level_raw = level_match.group(1)
                session_number = self._extract_session_number("", title_clean, default=1)
                session_type = "Session"

                full_subject = self.SUBJECT_MAP.get((level_raw, subject), f"{level_raw} {subject}")
                folder_path = f"{self.BASE_FOLDER}/{full_subject}/{session_type} {session_number}"

                return self._create_m3_info(True, full_subject, session_type, session_number, folder_path, title)

        logger.debug(f"No M3 pattern match for: {title}")
        return self._create_m3_info(False, "", "", 0, "", title)

    def _extract_session_number(self, session_info: str, full_title: str, default: int = 1) -> int:
        """Extract session number from various parts of the title."""
        # Look for numbers in session_info first
        if session_info:
            # Check for date patterns like "Sep 20, 2025" - extract day number
            date_match = re.search(r'\b(\d{1,2}),?\s*\d{4}\b', session_info)
            if date_match:
                return int(date_match.group(1))

            # Regular session numbers
            numbers = re.findall(r'\d+', session_info)
            if numbers:
                # Filter out years when extracting from session_info
                filtered = [int(n) for n in numbers if int(n) not in [2024, 2025, 2026] and int(n) < 100]
                if filtered:
                    return filtered[0]

        # Look for numbers in the full title, but filter out years and M3 prefix
        numbers = re.findall(r'\d+', full_title)
        if numbers:
            # Filter out common non-session numbers: years (2024, 2025, etc.) and M3 prefix (if present)
            filtered_numbers = [
                int(num) for num in numbers
                if int(num) not in [2024, 2025, 2026, 3]  # Filter out years and M3 prefix
                and int(num) < 100  # Session numbers should be reasonable (< 100)
            ]
            if filtered_numbers:
                return filtered_numbers[0]  # Take the first valid session number

        return default

    def _create_m3_info(self, is_m3: bool, subject: str, session_type: str,
                       session_number: int, folder_path: str, original_title: str) -> M3SessionInfo:
        """Helper to create M3SessionInfo objects."""
        if is_m3:
            logger.info(f"✅ M3 session detected: {original_title}")
            logger.info(f"   Subject: {subject}")
            logger.info(f"   Session: {session_type} {session_number}")
            logger.info(f"   Folder: {folder_path}")

        return M3SessionInfo(
            is_m3=is_m3,
            subject=subject,
            session_type=session_type,
            session_number=session_number,
            folder_path=folder_path,
            original_title=original_title,
            base_folder=self.BASE_FOLDER_ID
        )

    def normalize_session_type(self, session_type_raw: str) -> str:
        """
        Normalize session type, especially for Teacher Hour variants.

        Args:
            session_type_raw: Raw session type from title

        Returns:
            Normalized session type
        """
        # Check if it's a Teacher Hour variant
        if self.teacher_hour_pattern.search(session_type_raw):
            return "Teacher Hour"

        # Default case - should be "Session"
        return "Session"

    def needs_folder_creation(self, subject: str) -> bool:
        """
        Check if a subject folder needs to be created.

        Args:
            subject: The M3 subject (e.g., "Pri Science")

        Returns:
            True if folder needs to be created, False if it exists
        """
        return subject not in self.EXISTING_SUBJECTS

    def get_mentor_info(self, subject: str) -> Optional[Dict[str, str]]:
        """
        Get mentor information for a subject.

        Args:
            subject: The M3 subject

        Returns:
            Dictionary with mentor name and email, or None if not found
        """
        return self.MENTORS.get(subject)

    def mark_subject_created(self, subject: str) -> None:
        """
        Mark a subject folder as created (updates in-memory tracking).

        Args:
            subject: The M3 subject that was created
        """
        self.EXISTING_SUBJECTS.add(subject)
        logger.info(f"Marked subject as created: {subject}")

    def validate_m3_info(self, m3_info: M3SessionInfo) -> bool:
        """
        Validate that M3 session info is complete and valid.

        Args:
            m3_info: M3SessionInfo object to validate

        Returns:
            True if valid, False otherwise
        """
        if not m3_info.is_m3:
            return True  # Non-M3 sessions are always "valid"

        required_fields = [
            m3_info.subject,
            m3_info.session_type,
            m3_info.folder_path
        ]

        if not all(required_fields):
            logger.warning(f"Invalid M3 session info: {m3_info}")
            return False

        if m3_info.session_number <= 0:
            logger.warning(f"Invalid session number: {m3_info.session_number}")
            return False

        if m3_info.subject not in self.MENTORS:
            logger.warning(f"Unknown M3 subject: {m3_info.subject}")
            return False

        return True

def test_m3_detector():
    """Test the M3 session detector with sample titles."""
    detector = M3SessionDetector()

    # Real titles being processed + test cases
    test_cases = [
        # Sep 20, 2025 session titles (Pattern 4)
        "M3 MS Science Sep 2025 - Session 1",
        "M3 Pri Science Sep 2025 - Session 1",
        "M3 Pri Math Sep 2025 - Session 1",
        "M3 MS Math Sep 2025 - Teacher Hour 2",

        # REAL titles currently being processed (Other patterns)
        "M3 - Middle school Math - Teacher Hour",
        "My Misconception Mentor - Math Teacher Training (Middle School)",
        "My Misconception Mentor - Maths (Primary School)",
        "My Misconception Mentor - Math Teacher Training (Middle School)",

        # Edge cases
        "Regular Zoom Meeting",
        "M3 - Primary school Science - Session 1",
        "My Misconception Mentor - Science Training (Middle School)",
    ]

    print("M3 Session Detector Test Results (Updated for Real Titles):")
    print("=" * 60)

    for title in test_cases:
        result = detector.detect_m3_session(title)
        print(f"\nTitle: {title}")
        print(f"Is M3: {result.is_m3}")

        if result.is_m3:
            print(f"Subject: {result.subject}")
            print(f"Session: {result.session_type} {result.session_number}")
            print(f"Folder: {result.folder_path}")
            print(f"Needs folder creation: {detector.needs_folder_creation(result.subject)}")

            mentor = detector.get_mentor_info(result.subject)
            if mentor:
                print(f"Mentor: {mentor['name']} ({mentor['email']})")

if __name__ == "__main__":
    # Run tests when script is executed directly
    test_m3_detector()