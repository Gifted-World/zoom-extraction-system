# M3 Sep 2025 - Product Requirements Document (PRD)

## 1. Overview

**Product**: M3 Sep 2025 Zoom Session Extraction & Attendance Tracking System
**Version**: 1.0
**Date**: September 2025
**Owner**: Rajesh Panchanathan

### 1.1 Purpose
Extend the existing Zoom extraction system to handle M3 Sep 2025 course sessions with specialized folder organization, automated attendance tracking, and dedicated dashboards for Primary Math, Primary Science, Middle School Math, and Middle School Science courses.

### 1.2 Scope
- Automated detection and extraction of M3 Sep 2025 sessions
- Specialized Google Drive folder structure for M3 courses
- M3-specific attendance dashboard with course-by-course tracking
- Enhanced daily email notifications for M3 sessions

## 2. Background & Context

### 2.1 Current System
The existing Zoom extraction system successfully processes recordings from multiple accounts and organizes them in Google Drive with general course folder structures. It currently handles:
- Daily automated extraction (1 AM personal, 3 AM admin IST)
- Multi-account processing (3 admin users + 1 personal)
- Full video downloads, transcripts, AI summaries, attendance data
- Google Drive organization with course-based folders
- Google Sheets reporting and attendance tracking

### 2.2 M3 Sep 2025 Requirements
M3 (My Misconception Mentor) September 2025 edition requires specialized handling due to:
- Specific naming conventions for sessions
- Structured curriculum delivery across 4 subjects
- Need for dedicated attendance tracking per subject
- Course-by-course progress monitoring

## 3. Requirements

### 3.1 Functional Requirements

#### 3.1.1 Session Detection & Classification
**FR-1**: The system MUST detect M3 Sep 2025 sessions using multiple title pattern matching
- **New Format**: `M3 (Pri|MS) (Math|Science) Sep 2025 - (Session|Teacher.*Hour.*) \d+`
- **Legacy Formats**: `My Misconception Mentor.*`, `M3 - (Middle school|Primary).*`
- **Examples**:
  - "M3 Pri Math Sep 2025 - Session 1" → Pri Math / Session 1
  - "My Misconception Mentor - Math Teacher Training (Middle School)" → MS Math / Teacher Hour
  - "M3 - Middle school Math - Teacher Hour" → MS Math / Teacher Hour
  - "My Misconception Mentor - Maths (Primary School)" → Pri Math / Session

#### 3.1.2 Folder Structure & Organization
**FR-2**: The system MUST organize M3 sessions in a specialized folder structure

**Base Structure**:
```
M3 Sep 2025/
├── Pri Math/          [✅ Manually created]
│   ├── Session 1/     [Session folders auto-created as needed]
│   ├── Session 2/     [Session folders auto-created as needed]
│   └── Teacher Hour 1/ [Session folders auto-created as needed]
├── MS Math/           [✅ Manually created]
│   ├── Session 1/     [Session folders auto-created as needed]
│   └── Teacher Hour 1/ [Session folders auto-created as needed]
├── Pri Science/       [Auto-create subject folder when first session detected]
│   └── [Session folders auto-created as sessions occur]
└── MS Science/        [Auto-create subject folder when first session detected]
    └── [Session folders auto-created as sessions occur]
```

**FR-3**: The system MUST auto-create both subject folders AND session folders as needed
- **Subject Folders**: Auto-create Pri Science/MS Science when first Science session detected
- **Session Folders**: Auto-create new session folders for ALL subjects (Math and Science)
  - Examples: "Session 2", "Session 3", "Teacher Hour 2", etc.
- Monitor and create folder structure dynamically based on session detection
- Log all folder creation events

#### 3.1.3 Teacher Hour Normalization
**FR-4**: The system MUST normalize Teacher Hour folder naming
- **Input variations**: "Teacher's Hours", "Teachers Hours", "Teacher Hour"
- **Output format**: "Teacher Hour X" (where X is the session number)
- **Regex patterns**: `Teacher'?s?\s*Hours?` → `Teacher Hour`

