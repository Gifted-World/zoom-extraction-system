#!/usr/bin/env python3
"""
Simple WordPress.com Dashboard Upload
"""

import os
import sys
import requests
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

def simple_wordpress_upload():
    """Simple upload to WordPress.com using REST API v1.1"""

    # Generate fresh dashboard
    print("Generating latest M3 dashboard...")
    from create_final_m3_dashboard import FinalM3Dashboard
    dashboard = FinalM3Dashboard()
    dashboard_file = dashboard.generate_dashboard()

    # Read the generated HTML
    with open(dashboard_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # WordPress.com REST API v1.1 (more reliable)
    site_url = f"https://public-api.wordpress.com/rest/v1.1/sites/{config.WORDPRESS_SITE}"
    auth = (config.WORDPRESS_USERNAME, config.WORDPRESS_APP_PASSWORD)

    # Create or update page
    page_data = {
        'title': 'M3 Sep 2025 Attendance Dashboard',
        'content': html_content,
        'type': 'page',
        'status': 'publish',
        'slug': 'm3-dashboard'
    }

    headers = {
        'Content-Type': 'application/json'
    }

    print("🔄 Uploading dashboard to WordPress.com...")

    # Try to create new page
    response = requests.post(f"{site_url}/posts/new",
                           json=page_data,
                           auth=auth,
                           headers=headers)

    if response.status_code in [200, 201]:
        result = response.json()
        dashboard_url = result.get('URL', f"https://{config.WORDPRESS_SITE}/m3-dashboard")
        print(f"✅ Dashboard uploaded successfully!")
        print(f"🔗 Access at: {dashboard_url}")
        return dashboard_url
    else:
        print(f"❌ Upload failed: {response.status_code}")
        print(f"Response: {response.text}")

        # Check if it's because page already exists
        if "already exists" in response.text.lower():
            print("📝 Page might already exist. Try updating it manually.")
            return f"https://{config.WORDPRESS_SITE}/m3-dashboard"

        return None

if __name__ == "__main__":
    if not all([config.WORDPRESS_SITE, config.WORDPRESS_USERNAME, config.WORDPRESS_APP_PASSWORD]):
        print("❌ WordPress credentials not configured in .env file")
        print("Required: WORDPRESS_SITE, WORDPRESS_USERNAME, WORDPRESS_APP_PASSWORD")
    else:
        simple_wordpress_upload()