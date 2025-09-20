#!/usr/bin/env python3
"""
Generate an HTML dashboard that displays Google Drive folder contents inline.
"""

import os
import sys
import json
import logging
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

ADMIN_FOLDER_ID = "1zApRgh9bjUKtNJAp_gH_krOPodI8zWkH"
PERSONAL_FOLDER_ID = "19qJC5y1HP7OZuia3KzaCWN7BDCwVl1x9"

def get_drive_service():
    """Get authenticated Google Drive service."""
    credentials = service_account.Credentials.from_service_account_file(
        config.GOOGLE_CREDENTIALS_FILE,
        scopes=['https://www.googleapis.com/auth/drive.readonly']
    )
    return build('drive', 'v3', credentials=credentials)

def extract_date_from_folder_name(folder_name):
    """Extract date from folder name (format: Session_Name_YYYY-MM-DD)."""
    import re
    # Look for date pattern YYYY-MM-DD in the folder name
    date_pattern = r'(\d{4}-\d{2}-\d{2})'
    match = re.search(date_pattern, folder_name)
    if match:
        return match.group(1)
    return None

def get_folder_contents(drive_service, folder_id: str, folder_name: str = ""):
    """Get contents of a Google Drive folder."""
    try:
        contents = {
            "name": folder_name,
            "id": folder_id,
            "folders": [],
            "files": []
        }

        query = f"'{folder_id}' in parents and trashed = false"

        if config.USE_SHARED_DRIVE:
            results = drive_service.files().list(
                q=query,
                corpora="drive",
                driveId=config.GOOGLE_SHARED_DRIVE_ID,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
                fields="files(id,name,mimeType,modifiedTime,size,webViewLink,webContentLink)",
                orderBy="name"
            ).execute()
        else:
            results = drive_service.files().list(
                q=query,
                fields="files(id,name,mimeType,modifiedTime,size,webViewLink,webContentLink)",
                orderBy="name"
            ).execute()

        items = results.get('files', [])

        for item in items:
            if item['mimeType'] == 'application/vnd.google-apps.folder':
                # Extract session date from folder name
                session_date = extract_date_from_folder_name(item['name'])
                contents["folders"].append({
                    "id": item['id'],
                    "name": item['name'],
                    "modified": item.get('modifiedTime', ''),
                    "sessionDate": session_date,  # Add session date
                    "link": item.get('webViewLink', '')
                })
            else:
                # Determine file type
                file_type = "file"
                if item['name'].endswith('.mp4'):
                    file_type = "video"
                elif item['name'].endswith('.vtt'):
                    file_type = "transcript"
                elif item['name'].endswith('.json'):
                    file_type = "data"
                elif item['name'].endswith('.m4a'):
                    file_type = "audio"
                elif item['name'].endswith('.txt'):
                    file_type = "text"

                contents["files"].append({
                    "id": item['id'],
                    "name": item['name'],
                    "type": file_type,
                    "size": format_file_size(item.get('size', 0)),
                    "modified": item.get('modifiedTime', ''),
                    "viewLink": item.get('webViewLink', ''),
                    "downloadLink": item.get('webContentLink', '')
                })

        # Sort folders by session date (most recent first)
        contents["folders"].sort(
            key=lambda x: x.get('sessionDate', '0000-00-00'),
            reverse=True
        )

        return contents

    except Exception as e:
        logger.error(f"Error fetching folder contents for {folder_name}: {e}")
        return None

def format_file_size(size_bytes):
    """Format file size in human-readable format."""
    if not size_bytes:
        return "0 B"

    size_bytes = int(size_bytes)
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"

