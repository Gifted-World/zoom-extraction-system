import os
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import json

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

import config
from app.models.schemas import AnalysisResult
from app.services.m3_detector import M3SessionDetector, M3SessionInfo

logger = logging.getLogger(__name__)

def get_drive_service():
    """
    Get an authenticated Google Drive service instance.
    """
    try:
        credentials = service_account.Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE,
            scopes=['https://www.googleapis.com/auth/drive']
        )
        
        service = build('drive', 'v3', credentials=credentials)
        return service
    
    except Exception as e:
        logger.error(f"Error creating Google Drive service: {e}")
        raise

async def create_folder_structure(
    course_name: str,
    session_number: int,
    session_name: str,
    session_date: str,
    root_folder_id: str = None
) -> Dict[str, str]:
    """
    Create the folder structure in Google Drive.
    
    Args:
        course_name: Name of the course
        session_number: Number of the session (can be 0 if not applicable)
        session_name: Name of the session
        session_date: Date of the session in 'YYYY-MM-DD' format
        
    Returns:
        Dictionary with folder IDs
    """
    try:
        service = get_drive_service()

        # Use provided root folder ID or fall back to config default
        actual_root_folder = root_folder_id or config.GOOGLE_DRIVE_ROOT_FOLDER

        # Format folder names based on templates
        course_folder_name = config.FOLDER_STRUCTURE["course_folder"].format(course_name=course_name)

        # For session folder, include session number only if it's greater than 0
        if session_number > 0:
            session_folder_display_name = f"Session_{session_number}_{session_name}_{session_date}"
        else:
            session_folder_display_name = f"{session_name}_{session_date}"

        # Check if course folder exists
        if config.USE_SHARED_DRIVE:
            # When using a shared drive
            escaped_course_name = course_folder_name.replace("'", "\\'")
            query = f"name = '{escaped_course_name}' and mimeType = 'application/vnd.google-apps.folder' and '{actual_root_folder}' in parents and trashed = false"
            results = service.files().list(
                q=query,
                corpora="drive",
                driveId=config.GOOGLE_SHARED_DRIVE_ID,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True
            ).execute()
        else:
            # When using My Drive
            escaped_course_name = course_folder_name.replace("'", "\\'")
            query = f"name = '{escaped_course_name}' and mimeType = 'application/vnd.google-apps.folder' and '{actual_root_folder}' in parents and trashed = false"
            results = service.files().list(q=query).execute()
        
        if results.get('files'):
            course_folder_id = results['files'][0]['id']
            logger.info(f"Found existing course folder: {course_folder_name}")
        else:
            # Create course folder
            if config.USE_SHARED_DRIVE:
                file_metadata = {
                    'name': course_folder_name,
                    'mimeType': 'application/vnd.google-apps.folder',
                    'driveId': config.GOOGLE_SHARED_DRIVE_ID,
                    'parents': [actual_root_folder]
                }
                
                course_folder = service.files().create(
                    body=file_metadata,
                    fields='id',
                    supportsAllDrives=True
                ).execute()
            else:
                file_metadata = {
                    'name': course_folder_name,
                    'mimeType': 'application/vnd.google-apps.folder',
                    'parents': [actual_root_folder]
                }
                
                course_folder = service.files().create(
                    body=file_metadata,
                    fields='id'
                ).execute()
            
            course_folder_id = course_folder.get('id')
            logger.info(f"Created new course folder: {course_folder_name}")
        
        # Check if session folder exists
        if config.USE_SHARED_DRIVE:
            escaped_session_name = session_folder_display_name.replace("'", "\\'")
            query = f"name = '{escaped_session_name}' and mimeType = 'application/vnd.google-apps.folder' and '{course_folder_id}' in parents and trashed = false"
            results = service.files().list(
                q=query,
                corpora="drive",
                driveId=config.GOOGLE_SHARED_DRIVE_ID,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True
            ).execute()
        else:
            escaped_session_name = session_folder_display_name.replace("'", "\\'")
            query = f"name = '{escaped_session_name}' and mimeType = 'application/vnd.google-apps.folder' and '{course_folder_id}' in parents and trashed = false"
            results = service.files().list(q=query).execute()
        
        if results.get('files'):
            session_folder_id = results['files'][0]['id']
            logger.info(f"Found existing session folder: {session_folder_display_name}")
        else:
            # Create session folder
            if config.USE_SHARED_DRIVE:
                file_metadata = {
                    'name': session_folder_display_name,
                    'mimeType': 'application/vnd.google-apps.folder',
                    'parents': [course_folder_id]
                }
                
                session_folder = service.files().create(
                    body=file_metadata,
                    fields='id',
                    supportsAllDrives=True
                ).execute()
            else:
                file_metadata = {
                    'name': session_folder_display_name,
                    'mimeType': 'application/vnd.google-apps.folder',
                    'parents': [course_folder_id]
                }
                
                session_folder = service.files().create(
                    body=file_metadata,
                    fields='id'
                ).execute()
            
            session_folder_id = session_folder.get('id')
            logger.info(f"Created new session folder: {session_folder_display_name}")
        
        return {
            'course_folder_id': course_folder_id,
            'session_folder_id': session_folder_id
        }
    
    except Exception as e:
        logger.error(f"Error creating folder structure: {e}")
        raise

