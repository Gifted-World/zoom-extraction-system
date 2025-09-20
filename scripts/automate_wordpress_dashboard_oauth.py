#!/usr/bin/env python3
"""
Automated WordPress Dashboard Publisher with OAuth2
Uses proper OAuth2 authentication for Commerce plan full API access
"""

import os
import sys
import json
import requests
from datetime import datetime
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
load_dotenv()

class WordPressOAuthPublisher:
    def __init__(self):
        self.site = os.getenv('WORDPRESS_SITE')
        self.oauth_token = os.getenv('WORDPRESS_OAUTH_TOKEN')

        if not self.oauth_token:
            raise ValueError("No OAuth token found. Run wordpress_oauth_setup.py first")

        self.headers = {
            'Authorization': f'Bearer {self.oauth_token}',
            'Content-Type': 'application/json'
        }

        self.base_url = f"https://public-api.wordpress.com/rest/v1.1/sites/{self.site}"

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
            url = f"{self.base_url}/posts"
            params = {'type': 'page', 'slug': slug, 'number': 10}

            response = requests.get(url, headers=self.headers, params=params)

            if response.status_code == 200:
                data = response.json()
                posts = data.get('posts', [])
                for post in posts:
                    if post.get('slug') == slug:
                        return post.get('ID')

            return None
        except Exception as e:
            print(f"⚠️ Error finding existing page: {e}")
            return None

    def update_page_content(self, page_id, content):
        """Update existing page with new dashboard content."""
        url = f"{self.base_url}/posts/{page_id}"

        page_data = {
            'title': 'M3 Sep 2025 Attendance Dashboard',
            'content': content,
            'status': 'publish'
        }

        try:
            response = requests.post(url, headers=self.headers, json=page_data)

            if response.status_code == 200:
                result = response.json()
                page_url = result.get('URL', f"https://{self.site}/m3-dashboard")
                print(f"✅ Page updated successfully!")
                print(f"🔗 URL: {page_url}")
                return page_url
            else:
                print(f"❌ Failed to update page: {response.status_code}")
                print(f"Response: {response.text}")
                return None

        except Exception as e:
            print(f"❌ Error updating page: {e}")
            return None

    def publish_dashboard(self):
        """Main method to publish dashboard to WordPress."""
        print("🚀 Starting WordPress Dashboard Publishing with OAuth2")
        print("="*60)

        # Step 1: Generate dashboard
        dashboard_file = self.generate_dashboard()
        if not dashboard_file:
            return False

        # Step 2: Read content
        content = self.read_dashboard_content(dashboard_file)
        if not content:
            return False

        # Step 3: Find existing page
        print("🔍 Looking for existing M3 dashboard page...")
        page_id = self.find_existing_page()

        if page_id:
            print(f"📄 Found existing page (ID: {page_id})")
            # Step 4: Update existing page
            print("📤 Updating dashboard content...")
            page_url = self.update_page_content(page_id, content)
        else:
            print("❌ No existing page found. Create one manually first at:")
            print("https://genwise.in/wp-admin → Pages → Add New → Title: 'M3 Sep 2025 Attendance Dashboard' → Slug: 'm3-dashboard'")
            return False

        if page_url:
            # Step 5: Log success
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"\n✅ DASHBOARD PUBLISHING SUCCESSFUL")
            print(f"📅 Published at: {timestamp}")
            print(f"🔗 Live URL: {page_url}")

            # Save last update info
            update_info = {
                'last_update': timestamp,
                'page_url': page_url,
                'file_size': os.path.getsize(dashboard_file),
                'page_id': page_id,
                'method': 'oauth2_update'
            }

            with open('wordpress_dashboard_info.json', 'w') as f:
                json.dump(update_info, f, indent=2)

            return True
        else:
            print("❌ DASHBOARD PUBLISHING FAILED")
            return False

def main():
    """Main execution function."""
    try:
        publisher = WordPressOAuthPublisher()
        success = publisher.publish_dashboard()

        if success:
            print("\n🎉 WordPress OAuth automation completed successfully!")
            sys.exit(0)
        else:
            print("\n💥 WordPress OAuth automation failed!")
            sys.exit(1)

    except Exception as e:
        print(f"💥 Critical error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()