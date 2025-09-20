#!/usr/bin/env python3
"""
Upload M3 Dashboard to WordPress.com via REST API
"""

import os
import sys
import requests
import base64
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

def upload_dashboard_to_wordpress():
    """Upload the generated dashboard to WordPress.com"""

    # WordPress.com credentials from config
    WORDPRESS_SITE = config.WORDPRESS_SITE
    WORDPRESS_USERNAME = config.WORDPRESS_USERNAME
    WORDPRESS_APP_PASSWORD = config.WORDPRESS_APP_PASSWORD

    if not all([WORDPRESS_SITE, WORDPRESS_USERNAME, WORDPRESS_APP_PASSWORD]):
        print("❌ WordPress credentials not configured in .env file")
        print("Add: WORDPRESS_SITE, WORDPRESS_USERNAME, WORDPRESS_APP_PASSWORD")
        return None

    # Generate fresh dashboard
    print("Generating latest M3 dashboard...")
    from create_final_m3_dashboard import FinalM3Dashboard
    dashboard = FinalM3Dashboard()
    dashboard_file = dashboard.generate_dashboard()

    # Read the generated HTML
    with open(dashboard_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # Option A: Upload as media file
    def upload_as_media():
        url = f"https://public-api.wordpress.com/rest/v1.1/sites/{WORDPRESS_SITE}/media/new"

        files = {
            'media[]': ('m3_dashboard.html', html_content, 'text/html')
        }

        auth = (WORDPRESS_USERNAME, WORDPRESS_APP_PASSWORD)

        response = requests.post(url, files=files, auth=auth)

        if response.status_code == 200:
            result = response.json()
            dashboard_url = result['media'][0]['URL']
            print(f"✅ Dashboard uploaded successfully!")
            print(f"🔗 Access at: {dashboard_url}")
            return dashboard_url
        else:
            print(f"❌ Upload failed: {response.status_code}")
            print(response.text)
            return None

    # Option B: Update a WordPress page
    def update_wordpress_page():
        # First, get or create the dashboard page
        pages_url = f"https://public-api.wordpress.com/wp/v2/sites/{WORDPRESS_SITE}/posts"
        auth = (WORDPRESS_USERNAME, WORDPRESS_APP_PASSWORD)

        # Check if M3 Dashboard page exists
        response = requests.get(f"{pages_url}?type=page&search=M3 Dashboard", auth=auth)

        page_data = {
            'title': 'M3 Sep 2025 - Attendance Dashboard',
            'content': html_content,
            'type': 'page',
            'status': 'publish'
        }

        if response.status_code == 200:
            pages = response.json()['posts']
            existing_page = next((p for p in pages if 'M3 Dashboard' in p['title']), None)

            if existing_page:
                # Update existing page
                page_id = existing_page['ID']
                update_url = f"{pages_url}/{page_id}"
                response = requests.post(update_url, json=page_data, auth=auth)

                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ Dashboard page updated successfully!")
                    print(f"🔗 Access at: {result['URL']}")
                    return result['URL']

        # Create new page
        response = requests.post(pages_url, json=page_data, auth=auth)

        if response.status_code == 201:
            result = response.json()
            print(f"✅ Dashboard page created successfully!")
            print(f"🔗 Access at: {result['URL']}")
            return result['URL']
        else:
            print(f"❌ Page creation failed: {response.status_code}")
            print(response.text)
            return None

    # Choose your preferred method
    print("Choose upload method:")
    print("1. Upload as HTML file (simple)")
    print("2. Create/update WordPress page (integrated)")

    # For automation, use method 2 (WordPress page)
    return update_wordpress_page()

if __name__ == "__main__":
    upload_dashboard_to_wordpress()