async def upload_file(
    file_path: str,
    folder_id: str,
    file_name: str,
    mime_type: str = 'application/octet-stream'
) -> Dict[str, Any]:
    """
    Upload a file to Google Drive.
    
    Args:
        file_path: Path to the file
        folder_id: ID of the folder to upload to
        file_name: Name to give the file in Google Drive
        mime_type: MIME type of the file
        
    Returns:
        Dictionary with file metadata including id and webViewLink
    """
    try:
        service = get_drive_service()
        
        file_metadata = {
            'name': file_name,
            'parents': [folder_id]
        }
        
        media = MediaFileUpload(
            file_path,
            mimetype=mime_type,
            resumable=True
        )
        
        # Use shared drive if configured
        if hasattr(config, 'USE_SHARED_DRIVE') and config.USE_SHARED_DRIVE:
            file = service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id,webViewLink',
                supportsAllDrives=True
            ).execute()
        else:
            file = service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id,webViewLink'
            ).execute()
        
        return file
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise

async def upload_content(
    content: str,
    folder_id: str,
    file_name: str,
    mime_type: str = 'text/plain'
) -> str:
    """
    Upload content as a file to Google Drive.
    
    Args:
        content: Content to upload
        folder_id: ID of the folder to upload to
        file_name: Name to give the file in Google Drive
        mime_type: MIME type of the content
        
    Returns:
        ID of the uploaded file
    """
    try:
        # Create temporary file
        temp_file_path = f"/tmp/{file_name}"
        with open(temp_file_path, 'w') as f:
            f.write(content)
        
        # Upload file
        file_id = await upload_file(
            file_path=temp_file_path,
            folder_id=folder_id,
            file_name=file_name,
            mime_type=mime_type
        )
        
        # Clean up temp file
        os.remove(temp_file_path)
        
        return file_id
    
    except Exception as e:
        logger.error(f"Error uploading content: {e}")
        raise

