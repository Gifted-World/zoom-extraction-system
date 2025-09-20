#!/usr/bin/env python3
"""
Fix WordPress HTML rendering - Create shortcode or embed approach
"""

import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

def create_wordpress_shortcode_content():
    """Create content that will render properly in WordPress"""

    # Generate the dashboard
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    try:
        from create_final_m3_dashboard import FinalM3Dashboard
        dashboard = FinalM3Dashboard()
        dashboard_file = dashboard.generate_dashboard()
        print(f"✅ Dashboard generated: {dashboard_file}")
    except Exception as e:
        print(f"❌ Error generating dashboard: {e}")
        return None

    # Read the dashboard content
    with open(dashboard_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # WordPress-safe content - use shortcode approach
    wordpress_content = f"""
[raw]
{html_content}
[/raw]

<!-- If raw shortcode doesn't work, the dashboard is also available as a direct file -->
<p><strong>Note:</strong> If the dashboard doesn't display above, please contact support.</p>
<p>Dashboard generated: {dashboard_file}</p>
"""

    return wordpress_content

def update_wordpress_page_with_shortcode():
    """Update WordPress page with shortcode content"""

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

    # Generate shortcode content
    content = create_wordpress_shortcode_content()
    if not content:
        return False

    # Update the page
    update_url = f"https://public-api.wordpress.com/rest/v1.1/sites/{site}/posts/{page_id}"

    page_data = {
        'title': 'M3 Sep 2025 Attendance Dashboard',
        'content': content,
        'status': 'publish'
    }

    response = requests.post(update_url, headers=headers, json=page_data)

    if response.status_code == 200:
        print("✅ Page updated with shortcode content!")
        print(f"🔗 URL: https://{site}/m3-dashboard/")
        return True
    else:
        print(f"❌ Failed to update: {response.status_code}")
        print(f"Response: {response.text}")
        return False

if __name__ == "__main__":
    print("🔧 Fixing WordPress HTML rendering...")
    success = update_wordpress_page_with_shortcode()

    if not success:
        print("\n📋 Alternative: Manual steps to fix")
        print("1. Go to: https://genwise.in/wp-admin")
        print("2. Pages → M3 Sep 2025 Attendance Dashboard → Edit")
        print("3. Switch to 'Code Editor' or 'HTML' view")
        print("4. Replace content with HTML from m3_final_dashboard.html")
        print("5. Update page")