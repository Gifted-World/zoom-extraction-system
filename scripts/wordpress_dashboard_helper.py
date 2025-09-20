#!/usr/bin/env python3
"""
WordPress Dashboard Helper - Automates dashboard generation for easy WordPress upload
Generates dashboard and provides streamlined upload process using .env credentials
"""

import os
import sys
import json
import shutil
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class WordPressDashboardHelper:
    def __init__(self):
        self.site = os.getenv('WORDPRESS_SITE', 'genwise.in')
        self.username = os.getenv('WORDPRESS_USERNAME')

        print(f"🔧 WordPress Site: {self.site}")
        print(f"👤 WordPress User: {self.username}")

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

    def prepare_for_upload(self, dashboard_file):
        """Prepare dashboard for easy WordPress upload."""

        # Read the dashboard content
        with open(dashboard_file, 'r', encoding='utf-8') as f:
            content = f.read()

        file_size = os.path.getsize(dashboard_file)
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Create a cleaned filename for WordPress upload
        upload_filename = f"wordpress_m3_dashboard_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        upload_path = f"scripts/dashboard/{upload_filename}"

        # Copy the file with WordPress-ready name
        shutil.copy2(dashboard_file, upload_path)

        # Create upload instructions
        instructions = f"""
🚀 WORDPRESS DASHBOARD UPLOAD - AUTOMATED INSTRUCTIONS
{'='*70}

📊 Dashboard Details:
  File: {upload_filename}
  Size: {file_size:,} bytes
  Generated: {timestamp}
  Site: https://{self.site}
  Username: {self.username}

📋 QUICK UPLOAD STEPS:
{'='*70}

1. 📂 Open file: {upload_path}
2. 🔗 Go to: https://{self.site}/wp-admin
3. 📄 Pages → Add New (or find existing "M3 Sep 2025 Attendance Dashboard")
4. ✏️  Switch to HTML/Code editor (NOT visual editor)
5. 📋 Copy ALL content from the file and paste it
6. 📝 Title: "M3 Sep 2025 Attendance Dashboard"
7. 🔗 Slug: "m3-dashboard"
8. 🚀 Publish
9. 🌐 Access at: https://{self.site}/m3-dashboard

💡 AUTOMATION FEATURES:
{'='*70}
- Dashboard auto-generated with latest data
- File pre-named for easy identification
- Ready-to-paste HTML content
- Responsive design with filters
- CSV export functionality included

🔄 TO AUTOMATE DAILY:
{'='*70}
Add to your daily extraction workflow:
  python scripts/wordpress_dashboard_helper.py

Or use: just update-wordpress-ready

✅ READY FOR UPLOAD!
{'='*70}
"""

        # Save instructions to file
        instructions_file = "wordpress_upload_instructions.txt"
        with open(instructions_file, 'w') as f:
            f.write(instructions)

        # Save metadata
        metadata = {
            'timestamp': timestamp,
            'file_size': file_size,
            'upload_file': upload_path,
            'dashboard_file': dashboard_file,
            'site': self.site,
            'username': self.username,
            'target_url': f"https://{self.site}/m3-dashboard"
        }

        with open('wordpress_dashboard_metadata.json', 'w') as f:
            json.dump(metadata, f, indent=2)

        return upload_path, instructions_file, metadata

    def auto_open_files(self, upload_path, instructions_file):
        """Open relevant files for quick access."""
        try:
            # Open the dashboard for verification
            print("🔍 Opening dashboard for verification...")
            os.system(f"open {upload_path}")

            # Open instructions
            print("📋 Opening upload instructions...")
            os.system(f"open {instructions_file}")

            # Open WordPress admin (optional)
            wp_admin_url = f"https://{self.site}/wp-admin"
            print(f"🌐 WordPress admin: {wp_admin_url}")

        except Exception as e:
            print(f"⚠️ Could not auto-open files: {e}")

    def run_automation(self):
        """Main automation workflow."""
        print("🚀 WordPress Dashboard Helper - Automation Starting")
        print("="*60)

        # Step 1: Generate dashboard
        dashboard_file = self.generate_dashboard()
        if not dashboard_file:
            print("❌ Failed to generate dashboard")
            return False

        # Step 2: Prepare for upload
        upload_path, instructions_file, metadata = self.prepare_for_upload(dashboard_file)

        # Step 3: Display summary
        print(f"\n✅ WORDPRESS UPLOAD READY!")
        print(f"📁 Upload file: {upload_path}")
        print(f"📋 Instructions: {instructions_file}")
        print(f"🌐 Target URL: {metadata['target_url']}")

        # Step 4: Auto-open files
        self.auto_open_files(upload_path, instructions_file)

        print(f"\n🎉 Automation complete! Dashboard ready for WordPress upload.")
        return True

def main():
    """Main execution."""
    try:
        helper = WordPressDashboardHelper()
        success = helper.run_automation()

        if success:
            print("\n✅ WordPress helper completed successfully!")
            sys.exit(0)
        else:
            print("\n❌ WordPress helper failed!")
            sys.exit(1)

    except Exception as e:
        print(f"💥 Critical error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()