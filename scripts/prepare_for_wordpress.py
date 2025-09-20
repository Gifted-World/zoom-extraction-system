#!/usr/bin/env python3
"""
Prepare M3 Dashboard for WordPress manual upload
"""

import os
import sys
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def prepare_dashboard_for_wordpress():
    """Generate dashboard and provide upload instructions."""

    print("🔄 Generating latest M3 dashboard...")
    from create_final_m3_dashboard import FinalM3Dashboard
    dashboard = FinalM3Dashboard()
    dashboard_file = dashboard.generate_dashboard()

    print(f"\n✅ Dashboard generated: {dashboard_file}")
    print(f"📅 Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Read file size
    file_size = os.path.getsize(dashboard_file)
    print(f"📊 File size: {file_size:,} bytes")

    print("\n" + "="*60)
    print("📋 WORDPRESS UPLOAD INSTRUCTIONS")
    print("="*60)
    print("1. Open the generated file in your browser to verify it works")
    print("2. Copy ALL content from the HTML file")
    print("3. Go to: genwise.in/wp-admin")
    print("4. Pages → Add New (or edit existing M3 Dashboard page)")
    print("5. Switch to HTML/Code editor")
    print("6. Paste the HTML content")
    print("7. Title: 'M3 Sep 2025 Attendance Dashboard'")
    print("8. Slug: 'm3-dashboard'")
    print("9. Publish")
    print("10. Access at: https://genwise.in/m3-dashboard")
    print("="*60)

    # Also open the file for quick verification
    print("\n🔍 Opening dashboard for verification...")
    os.system(f"open {dashboard_file}")

    return dashboard_file

if __name__ == "__main__":
    prepare_dashboard_for_wordpress()