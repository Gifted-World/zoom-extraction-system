#!/usr/bin/env python3
"""
WordPress REST API Solution - Direct HTML content publishing
Using the WordPress REST API with proper HTML block formatting
"""

import os
import sys
import json
import requests
import base64
from datetime import datetime
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
load_dotenv()

class WordPressRESTPublisher:
    def __init__(self):
        self.site = os.getenv('WORDPRESS_SITE')
        self.username = os.getenv('WORDPRESS_USERNAME')
        self.app_password = os.getenv('WORDPRESS_APP_PASSWORD')

        if not all([self.site, self.username, self.app_password]):
            raise ValueError("Missing WordPress credentials in .env file")

        # Use WordPress REST API directly (not WordPress.com API)
        self.base_url = f"https://{self.site}/wp-json/wp/v2"

        # Create basic auth header for Application Password
        credentials = f"{self.username}:{self.app_password}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        self.headers = {
            'Authorization': f'Basic {encoded_credentials}',
            'Content-Type': 'application/json'
        }

        print(f"🔧 WordPress REST API Setup:")
        print(f"   Site: {self.site}")
        print(f"   Username: {self.username}")
        print(f"   API Base: {self.base_url}")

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

    def read_dashboard_html(self, dashboard_file):
        """Read and format HTML content for WordPress blocks."""
        try:
            with open(dashboard_file, 'r', encoding='utf-8') as f:
                html_content = f.read()

            file_size = os.path.getsize(dashboard_file)
            print(f"📊 Dashboard file size: {file_size:,} bytes")

            # Wrap HTML content in WordPress Custom HTML block
            # This tells WordPress to render the HTML directly
            wp_content = f"""
<!-- wp:html -->
{html_content}
<!-- /wp:html -->
"""

            return wp_content
        except Exception as e:
            print(f"❌ Error reading dashboard file: {e}")
            return None

    def find_dashboard_page(self):
        """Find the M3 dashboard page by slug."""
        try:
            url = f"{self.base_url}/pages"
            params = {'slug': 'm3-dashboard', 'per_page': 10}

            response = requests.get(url, headers=self.headers, params=params)

            if response.status_code == 200:
                pages = response.json()
                if pages:
                    page_id = pages[0]['id']
                    print(f"📄 Found existing dashboard page (ID: {page_id})")
                    return page_id
                else:
                    print("📄 No existing dashboard page found")
                    return None
            else:
                print(f"⚠️ Error finding page: {response.status_code}")
                print(f"Response: {response.text}")
                return None

        except Exception as e:
            print(f"❌ Error finding page: {e}")
            return None

    def update_page_content(self, page_id, content):
        """Update page content using WordPress REST API."""
        url = f"{self.base_url}/pages/{page_id}"

        page_data = {
            'title': 'M3 Sep 2025 Attendance Dashboard',
            'content': content,
            'status': 'publish'
        }

        try:
            response = requests.post(url, headers=self.headers, json=page_data)

            if response.status_code == 200:
                result = response.json()
                page_url = result.get('link', f"https://{self.site}/m3-dashboard")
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

    def create_new_page(self, content):
        """Create new dashboard page if none exists."""
        url = f"{self.base_url}/pages"

        page_data = {
            'title': 'M3 Sep 2025 Attendance Dashboard',
            'content': content,
            'slug': 'm3-dashboard',
            'status': 'publish'
        }

        try:
            response = requests.post(url, headers=self.headers, json=page_data)

            if response.status_code == 201:
                result = response.json()
                page_url = result.get('link', f"https://{self.site}/m3-dashboard")
                print(f"✅ New page created successfully!")
                print(f"🔗 URL: {page_url}")
                return page_url
            else:
                print(f"❌ Failed to create page: {response.status_code}")
                print(f"Response: {response.text}")
                return None

        except Exception as e:
            print(f"❌ Error creating page: {e}")
            return None

    def publish_dashboard(self):
        """Main method to publish dashboard using WordPress REST API."""
        print("🚀 WordPress REST API Dashboard Publishing")
        print("="*60)

        # Step 1: Generate dashboard
        dashboard_file = self.generate_dashboard()
        if not dashboard_file:
            return False

        # Step 2: Read and format HTML content
        content = self.read_dashboard_html(dashboard_file)
        if not content:
            return False

        # Step 3: Find existing page or create new one
        page_id = self.find_dashboard_page()

        if page_id:
            # Update existing page
            print("📤 Updating existing dashboard page...")
            page_url = self.update_page_content(page_id, content)
        else:
            # Create new page
            print("📤 Creating new dashboard page...")
            page_url = self.create_new_page(content)

        if page_url:
            # Step 4: Log success
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"\n✅ DASHBOARD PUBLISHING SUCCESSFUL")
            print(f"📅 Published at: {timestamp}")
            print(f"🔗 Live URL: {page_url}")

            # Save update info
            update_info = {
                'last_update': timestamp,
                'page_url': page_url,
                'file_size': os.path.getsize(dashboard_file),
                'method': 'wordpress_rest_api',
                'page_id': page_id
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
        publisher = WordPressRESTPublisher()
        success = publisher.publish_dashboard()

        if success:
            print("\n🎉 WordPress REST API automation completed successfully!")
            sys.exit(0)
        else:
            print("\n💥 WordPress REST API automation failed!")
            sys.exit(1)

    except Exception as e:
        print(f"💥 Critical error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()