async def upload_to_drive(
    transcript_path: str,
    chat_log_path: Optional[str],
    analysis_result: AnalysisResult,
    folder_path: Dict[str, str]
) -> Dict[str, str]:
    """
    Upload transcript, chat log, and analysis results to Google Drive.
    
    Args:
        transcript_path: Path to the transcript file
        chat_log_path: Path to the chat log file (optional)
        analysis_result: Analysis results
        folder_path: Dictionary with folder IDs
        
    Returns:
        Dictionary with file IDs
    """
    try:
        session_folder_id = folder_path['session_folder_id']
        file_ids = {}
        
        # Upload transcript
        file_ids['transcript'] = await upload_file(
            file_path=transcript_path,
            folder_id=session_folder_id,
            file_name=config.FOLDER_STRUCTURE["files"]["transcript"],
            mime_type='text/vtt'
        )
        
        # Upload chat log if available
        if chat_log_path:
            file_ids['chat_log'] = await upload_file(
                file_path=chat_log_path,
                folder_id=session_folder_id,
                file_name=config.FOLDER_STRUCTURE["files"]["chat_log"],
                mime_type='text/plain'
            )
        
        # Upload analysis results
        if analysis_result.executive_summary:
            file_ids['executive_summary'] = await upload_content(
                content=analysis_result.executive_summary,
                folder_id=session_folder_id,
                file_name=config.FOLDER_STRUCTURE["files"]["executive_summary"],
                mime_type='text/markdown'
            )
        
        if analysis_result.pedagogical_analysis:
            file_ids['pedagogical_analysis'] = await upload_content(
                content=analysis_result.pedagogical_analysis,
                folder_id=session_folder_id,
                file_name=config.FOLDER_STRUCTURE["files"]["pedagogical_analysis"],
                mime_type='text/markdown'
            )
        
        if analysis_result.aha_moments:
            file_ids['aha_moments'] = await upload_content(
                content=analysis_result.aha_moments,
                folder_id=session_folder_id,
                file_name=config.FOLDER_STRUCTURE["files"]["aha_moments"],
                mime_type='text/markdown'
            )
        
        if analysis_result.engagement_metrics:
            file_ids['engagement_metrics'] = await upload_content(
                content=json.dumps(analysis_result.engagement_metrics, indent=2),
                folder_id=session_folder_id,
                file_name=config.FOLDER_STRUCTURE["files"]["engagement_metrics"],
                mime_type='application/json'
            )
        
        # Upload combined analysis
        analysis_json = analysis_result.dict()
        file_ids['analysis'] = await upload_content(
            content=json.dumps(analysis_json, indent=2),
            folder_id=session_folder_id,
            file_name=config.FOLDER_STRUCTURE["files"]["analysis"],
            mime_type='application/json'
        )
        
        return file_ids

    except Exception as e:
        logger.error(f"Error uploading to Drive: {e}")
        raise

# M3 Sep 2025 Specific Functions

def create_m3_folder_structure(session_title: str, root_folder_id: str = None) -> Dict[str, str]:
    """
    Create M3 Sep 2025 folder structure based on session title.

    Args:
        session_title: The Zoom session title
        root_folder_id: Root folder ID to create structure in

    Returns:
        Dictionary with folder IDs and paths
    """
    detector = M3SessionDetector()
    m3_info = detector.detect_m3_session(session_title)

    if not m3_info.is_m3:
        raise ValueError(f"Not an M3 session: {session_title}")

    if not detector.validate_m3_info(m3_info):
        raise ValueError(f"Invalid M3 session info: {m3_info}")

    service = get_drive_service()
    actual_root_folder = root_folder_id or config.GOOGLE_DRIVE_ROOT_FOLDER

    try:
        # Use specific M3 Sep 2025 base folder ID directly (no creation needed)
        if m3_info.base_folder.startswith("1") and len(m3_info.base_folder) > 20:
            # This is a folder ID, use it directly
            base_folder_id = m3_info.base_folder
            logger.info(f"Using existing M3 base folder ID: {base_folder_id}")
        else:
            # Fallback: Ensure M3 Sep 2025 base folder exists by name
            base_folder_id = ensure_folder_exists(
                service, m3_info.base_folder, actual_root_folder
            )
            logger.info(f"Created/found M3 base folder ID: {base_folder_id}")

        # Force M3 subject folder creation within specific base folder (ignore existing elsewhere)
        subject_folder_id = ensure_m3_folder_exists(
            service, m3_info.subject, base_folder_id
        )
        logger.info(f"M3 subject folder '{m3_info.subject}' ID: {subject_folder_id} (in base {base_folder_id})")

        # Mark subject as created if it was auto-created
        if detector.needs_folder_creation(m3_info.subject):
            detector.mark_subject_created(m3_info.subject)
            logger.info(f"Auto-created new subject folder: {m3_info.subject}")

        # Create M3 session folder (e.g., "Session 1", "Teacher Hour 2")
        session_folder_name = f"{m3_info.session_type} {m3_info.session_number}"
        session_folder_id = ensure_m3_folder_exists(
            service, session_folder_name, subject_folder_id
        )
        logger.info(f"Session folder '{session_folder_name}' ID: {session_folder_id}")

        return {
            'base_folder_id': base_folder_id,
            'subject_folder_id': subject_folder_id,
            'session_folder_id': session_folder_id,
            'folder_path': m3_info.folder_path,
            'm3_info': m3_info.__dict__
        }

    except Exception as e:
        logger.error(f"Error creating M3 folder structure: {e}")
        raise

