#!/usr/bin/env python3
"""
WordPress Redirect Solution - Create a simple redirect to hosted dashboard
"""

import os
import sys
import requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

def create_redirect_content():
    """Create simple redirect content for WordPress"""

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')

    # Simple redirect content that WordPress can handle
    content = f"""
<div style="text-align: center; padding: 40px; background: #f9f9f9; border-radius: 8px; margin: 20px 0;">
    <h2>🔄 Loading M3 Sep 2025 Attendance Dashboard...</h2>
    <p style="color: #666;">Please wait while we redirect you to the interactive dashboard.</p>
    <p><strong>Last Updated:</strong> {timestamp}</p>
</div>

<script>
// Redirect to the actual dashboard file
window.location.href = "https://genwise.in/wp-content/uploads/m3_dashboard.html";
</script>

<div style="margin-top: 20px; text-align: center;">
    <p>If automatic redirect doesn't work:</p>
    <a href="https://genwise.in/wp-content/uploads/m3_dashboard.html"
       style="background: #0073aa; color: white; padding: 12px 24px;
              text-decoration: none; border-radius: 4px; display: inline-block;">
        📊 Open M3 Dashboard
    </a>
</div>

<div style="margin-top: 30px; padding: 20px; background: white; border-radius: 6px;">
    <h3>📈 Dashboard Features:</h3>
    <ul style="text-align: left; max-width: 600px; margin: 0 auto;">
        <li>✅ Live attendance data from all M3 Sep 2025 sessions</li>
        <li>✅ Course-specific views (Primary Math, MS Math, Science)</li>
        <li>✅ School group filters (TVS, SNS, PSBB, GEMS, etc.)</li>
        <li>✅ Alphabetical sorting and search</li>
        <li>✅ CSV export functionality</li>
        <li>✅ Cross-course attendance tracking</li>
    </ul>
</div>
"""

    return content

def upload_dashboard_file():
    """Upload the actual dashboard file to WordPress media library"""

    # Generate dashboard first
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    try:
        from create_final_m3_dashboard import FinalM3Dashboard
        dashboard = FinalM3Dashboard()
        dashboard_file = dashboard.generate_dashboard()
        print(f"✅ Dashboard generated: {dashboard_file}")
    except Exception as e:
        print(f"❌ Error generating dashboard: {e}")
        return None

    site = os.getenv('WORDPRESS_SITE')
    oauth_token = os.getenv('WORDPRESS_OAUTH_TOKEN')

    headers = {
        'Authorization': f'Bearer {oauth_token}'
    }

    # Upload file to WordPress media library
    upload_url = f"https://public-api.wordpress.com/rest/v1.1/sites/{site}/media/new"

    with open(dashboard_file, 'rb') as f:
        files = {
            'media[]': ('m3_dashboard.html', f, 'text/html')
        }

        data = {
            'attrs[0][title]': 'M3 Dashboard',
            'attrs[0][description]': 'M3 Sep 2025 Attendance Dashboard'
        }

        response = requests.post(upload_url, headers=headers, files=files, data=data)

    if response.status_code == 200:
        result = response.json()
        if 'media' in result and len(result['media']) > 0:
            file_url = result['media'][0].get('URL')
            print(f"✅ Dashboard uploaded successfully!")
            print(f"🔗 File URL: {file_url}")
            return file_url
        else:
            print(f"❌ Upload response unexpected: {result}")
            return None
    else:
        print(f"❌ Upload failed: {response.status_code}")
        print(f"Response: {response.text}")
        return None

def update_page_with_redirect(dashboard_url):
    """Update WordPress page with redirect content"""

    site = os.getenv('WORDPRESS_SITE')
    oauth_token = os.getenv('WORDPRESS_OAUTH_TOKEN')

    headers = {
        'Authorization': f'Bearer {oauth_token}',
        'Content-Type': 'application/json'
    }

    # Find the page
    url = f"https://public-api.wordpress.com/rest/v1.1/sites/{site}/posts"
    params = {'type': 'page', 'slug': 'm3-dashboard', 'number': 10}

    response = requests.get(url, headers=headers, params=params)

    if response.status_code == 200:
        data = response.json()
        posts = data.get('posts', [])
        for post in posts:
            if post.get('slug') == 'm3-dashboard':
                page_id = post.get('ID')
                break
        else:
            print("❌ Page not found")
            return False
    else:
        print(f"❌ Error finding page: {response.status_code}")
        return False

    # Create redirect content with actual dashboard URL
    content = create_redirect_content()
    content = content.replace("https://genwise.in/wp-content/uploads/m3_dashboard.html", dashboard_url)

    # Update the page
    update_url = f"https://public-api.wordpress.com/rest/v1.1/sites/{site}/posts/{page_id}"

    page_data = {
        'title': 'M3 Sep 2025 Attendance Dashboard',
        'content': content,
        'status': 'publish'
    }

    response = requests.post(update_url, headers=headers, json=page_data)

    if response.status_code == 200:
        print("✅ Page updated with redirect content!")
        print(f"🔗 URL: https://{site}/m3-dashboard/")
        return True
    else:
        print(f"❌ Failed to update: {response.status_code}")
        print(f"Response: {response.text}")
        return False

def main():
    """Main execution"""
    print("🚀 WordPress Dashboard Redirect Solution")
    print("="*50)

    # Step 1: Upload dashboard file
    print("📤 Uploading dashboard file to WordPress...")
    dashboard_url = upload_dashboard_file()

    if not dashboard_url:
        print("❌ Failed to upload dashboard file")
        return False

    # Step 2: Update page with redirect
    print("🔄 Updating page with redirect...")
    success = update_page_with_redirect(dashboard_url)

    if success:
        print(f"\n✅ Solution implemented successfully!")
        print(f"🔗 Visit: https://{os.getenv('WORDPRESS_SITE')}/m3-dashboard/")
        print(f"📊 Dashboard will redirect to: {dashboard_url}")
    else:
        print("❌ Failed to implement redirect solution")

    return success

if __name__ == "__main__":
    main()