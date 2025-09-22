#!/usr/bin/env python3
"""
WordPress cURL Solution - Using the working WordPress.com API with HTML block formatting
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

class WordPressCurlSolution:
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

    def format_html_for_wordpress(self, dashboard_file):
        """Format HTML content for WordPress.com with proper block structure."""
        try:
            with open(dashboard_file, 'r', encoding='utf-8') as f:
                html_content = f.read()

            file_size = os.path.getsize(dashboard_file)
            print(f"📊 Dashboard file size: {file_size:,} bytes")

            # WordPress.com block format for Custom HTML
            # This should render the HTML directly instead of escaping it
            wp_content = f"""<!-- wp:html -->
{html_content}
<!-- /wp:html -->"""

            return wp_content
        except Exception as e:
            print(f"❌ Error reading dashboard file: {e}")
            return None

    def find_dashboard_page(self):
        """Find the M3 dashboard page."""
        try:
            url = f"{self.base_url}/posts"
            params = {'type': 'page', 'slug': 'm3-sep2025-dashboard', 'number': 10}

            response = requests.get(url, headers=self.headers, params=params)

            if response.status_code == 200:
                data = response.json()
                posts = data.get('posts', [])
                for post in posts:
                    if post.get('slug') in ['m3-sep2025-dashboard', 'm3-dashboard']:
                        return post.get('ID')
                return None
            else:
                print(f"⚠️ Error finding page: {response.status_code}")
                return None

        except Exception as e:
            print(f"❌ Error finding page: {e}")
            return None

    def update_page_with_html_blocks(self, page_id, content):
        """Update page using WordPress.com API with HTML block formatting."""
        url = f"{self.base_url}/posts/{page_id}"

        # Try different content formatting approaches
        formats_to_try = [
            # Format 1: WordPress Block Editor format - empty title to avoid duplication
            {
                'title': '',
                'content': content,
                'status': 'publish',
                'format': 'standard'
            },
            # Format 2: Raw HTML approach
            {
                'title': '',
                'content': content.replace('<!-- wp:html -->', '').replace('<!-- /wp:html -->', ''),
                'status': 'publish',
                'format': 'aside'
            }
        ]

        for i, page_data in enumerate(formats_to_try, 1):
            print(f"🧪 Trying format {i}...")

            try:
                response = requests.post(url, headers=self.headers, json=page_data)

                if response.status_code == 200:
                    result = response.json()
                    base_url = result.get('URL', f"https://{self.site}/m3-dashboard")
                    # Add timestamp to bust cache
                    import time
                    timestamp = int(time.time())
                    page_url = f"{base_url}?v={timestamp}"
                    print(f"✅ Page updated successfully with format {i}!")
                    print(f"🔗 URL: {page_url}")
                    print(f"💡 Cache-busted URL for sharing: {page_url}")
                    return page_url
                else:
                    print(f"⚠️ Format {i} failed: {response.status_code}")
                    if i == len(formats_to_try):
                        print(f"Response: {response.text}")

            except Exception as e:
                print(f"❌ Error with format {i}: {e}")

        return None

    def generate_curl_command(self, page_id, content):
        """Generate cURL command as fallback."""

        # Escape content for shell
        escaped_content = content.replace('"', '\\"').replace('\n', '\\n')

        curl_command = f'''
# cURL command for manual execution:
curl -X POST \\
  -H "Authorization: Bearer {self.oauth_token}" \\
  -H "Content-Type: application/json" \\
  -d '{{
    "title": "M3 Sep 2025 Attendance Dashboard",
    "content": "{escaped_content}",
    "status": "publish"
  }}' \\
  "{self.base_url}/posts/{page_id}"
'''

        # Save to file
        with open('wordpress_curl_command.sh', 'w') as f:
            f.write(curl_command)

        print(f"📝 cURL command saved to: wordpress_curl_command.sh")
        return curl_command

    def publish_dashboard(self):
        """Main method to publish dashboard."""
        print("🚀 WordPress cURL Solution - HTML Block Publishing")
        print("="*60)

        # Step 1: Generate dashboard
        dashboard_file = self.generate_dashboard()
        if not dashboard_file:
            return False

        # Step 2: Format HTML for WordPress
        content = self.format_html_for_wordpress(dashboard_file)
        if not content:
            return False

        # Step 3: Find page
        page_id = self.find_dashboard_page()
        if not page_id:
            print("❌ Dashboard page not found")
            return False

        print(f"📄 Found dashboard page (ID: {page_id})")

        # Step 4: Try to update with HTML blocks
        page_url = self.update_page_with_html_blocks(page_id, content)

        if page_url:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"\n✅ DASHBOARD PUBLISHING SUCCESSFUL")
            print(f"📅 Published at: {timestamp}")
            print(f"🔗 Live URL: {page_url}")
            return True
        else:
            # Step 5: Generate cURL command as fallback
            print("⚠️ API update failed, generating cURL command...")
            self.generate_curl_command(page_id, content)
            print("💡 Try running the generated cURL command manually")
            return False

def main():
    """Main execution function."""
    try:
        publisher = WordPressCurlSolution()
        success = publisher.publish_dashboard()

        if success:
            print("\n🎉 WordPress HTML publishing completed successfully!")
            sys.exit(0)
        else:
            print("\n⚠️ Automated publishing failed, but cURL command generated")
            sys.exit(1)

    except Exception as e:
        print(f"💥 Critical error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()