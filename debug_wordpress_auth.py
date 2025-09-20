#!/usr/bin/env python3
"""
Debug WordPress authentication and permissions
"""

import os
import sys
import requests
import base64
from dotenv import load_dotenv

load_dotenv()

def test_wordpress_auth():
    site = os.getenv('WORDPRESS_SITE')
    username = os.getenv('WORDPRESS_USERNAME')
    password = os.getenv('WORDPRESS_APP_PASSWORD')

    print(f"Site: {site}")
    print(f"Username: {username}")
    print(f"Password: {'*' * len(password) if password else 'MISSING'}")

    # Test different API endpoints
    endpoints = [
        f"https://public-api.wordpress.com/wp/v2/sites/{site}/users/me",
        f"https://public-api.wordpress.com/wp/v2/sites/{site}/pages",
        f"https://{site}/wp-json/wp/v2/users/me",
        f"https://{site}/wp-json/wp/v2/pages"
    ]

    # Create auth header
    credentials = f"{username}:{password}"
    encoded = base64.b64encode(credentials.encode()).decode()
    headers = {'Authorization': f'Basic {encoded}'}

    for endpoint in endpoints:
        print(f"\n🔍 Testing: {endpoint}")
        try:
            response = requests.get(endpoint, headers=headers)
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text[:200]}...")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    test_wordpress_auth()