def get_all_course_folders(drive_service):
    """Get all course folders with their contents."""
    courses = {
        "admin": [],
        "personal": []
    }

    # Get admin course folders
    logger.info("Fetching admin course folders...")
    query = f"'{ADMIN_FOLDER_ID}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"

    if config.USE_SHARED_DRIVE:
        results = drive_service.files().list(
            q=query,
            corpora="drive",
            driveId=config.GOOGLE_SHARED_DRIVE_ID,
            includeItemsFromAllDrives=True,
            supportsAllDrives=True,
            fields="files(id,name)",
            orderBy="name"
        ).execute()
    else:
        results = drive_service.files().list(
            q=query,
            fields="files(id,name)",
            orderBy="name"
        ).execute()

    admin_folders = results.get('files', [])

    # Determine host for each course
    course_hosts = {
        "M3": "sowmya@genwise.in",
        "My Misconception Mentor": "both",
        "Teacher's Hours": "sowmya@genwise.in",
        "Teachers Hours": "sowmya@genwise.in",
        "Think Like a Topper": "sowmya@genwise.in",
        "Algebranauts": "sowmya@genwise.in",
        "Algorithm Adventures": "sowmya@genwise.in",
        "Convocation Gifted Summer Program": "janani@genwise.in",
        "GenWise Teachers day": "janani@genwise.in",
        "LMS for M3 Math": "janani@genwise.in",
        "Parent Hour": "janani@genwise.in",
        "Mythical Beasts": "janani@genwise.in",
        "Saturday Circle": "both",
        "Wired for the Future": "sowmya@genwise.in"
    }

    for folder in admin_folders:
        logger.info(f"Fetching contents for: {folder['name']}")
        folder_contents = get_folder_contents(drive_service, folder['id'], folder['name'])
        if folder_contents:
            # Determine host
            host = "unknown"
            for course_prefix, course_host in course_hosts.items():
                if folder['name'].startswith(course_prefix):
                    host = course_host
                    break

            folder_contents['host'] = host
            # Add the most recent session date for sorting
            if folder_contents['folders']:
                # Folders are already sorted by date, so the first one is the most recent
                folder_contents['mostRecentSession'] = folder_contents['folders'][0].get('sessionDate', '0000-00-00')
            else:
                folder_contents['mostRecentSession'] = '0000-00-00'
            courses["admin"].append(folder_contents)

    # Sort admin courses by most recent session date
    courses["admin"].sort(key=lambda x: x.get('mostRecentSession', '0000-00-00'), reverse=True)

    # Get personal course folders (if any)
    logger.info("Fetching personal course folders...")
    query = f"'{PERSONAL_FOLDER_ID}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"

    if config.USE_SHARED_DRIVE:
        results = drive_service.files().list(
            q=query,
            corpora="drive",
            driveId=config.GOOGLE_SHARED_DRIVE_ID,
            includeItemsFromAllDrives=True,
            supportsAllDrives=True,
            fields="files(id,name)",
            orderBy="name"
        ).execute()
    else:
        results = drive_service.files().list(
            q=query,
            fields="files(id,name)",
            orderBy="name"
        ).execute()

    personal_folders = results.get('files', [])

    for folder in personal_folders:
        logger.info(f"Fetching contents for: {folder['name']}")
        folder_contents = get_folder_contents(drive_service, folder['id'], folder['name'])
        if folder_contents:
            folder_contents['host'] = "personal"
            # Add the most recent session date for sorting
            if folder_contents['folders']:
                folder_contents['mostRecentSession'] = folder_contents['folders'][0].get('sessionDate', '0000-00-00')
            else:
                folder_contents['mostRecentSession'] = '0000-00-00'
            courses["personal"].append(folder_contents)

    # Sort personal courses by most recent session date
    courses["personal"].sort(key=lambda x: x.get('mostRecentSession', '0000-00-00'), reverse=True)

    return courses

