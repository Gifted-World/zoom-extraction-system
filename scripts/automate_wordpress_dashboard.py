#!/usr/bin/env python3
"""
Automated WordPress Dashboard Publisher
Uses .env credentials to automatically publish M3 dashboard to WordPress
"""

import os
import sys
import json
import requests
import base64
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class WordPressAutomation:
    def __init__(self):
        self.site = os.getenv('WORDPRESS_SITE', 'genwise.in')
        self.username = os.getenv('WORDPRESS_USERNAME')
        self.app_password = os.getenv('WORDPRESS_APP_PASSWORD')

        if not all([self.username, self.app_password]):
            raise ValueError("WordPress credentials not found in .env file")

        # Create basic auth header
        credentials = f"{self.username}:{self.app_password}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        self.headers = {
            'Authorization': f'Basic {encoded_credentials}',
            'Content-Type': 'application/json'
        }

        self.base_url = f"https://public-api.wordpress.com/wp/v2/sites/{self.site}"

    def generate_dashboard(self):
        """Generate the latest M3 dashboard."""
        print("🔄 Generating latest M3 dashboard...")

        try:
            from create_final_m3_dashboard import FinalM3Dashboard
            dashboard = FinalM3Dashboard()
            dashboard_file = dashboard.generate_dashboard()

            print(f"✅ Dashboard generated: {dashboard_file}")
            return dashboard_file
        except Exception as e:
            print(f"❌ Error generating dashboard: {e}")
            return None

    def read_dashboard_content(self, dashboard_file):
        """Read the HTML content from the dashboard file."""
        try:
            with open(dashboard_file, 'r', encoding='utf-8') as f:
                content = f.read()

            file_size = os.path.getsize(dashboard_file)
            print(f"📊 Dashboard file size: {file_size:,} bytes")

            return content
        except Exception as e:
            print(f"❌ Error reading dashboard file: {e}")
            return None

    def find_existing_page(self, slug='m3-dashboard'):
        """Find existing M3 dashboard page."""
        try:
            url = f"{self.base_url}/pages"
            params = {'slug': slug, 'per_page': 10}

            response = requests.get(url, headers=self.headers, params=params)

            if response.status_code == 200:
                pages = response.json()
                if pages:
                    return pages[0]['id']

            return None
        except Exception as e:
            print(f"⚠️ Error finding existing page: {e}")
            return None

    def create_or_update_page(self, content, page_id=None):
        """Create new page or update existing one."""
        title = f"M3 Sep 2025 Attendance Dashboard"
        slug = "m3-dashboard"

        # Prepare page data
        page_data = {
            'title': title,
            'content': content,
            'slug': slug,
            'status': 'publish',
            'type': 'page'
        }

        try:
            if page_id:
                # Update existing page
                url = f"{self.base_url}/pages/{page_id}"
                response = requests.post(url, headers=self.headers, json=page_data)
                action = "Updated"
            else:
                # Create new page
                url = f"{self.base_url}/pages"
                response = requests.post(url, headers=self.headers, json=page_data)
                action = "Created"

            if response.status_code in [200, 201]:
                result = response.json()
                page_url = result.get('link', f"https://{self.site}/m3-dashboard")
                print(f"✅ {action} page successfully!")
                print(f"🔗 URL: {page_url}")
                return page_url
            else:
                print(f"❌ Failed to {action.lower()} page: {response.status_code}")
                print(f"Response: {response.text}")
                return None

        except Exception as e:
            print(f"❌ Error creating/updating page: {e}")
            return None

    def publish_dashboard(self):
        """Main method to publish dashboard to WordPress."""
        print("🚀 Starting WordPress Dashboard Automation")
        print("="*50)

        # Step 1: Generate dashboard
        dashboard_file = self.generate_dashboard()
        if not dashboard_file:
            return False

        # Step 2: Read content
        content = self.read_dashboard_content(dashboard_file)
        if not content:
            return False

        # Step 3: Find existing page
        print("🔍 Checking for existing M3 dashboard page...")
        page_id = self.find_existing_page()

        if page_id:
            print(f"📄 Found existing page (ID: {page_id})")
        else:
            print("📄 No existing page found, will create new one")

        # Step 4: Create or update page
        print("📤 Publishing to WordPress...")
        page_url = self.create_or_update_page(content, page_id)

        if page_url:
            # Step 5: Log success
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"\n✅ DASHBOARD AUTOMATION SUCCESSFUL")
            print(f"📅 Published at: {timestamp}")
            print(f"🔗 Live URL: {page_url}")

            # Save last update info
            update_info = {
                'last_update': timestamp,
                'page_url': page_url,
                'file_size': os.path.getsize(dashboard_file),
                'page_id': page_id
            }

            with open('wordpress_dashboard_info.json', 'w') as f:
                json.dump(update_info, f, indent=2)

            return True
        else:
            print("❌ DASHBOARD AUTOMATION FAILED")
            return False

def main():
    """Main execution function."""
    try:
        automation = WordPressAutomation()
        success = automation.publish_dashboard()

        if success:
            print("\n🎉 WordPress automation completed successfully!")
            sys.exit(0)
        else:
            print("\n💥 WordPress automation failed!")
            sys.exit(1)

    except Exception as e:
        print(f"💥 Critical error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()