#!/usr/bin/env python3
"""
Update WordPress page slug to m3-sep2025-dashboard
"""

import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

def update_page_slug():
    """Update the WordPress page slug to m3-sep2025-dashboard"""

    site = os.getenv('WORDPRESS_SITE')
    oauth_token = os.getenv('WORDPRESS_OAUTH_TOKEN')

    headers = {
        'Authorization': f'Bearer {oauth_token}',
        'Content-Type': 'application/json'
    }

    base_url = f"https://public-api.wordpress.com/rest/v1.1/sites/{site}"

    # Find the existing dashboard page
    print("🔍 Finding existing M3 dashboard page...")
    url = f"{base_url}/posts"
    params = {'type': 'page', 'slug': 'm3-dashboard', 'number': 10}

    response = requests.get(url, headers=headers, params=params)

    if response.status_code == 200:
        data = response.json()
        posts = data.get('posts', [])
        for post in posts:
            if post.get('slug') == 'm3-dashboard':
                page_id = post.get('ID')
                print(f"📄 Found existing page (ID: {page_id})")
                break
        else:
            print("❌ No existing m3-dashboard page found")
            return False
    else:
        print(f"❌ Error finding page: {response.status_code}")
        return False

    # Update the page with new slug
    print("🔄 Updating page slug to m3-sep2025-dashboard...")
    update_url = f"{base_url}/posts/{page_id}"

    page_data = {
        'slug': 'm3-sep2025-dashboard',
        'title': 'M3 Sep 2025 Attendance Dashboard'
    }

    response = requests.post(update_url, headers=headers, json=page_data)

    if response.status_code == 200:
        result = response.json()
        new_url = result.get('URL', f"https://{site}/m3-sep2025-dashboard")
        print(f"✅ Page slug updated successfully!")
        print(f"🔗 New URL: {new_url}")
        return True
    else:
        print(f"❌ Failed to update slug: {response.status_code}")
        print(f"Response: {response.text}")
        return False

if __name__ == "__main__":
    print("🚀 Updating WordPress page slug...")
    success = update_page_slug()

    if success:
        print("✅ Slug update completed!")
    else:
        print("❌ Slug update failed!")