#### 3.1.4 File Organization
**FR-5**: Each session folder MUST contain standard extracted files:
- `recording_with_speaker.mp4` (full video)
- `audio_recording.m4a`
- `transcript.vtt`
- `ai_summary.json`
- `ai_next_steps.json`
- `TIMELINE_timeline.txt`
- `chat_log.txt`
- `session_metadata.json`

### 3.2 Attendance Tracking

#### 3.2.1 M3 Attendance Dashboard
**FR-6**: The system MUST generate M3-specific attendance dashboards
- **Scope**: Only M3 Sep 2025 courses (Pri Math, MS Math, Pri Science, MS Science)
- **Views**: Session-wise and cumulative attendance
- **Features**: Course-by-course dropdown selector
- **Output**: HTML dashboard with interactive course selection

#### 3.2.2 Attendance Data Collection
**FR-7**: The system MUST extract and track M3 attendance data
- Participant join/leave times
- Session duration per participant
- Waiting room exclusion (filter out pre-session waiting)
- Export to Google Sheets with M3-specific tabs

### 3.3 Email Notifications

#### 3.3.1 Consolidated Daily Reports
**FR-8**: The system MUST send consolidated daily email reports
- **Single email** for both personal + admin accounts
- **M3 session highlights** with folder locations
- **Last meeting extracted** for each account type
- **M3 dashboard links** when M3 sessions processed

### 3.4 Non-Functional Requirements

#### 3.4.1 Performance
**NFR-1**: M3 session detection MUST add < 5 seconds to extraction time
**NFR-2**: Folder creation MUST complete within 10 seconds per new subject
**NFR-3**: Dashboard generation MUST complete within 30 seconds

#### 3.4.2 Reliability
**NFR-4**: M3 pattern matching MUST have 99% accuracy for correctly formatted titles
**NFR-5**: Folder structure creation MUST be atomic (all or nothing)
**NFR-6**: System MUST gracefully handle missing M3 parent folders

#### 3.4.3 Maintainability
**NFR-7**: M3 logic MUST be modular and easily extensible for future cohorts
**NFR-8**: Configuration MUST allow easy pattern updates without code changes

## 4. Technical Specifications

### 4.1 Architecture Changes

#### 4.1.1 Pattern Detection Module
```python
# New: app/services/m3_detector.py
class M3SessionDetector:
    def detect_m3_session(self, title: str) -> Optional[M3SessionInfo]
    def normalize_teacher_hour(self, session_type: str) -> str
    def get_folder_path(self, subject: str, session: str) -> str
```

#### 4.1.2 Folder Management
```python
# Enhanced: app/services/drive_manager.py
def create_m3_folder_structure(self, subject: str) -> str
def ensure_m3_subject_exists(self, subject: str) -> bool
```

#### 4.1.3 Dashboard Generation
```python
# New: scripts/dashboard/m3_attendance_dashboard.py
class M3AttendanceDashboard:
    def generate_course_selector(self) -> str
    def create_session_attendance_view(self, course: str) -> str
    def create_cumulative_view(self, course: str) -> str
```

### 4.2 Configuration Updates

#### 4.2.1 M3 Patterns (config.py)
```python
M3_DETECTION_PATTERNS = {
    "new_format": r"M3 (Pri|MS) (Math|Science) Sep 2025 - (Session|Teacher.*Hour.*) (\d+)",
    "legacy_formats": [
        r"My Misconception Mentor.*Math.*(Middle|Primary)",
        r"M3 - (Middle school|Primary).*Math",
    ],
    "teacher_hour_normalize": r"Teacher'?s?\s*Hours?",
    "base_folder": "M3 Sep 2025"
}

M3_SUBJECTS = {
    "Pri Math": {"created": True, "mentor": "Amit Sriam"},
    "MS Math": {"created": True, "mentor": "Saukhin Sarkar"},
    "Pri Science": {"created": False, "mentor": "Sangeetha Rao"},
    "MS Science": {"created": False, "mentor": "Rachit"}
}
```