def ensure_m3_folder_exists(service, folder_name: str, parent_folder_id: str) -> str:
    """
    M3-specific folder creation that ONLY looks within the specific parent folder.
    This prevents reusing folders from other locations in the drive.
    """
    try:
        # Search ONLY within the specific parent folder
        escaped_name = folder_name.replace("'", "\\'")
        query = f"name = '{escaped_name}' and mimeType = 'application/vnd.google-apps.folder' and '{parent_folder_id}' in parents and trashed = false"

        if config.USE_SHARED_DRIVE:
            results = service.files().list(
                q=query,
                corpora="drive",
                driveId=config.GOOGLE_SHARED_DRIVE_ID,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True
            ).execute()
        else:
            results = service.files().list(q=query).execute()

        if results.get('files'):
            folder_id = results['files'][0]['id']
            logger.info(f"Found existing M3 folder: {folder_name} in parent {parent_folder_id}")
            return folder_id

        # Create new folder in the specific parent
        file_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder',
            'parents': [parent_folder_id]
        }

        if config.USE_SHARED_DRIVE:
            file_metadata['driveId'] = config.GOOGLE_SHARED_DRIVE_ID
            folder = service.files().create(
                body=file_metadata,
                fields='id',
                supportsAllDrives=True
            ).execute()
        else:
            folder = service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()

        folder_id = folder.get('id')
        logger.info(f"Created new M3 folder: {folder_name} (ID: {folder_id}) in parent {parent_folder_id}")
        return folder_id

    except Exception as e:
        logger.error(f"Error ensuring M3 folder exists: {e}")
        raise

def ensure_folder_exists(service, folder_name: str, parent_folder_id: str) -> str:
    """
    Ensure a folder exists in the specified parent, create if it doesn't exist.

    Args:
        service: Google Drive service instance
        folder_name: Name of the folder to ensure exists
        parent_folder_id: Parent folder ID

    Returns:
        Folder ID of the existing or newly created folder
    """
    try:
        # Search for existing folder
        escaped_name = folder_name.replace("'", "\\'")
        query = f"name = '{escaped_name}' and mimeType = 'application/vnd.google-apps.folder' and '{parent_folder_id}' in parents and trashed = false"

        if config.USE_SHARED_DRIVE:
            results = service.files().list(
                q=query,
                corpora="drive",
                driveId=config.GOOGLE_SHARED_DRIVE_ID,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True
            ).execute()
        else:
            results = service.files().list(q=query).execute()

        if results.get('files'):
            folder_id = results['files'][0]['id']
            logger.debug(f"Found existing folder: {folder_name}")
            return folder_id

        # Create new folder
        file_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder',
            'parents': [parent_folder_id]
        }

        if config.USE_SHARED_DRIVE:
            file_metadata['driveId'] = config.GOOGLE_SHARED_DRIVE_ID
            folder = service.files().create(
                body=file_metadata,
                fields='id',
                supportsAllDrives=True
            ).execute()
        else:
            folder = service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()

        folder_id = folder.get('id')
        logger.info(f"Created new folder: {folder_name} (ID: {folder_id})")
        return folder_id

    except Exception as e:
        logger.error(f"Error ensuring folder exists '{folder_name}': {e}")
        raise

async def create_m3_session_folder(session_title: str, session_date: str, root_folder_id: str = None) -> Dict[str, str]:
    """
    Create M3 session folder structure and return folder information.

    Args:
        session_title: The Zoom session title
        session_date: Session date in YYYY-MM-DD format
        root_folder_id: Root folder ID

    Returns:
        Dictionary with folder IDs and M3 information
    """
    try:
        # Create M3 folder structure
        folder_info = create_m3_folder_structure(session_title, root_folder_id)

        # Add session date to the result
        folder_info['session_date'] = session_date
        folder_info['session_title'] = session_title

        logger.info(f"M3 session folder created successfully:")
        logger.info(f"  Title: {session_title}")
        logger.info(f"  Path: {folder_info['folder_path']}")
        logger.info(f"  Session Folder ID: {folder_info['session_folder_id']}")

        return folder_info

    except Exception as e:
        logger.error(f"Error creating M3 session folder: {e}")
        raise 