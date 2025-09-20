#!/usr/bin/env python3
"""
WordPress iframe solution - host dashboard elsewhere and embed
"""

import os
import sys
import requests
import shutil
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

def copy_dashboard_to_public_location():
    """Copy dashboard to a public accessible location"""

    # Generate dashboard
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    try:
        from create_final_m3_dashboard import FinalM3Dashboard
        dashboard = FinalM3Dashboard()
        dashboard_file = dashboard.generate_dashboard()
        print(f"✅ Dashboard generated: {dashboard_file}")
    except Exception as e:
        print(f"❌ Error generating dashboard: {e}")
        return None

    # Copy to a predictable location that can be served
    public_dashboard = "/tmp/m3_dashboard_public.html"
    shutil.copy2(dashboard_file, public_dashboard)

    print(f"📁 Dashboard copied to: {public_dashboard}")
    print("💡 You need to host this file on a web server for iframe access")

    return public_dashboard

def create_iframe_content():
    """Create WordPress content with iframe placeholder"""

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')

    # For now, create content that explains the situation
    content = f"""
<div style="padding: 20px; background: #f0f8ff; border-radius: 8px; margin: 20px 0;">
    <h2>📊 M3 Sep 2025 Attendance Dashboard</h2>
    <p><strong>Last Updated:</strong> {timestamp}</p>

    <div style="background: white; padding: 20px; border-radius: 6px; margin: 20px 0;">
        <h3>📈 Dashboard Features:</h3>
        <ul>
            <li>✅ Live attendance data from all M3 Sep 2025 sessions</li>
            <li>✅ Course-specific views (Primary Math, MS Math, Science)</li>
            <li>✅ School group filters (TVS, SNS, PSBB, GEMS, etc.)</li>
            <li>✅ Alphabetical sorting and search functionality</li>
            <li>✅ CSV export for filtered data</li>
            <li>✅ Cross-course attendance tracking</li>
        </ul>
    </div>

    <div style="background: #fffbf0; padding: 15px; border-radius: 6px; border-left: 4px solid #f39c12;">
        <h4>🔧 Dashboard Status:</h4>
        <p>The interactive dashboard is generated and ready. Due to WordPress.com limitations on HTML file hosting, the dashboard needs to be accessed directly.</p>

        <p><strong>Next Steps:</strong></p>
        <ol>
            <li>Host the dashboard file on a web server (GitHub Pages, Netlify, etc.)</li>
            <li>Embed using iframe once hosted</li>
            <li>Or provide direct download link</li>
        </ol>
    </div>

    <div style="text-align: center; margin: 20px 0;">
        <a href="mailto:rajesh@genwise.in?subject=M3 Dashboard Access"
           style="background: #0073aa; color: white; padding: 12px 24px;
                  text-decoration: none; border-radius: 4px; display: inline-block;">
            📧 Request Dashboard Access
        </a>
    </div>

    <div style="font-size: 12px; color: #666; text-align: center; margin-top: 20px;">
        Dashboard automatically updated daily with latest M3 attendance data
    </div>
</div>
"""

    return content

def update_wordpress_page():
    """Update WordPress page with iframe content"""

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

    # Update with iframe content
    content = create_iframe_content()

    update_url = f"https://public-api.wordpress.com/rest/v1.1/sites/{site}/posts/{page_id}"

    page_data = {
        'title': 'M3 Sep 2025 Attendance Dashboard',
        'content': content,
        'status': 'publish'
    }

    response = requests.post(update_url, headers=headers, json=page_data)

    if response.status_code == 200:
        print("✅ Page updated with status content!")
        print(f"🔗 URL: https://{site}/m3-dashboard/")
        return True
    else:
        print(f"❌ Failed to update: {response.status_code}")
        print(f"Response: {response.text}")
        return False

def main():
    """Main execution"""
    print("🔧 WordPress HTML Display Fix")
    print("="*40)

    # Copy dashboard to accessible location
    dashboard_file = copy_dashboard_to_public_location()

    if dashboard_file:
        print(f"✅ Dashboard ready: {dashboard_file}")
        print(f"📊 File size: {os.path.getsize(dashboard_file):,} bytes")

    # Update WordPress page
    success = update_wordpress_page()

    if success:
        print(f"\n✅ WordPress page updated!")
        print(f"🔗 Visit: https://{os.getenv('WORDPRESS_SITE')}/m3-dashboard/")
        print(f"\n💡 To enable full dashboard:")
        print(f"1. Host {dashboard_file} on a web server")
        print(f"2. Update the page with iframe pointing to hosted file")
    else:
        print("❌ Failed to update WordPress page")

    return success

if __name__ == "__main__":
    main()