### 4.3 Database Schema
M3 session tracking will leverage existing processed_meetings.json structure with enhanced metadata:

```json
{
    "uuid": "session_uuid",
    "m3_info": {
        "is_m3": true,
        "subject": "Pri Math",
        "session_type": "Session",
        "session_number": 1,
        "folder_path": "M3 Sep 2025/Pri Math/Session 1"
    }
}
```

## 5. Implementation Plan

### 5.1 Phase 1: Documentation ✅
- [x] Create PRD (this document)
- [ ] Update README with M3 features
- [ ] Update CLAUDE.md with M3 capabilities

### 5.2 Phase 2: Core M3 Detection (2-3 days)
- [ ] Implement M3SessionDetector class with both legacy and new patterns
- [ ] Add multi-pattern matching logic for existing sessions (Sep 13+)
- [ ] Implement Teacher Hour normalization
- [ ] Unit tests for pattern detection

### 5.3 Phase 3: Folder Management (1-2 days)
- [ ] Enhance drive_manager.py for M3 folders
- [ ] Implement auto-creation for Science subjects
- [ ] Add folder existence checking
- [ ] Integration tests with Google Drive

### 5.4 Phase 4: Dashboard Enhancement (2-3 days)
- [ ] Create M3AttendanceDashboard class
- [ ] Implement course-by-course selector
- [ ] Add session-wise and cumulative views
- [ ] Integrate with daily extraction workflow

### 5.5 Phase 5: Email & Automation (1-2 days)
- [ ] Enhance consolidated email system
- [ ] Add M3 session highlighting
- [ ] Integrate M3 dashboard regeneration
- [ ] End-to-end testing

## 6. Testing Strategy

### 6.1 Unit Tests
- M3 pattern detection accuracy
- Teacher Hour normalization
- Folder path generation
- Configuration loading

### 6.2 Integration Tests
- Google Drive folder creation
- End-to-end M3 session processing
- Dashboard generation with real data
- Email notification content

### 6.3 User Acceptance Tests
- Process real M3 sessions
- Verify folder structure in Google Drive
- Validate dashboard functionality
- Confirm email notifications

## 7. Success Criteria

### 7.1 Primary Success Metrics
- **100% M3 session detection** for correctly formatted titles
- **Automatic folder creation** for new Science subjects
- **Sub-30 second dashboard generation** for M3 courses
- **Single consolidated email** per day with M3 highlights

### 7.2 Secondary Success Metrics
- **Zero manual intervention** required for M3 processing
- **Course mentor satisfaction** with attendance reports
- **Seamless integration** with existing extraction workflow

## 8. Risk Assessment

### 8.1 Technical Risks
| Risk | Impact | Probability | Mitigation |
|------|---------|-------------|------------|
| Pattern matching fails for edge cases | Medium | Low | Comprehensive test cases + fallback detection |
| Google Drive API limits during folder creation | High | Low | Implement retry logic + rate limiting |
| Dashboard performance with large datasets | Medium | Medium | Implement pagination + data caching |

### 8.2 Operational Risks
| Risk | Impact | Probability | Mitigation |
|------|---------|-------------|------------|
| M3 session titles change format | High | Medium | Configurable patterns + alert system |
| Manual folder structure changes conflict | Medium | Low | Validation checks + error reporting |

## 9. Future Considerations

### 9.1 Extensibility
- Framework should support future M3 cohorts (M3 Oct 2025, etc.)
- Pattern configuration should be easily updatable
- Dashboard templates should be reusable

### 9.2 Potential Enhancements
- Real-time attendance monitoring during sessions
- Automated mentor notifications per session
- Integration with learning management systems
- Mobile-responsive dashboard views

---

**Document Version**: 1.0
**Last Updated**: September 20, 2025
**Next Review**: Post-implementation (October 2025)