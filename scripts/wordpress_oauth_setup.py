#!/usr/bin/env python3
"""
WordPress.com OAuth2 Authentication Setup
Based on Commerce plan documentation - should enable full API access
"""

import os
import sys
import requests
import json
from dotenv import load_dotenv

load_dotenv()

def register_wordpress_app():
    """Guide user through registering WordPress.com application"""

    print("🔧 WordPress.com OAuth2 Setup for Commerce Plan")
    print("="*60)
    print()
    print("Step 1: Register your application")
    print("👉 Go to: https://developer.wordpress.com/apps/")
    print("👉 Click 'Create New Application'")
    print()
    print("Use these settings:")
    print("  Name: M3 Dashboard Automation")
    print("  Description: Automated M3 attendance dashboard publishing")
    print("  Website URL: https://genwise.in")
    print("  Redirect URI: https://genwise.in/m3-dashboard")
    print("  JavaScript Origins: https://genwise.in")
    print()
    print("After creating the app, you'll get:")
    print("  - Client ID")
    print("  - Client Secret")
    print()
    print("Add these to your .env file:")
    print("  WORDPRESS_OAUTH_CLIENT_ID=your_client_id")
    print("  WORDPRESS_OAUTH_CLIENT_SECRET=your_client_secret")
    print()

def get_oauth_token():
    """Exchange application password for OAuth2 bearer token"""

    site = os.getenv('WORDPRESS_SITE')
    username = os.getenv('WORDPRESS_USERNAME')
    app_password = os.getenv('WORDPRESS_APP_PASSWORD')
    client_id = os.getenv('WORDPRESS_OAUTH_CLIENT_ID')
    client_secret = os.getenv('WORDPRESS_OAUTH_CLIENT_SECRET')

    if not all([client_id, client_secret]):
        print("❌ Missing OAuth credentials in .env file")
        print("Run register_wordpress_app() first")
        return None

    # WordPress.com Direct Token Exchange
    token_url = "https://public-api.wordpress.com/oauth2/token"

    data = {
        'grant_type': 'password',
        'client_id': client_id,
        'client_secret': client_secret,
        'username': username,
        'password': app_password,
        'scope': 'global'
    }

    try:
        response = requests.post(token_url, data=data)

        if response.status_code == 200:
            token_data = response.json()
            access_token = token_data.get('access_token')

            print("✅ OAuth2 token obtained successfully!")
            print(f"Token: {access_token[:20]}...")

            # Save token to .env
            with open('.env', 'a') as f:
                f.write(f"\nWORDPRESS_OAUTH_TOKEN={access_token}\n")

            return access_token
        else:
            print(f"❌ Token exchange failed: {response.status_code}")
            print(f"Response: {response.text}")
            return None

    except Exception as e:
        print(f"❌ Error getting token: {e}")
        return None

def test_oauth_page_creation():
    """Test page creation with OAuth2 token"""

    site = os.getenv('WORDPRESS_SITE')
    oauth_token = os.getenv('WORDPRESS_OAUTH_TOKEN')

    if not oauth_token:
        print("❌ No OAuth token found. Run get_oauth_token() first")
        return False

    # Use WordPress.com REST API v1.1 for Atomic sites
    url = f"https://public-api.wordpress.com/rest/v1.1/sites/{site}/posts/new"

    headers = {
        'Authorization': f'Bearer {oauth_token}',
        'Content-Type': 'application/json'
    }

    # Test page data
    page_data = {
        'title': 'M3 Sep 2025 Attendance Dashboard',
        'content': '<p>Dashboard loading...</p>',
        'type': 'page',
        'slug': 'm3-dashboard',
        'status': 'publish'
    }

    try:
        response = requests.post(url, headers=headers, json=page_data)

        if response.status_code in [200, 201]:
            result = response.json()
            page_url = result.get('URL', f"https://{site}/m3-dashboard")
            print(f"✅ Page created successfully!")
            print(f"🔗 URL: {page_url}")
            return True
        else:
            print(f"❌ Page creation failed: {response.status_code}")
            print(f"Response: {response.text}")
            return False

    except Exception as e:
        print(f"❌ Error creating page: {e}")
        return False

def main():
    """Main setup flow"""

    print("🚀 WordPress.com OAuth2 Setup for Full API Access")
    print("="*60)

    # Check if OAuth credentials exist
    client_id = os.getenv('WORDPRESS_OAUTH_CLIENT_ID')

    if not client_id:
        print("🔧 OAuth app not registered yet")
        register_wordpress_app()
        print("\n⏳ After registering app and adding credentials to .env, run this script again")
        return

    # Check if token exists
    oauth_token = os.getenv('WORDPRESS_OAUTH_TOKEN')

    if not oauth_token:
        print("🔄 Getting OAuth2 token...")
        oauth_token = get_oauth_token()
        if not oauth_token:
            return

    # Test page creation
    print("🧪 Testing page creation with OAuth2...")
    success = test_oauth_page_creation()

    if success:
        print("\n🎉 OAuth2 setup complete! You can now create pages via API")
    else:
        print("\n❌ OAuth2 setup failed. Check credentials and try again")

if __name__ == "__main__":
    main()