def generate_html_dashboard(courses_data):
    """Generate HTML dashboard with inline folder browsing."""

    # Calculate stats
    total_courses = len(courses_data['admin']) + len(courses_data['personal'])
    sowmya_count = sum(1 for c in courses_data['admin'] if c['host'] in ['sowmya@genwise.in', 'both'])
    janani_count = sum(1 for c in courses_data['admin'] if c['host'] in ['janani@genwise.in', 'both'])

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GenWise Content Browser</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
        }}

        .container {{
            max-width: 1600px;
            margin: 0 auto;
            padding: 2rem;
        }}

        .header {{
            text-align: center;
            margin-bottom: 3rem;
        }}

        .header h1 {{
            color: white;
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
            text-shadow: 0 2px 4px rgba(0,0,0,0.3);
        }}

        .header p {{
            color: rgba(255,255,255,0.9);
            font-size: 1.1rem;
            font-weight: 300;
        }}

        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1.5rem;
            margin-bottom: 3rem;
        }}

        .stat-card {{
            background: rgba(255,255,255,0.95);
            border-radius: 12px;
            padding: 1.5rem;
            text-align: center;
            box-shadow: 0 8px 32px rgba(0,0,0,0.1);
        }}

        .stat-number {{
            font-size: 2.5rem;
            font-weight: 700;
            color: #667eea;
            margin-bottom: 0.5rem;
        }}

        .stat-label {{
            font-size: 0.9rem;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .filters {{
            background: rgba(255,255,255,0.95);
            border-radius: 12px;
            padding: 1.5rem;
            margin-bottom: 2rem;
            display: flex;
            gap: 1rem;
            align-items: center;
            flex-wrap: wrap;
        }}

        .filter-dropdown {{
            padding: 0.75rem 1rem;
            border: 2px solid rgba(102, 126, 234, 0.2);
            border-radius: 8px;
            background: white;
            font-size: 1rem;
            color: #333;
            cursor: pointer;
        }}

        .course-browser {{
            display: grid;
            grid-template-columns: 300px 1fr;
            gap: 2rem;
            height: calc(100vh - 400px);
            min-height: 500px;
        }}

        .course-list {{
            background: rgba(255,255,255,0.95);
            border-radius: 12px;
            padding: 1.5rem;
            overflow-y: auto;
        }}

        .course-item {{
            padding: 0.75rem 1rem;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s ease;
            margin-bottom: 0.5rem;
            border: 1px solid transparent;
        }}

        .course-item:hover {{
            background: rgba(102, 126, 234, 0.1);
            border-color: rgba(102, 126, 234, 0.2);
        }}

        .course-item.active {{
            background: rgba(102, 126, 234, 0.15);
            border-color: #667eea;
        }}

        .course-title {{
            font-weight: 600;
            margin-bottom: 0.25rem;
        }}

        .course-meta {{
            font-size: 0.8rem;
            color: #666;
        }}

        .folder-browser {{
            background: rgba(255,255,255,0.95);
            border-radius: 12px;
            padding: 1.5rem;
            overflow-y: auto;
        }}

        .breadcrumb {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            margin-bottom: 1.5rem;
            padding: 0.75rem;
            background: rgba(102, 126, 234, 0.05);
            border-radius: 8px;
        }}

        .breadcrumb-item {{
            color: #667eea;
            cursor: pointer;
            transition: all 0.2s ease;
        }}

        .breadcrumb-item:hover {{
            text-decoration: underline;
        }}

        .file-grid {{
            display: grid;
            gap: 1rem;
        }}

        .file-item {{
            display: flex;
            align-items: center;
            padding: 1rem;
            background: rgba(102, 126, 234, 0.05);
            border-radius: 8px;
            transition: all 0.2s ease;
            cursor: pointer;
        }}

        .file-item:hover {{
            background: rgba(102, 126, 234, 0.1);
            transform: translateX(5px);
        }}

        .file-icon {{
            font-size: 1.5rem;
            margin-right: 1rem;
        }}

        .file-details {{
            flex: 1;
        }}

        .file-name {{
            font-weight: 600;
            margin-bottom: 0.25rem;
        }}

        .file-meta {{
            font-size: 0.8rem;
            color: #666;
        }}

        .file-actions {{
            display: flex;
            gap: 0.5rem;
        }}

        .action-btn {{
            padding: 0.5rem;
            border: none;
            border-radius: 6px;
            background: rgba(102, 126, 234, 0.1);
            color: #667eea;
            cursor: pointer;
            transition: all 0.2s ease;
        }}

        .action-btn:hover {{
            background: rgba(102, 126, 234, 0.2);
        }}

        .empty-state {{
            text-align: center;
            padding: 3rem;
            color: #666;
        }}

        .hidden {{
            display: none;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📂 GenWise Content Browser</h1>
            <p>Browse and access all course content directly</p>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-number">{total_courses}</div>
                <div class="stat-label">Total Courses</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{sowmya_count}</div>
                <div class="stat-label">Sowmya's Courses</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{janani_count}</div>
                <div class="stat-label">Janani's Courses</div>
            </div>
        </div>

        <div class="filters">
            <label>Filter by Host:</label>
            <select class="filter-dropdown" id="hostFilter" onchange="filterCourses()">
                <option value="all">All Hosts</option>
                <option value="sowmya@genwise.in">Sowmya's Courses</option>
                <option value="janani@genwise.in">Janani's Courses</option>
                <option value="both">Shared Courses</option>
            </select>

            <label style="margin-left: 2rem;">Account:</label>
            <select class="filter-dropdown" id="accountFilter" onchange="filterCourses()">
                <option value="all">All Accounts</option>
                <option value="admin">Admin Account</option>
                <option value="personal">Personal Account</option>
            </select>
        </div>

        <div class="course-browser">
            <div class="course-list" id="courseList">
                <!-- Courses will be populated here -->
            </div>

            <div class="folder-browser" id="folderBrowser">
                <div class="empty-state">
                    <h3>👈 Select a course to browse its contents</h3>
                </div>
            </div>
        </div>
    </div>

    <script>
        // Course data
        const coursesData = {json.dumps(courses_data)};
        let currentCourse = null;
        let currentPath = [];

        function initializeDashboard() {{
            renderCourseList();
        }}

        function renderCourseList() {{
            const courseList = document.getElementById('courseList');
            const hostFilter = document.getElementById('hostFilter').value;
            const accountFilter = document.getElementById('accountFilter').value;

            courseList.innerHTML = '<h3 style="margin-bottom: 1rem;">📚 Courses</h3>';

            // Filter and render courses
            let allCourses = [];

            if (accountFilter === 'all' || accountFilter === 'admin') {{
                allCourses = allCourses.concat(coursesData.admin.map(c => ({{...c, account: 'admin'}})));
            }}

            if (accountFilter === 'all' || accountFilter === 'personal') {{
                allCourses = allCourses.concat(coursesData.personal.map(c => ({{...c, account: 'personal'}})));
            }}

            // Filter by host
            if (hostFilter !== 'all') {{
                allCourses = allCourses.filter(c => c.host === hostFilter);
            }}

            if (allCourses.length === 0) {{
                courseList.innerHTML += '<div class="empty-state"><p>No courses found</p></div>';
                return;
            }}

            allCourses.forEach((course, index) => {{
                const courseItem = document.createElement('div');
                courseItem.className = 'course-item';
                courseItem.onclick = () => selectCourse(course);

                const hostLabel = course.host === 'both' ? 'Shared' :
                                 course.host === 'personal' ? 'Personal' :
                                 course.host.split('@')[0];

                const latestDate = course.mostRecentSession && course.mostRecentSession !== '0000-00-00'
                    ? ` • Latest: ${{course.mostRecentSession}}`
                    : '';

                courseItem.innerHTML = `
                    <div class="course-title">${{course.name}}</div>
                    <div class="course-meta">
                        Host: ${{hostLabel}} •
                        ${{course.folders.length}} sessions${{latestDate}}
                    </div>
                `;

                courseList.appendChild(courseItem);
            }});
        }}

        function selectCourse(course) {{
            currentCourse = course;
            currentPath = [course.name];

            // Update active state
            document.querySelectorAll('.course-item').forEach(item => {{
                item.classList.remove('active');
            }});
            event.currentTarget.classList.add('active');

            renderFolderContents(course);
        }}

        function renderFolderContents(contents) {{
            const browser = document.getElementById('folderBrowser');

            // Render breadcrumb
            let breadcrumbHtml = '<div class="breadcrumb">';
            currentPath.forEach((item, index) => {{
                breadcrumbHtml += `<span class="breadcrumb-item" onclick="navigateToPath(${{index}})">${{item}}</span>`;
                if (index < currentPath.length - 1) {{
                    breadcrumbHtml += ' / ';
                }}
            }});
            breadcrumbHtml += '</div>';

            // Render contents
            let contentHtml = '<div class="file-grid">';

            // Render folders first (already sorted by date, most recent first)
            contents.folders.forEach(folder => {{
                const icon = '📁';
                const sessionDate = folder.sessionDate ? `Session Date: ${{folder.sessionDate}}` : 'Date not found';
                contentHtml += `
                    <div class="file-item" onclick="openFolder('${{folder.id}}', '${{folder.name}}')">
                        <span class="file-icon">${{icon}}</span>
                        <div class="file-details">
                            <div class="file-name">${{folder.name}}</div>
                            <div class="file-meta">${{sessionDate}} • Modified: ${{formatDate(folder.modified)}}</div>
                        </div>
                        <div class="file-actions">
                            <a href="${{folder.link}}" target="_blank" class="action-btn" onclick="event.stopPropagation()">🔗</a>
                        </div>
                    </div>
                `;
            }});

            // Render files
            contents.files.forEach(file => {{
                const icon = getFileIcon(file.type);
                contentHtml += `
                    <div class="file-item">
                        <span class="file-icon">${{icon}}</span>
                        <div class="file-details">
                            <div class="file-name">${{file.name}}</div>
                            <div class="file-meta">${{file.type}} • ${{file.size}} • Modified: ${{formatDate(file.modified)}}</div>
                        </div>
                        <div class="file-actions">
                            <a href="${{file.viewLink}}" target="_blank" class="action-btn" title="View">👁️</a>
                            ${{file.downloadLink ? `<a href="${{file.downloadLink}}" target="_blank" class="action-btn" title="Download">⬇️</a>` : ''}}
                        </div>
                    </div>
                `;
            }});

            if (contents.folders.length === 0 && contents.files.length === 0) {{
                contentHtml += '<div class="empty-state"><p>This folder is empty</p></div>';
            }}

            contentHtml += '</div>';

            browser.innerHTML = breadcrumbHtml + contentHtml;
        }}

        function openFolder(folderId, folderName) {{
            // This would normally fetch the folder contents from the server
            // For now, we'll show a placeholder
            alert('In a full implementation, this would load folder: ' + folderName);
        }}

        function navigateToPath(index) {{
            // Navigate to a specific path in the breadcrumb
            currentPath = currentPath.slice(0, index + 1);
            if (index === 0 && currentCourse) {{
                renderFolderContents(currentCourse);
            }}
        }}

        function getFileIcon(type) {{
            const icons = {{
                'video': '🎥',
                'audio': '🎵',
                'transcript': '📝',
                'data': '📊',
                'text': '📄',
                'file': '📎'
            }};
            return icons[type] || icons['file'];
        }}

        function formatDate(dateString) {{
            if (!dateString) return 'Unknown';
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {{ month: 'short', day: 'numeric', year: 'numeric' }});
        }}

        function filterCourses() {{
            renderCourseList();
        }}

        // Initialize on load
        document.addEventListener('DOMContentLoaded', initializeDashboard);
    </script>
</body>
</html>"""

    return html_content

def main():
    """Main function to generate the dashboard."""
    logger.info("Generating Drive content dashboard...")

    # Get Drive service
    drive_service = get_drive_service()

    # Fetch all course data
    courses_data = get_all_course_folders(drive_service)

    # Generate HTML
    html_content = generate_html_dashboard(courses_data)

    # Save to file
    output_file = "drive_browser_dashboard.html"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)

    logger.info(f"Dashboard generated successfully: {output_file}")
    logger.info(f"Total courses: {len(courses_data['admin'])} admin, {len(courses_data['personal'])} personal")

    return output_file

if __name__ == "__main__":
    dashboard_file = main()
    print(f"\n✅ Dashboard created: {dashboard_file}")
    print("Run 'open drive_browser_dashboard.html' to view it")