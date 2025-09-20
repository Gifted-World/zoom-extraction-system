#!/usr/bin/env python3
"""
Publish M3 Dashboard to GitHub Pages for embedding in genwise.in
"""

import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class GitHubPagesPublisher:
    def __init__(self):
        self.repo_name = "m3-dashboard"
        self.github_username = "rajeshpanchanathan"  # Update if different
        self.dashboard_url = f"https://{self.github_username}.github.io/{self.repo_name}/"

    def setup_github_repo(self):
        """One-time setup of GitHub Pages repository"""
        repo_path = f"/tmp/{self.repo_name}"

        print("🔧 Setting up GitHub Pages repository...")

        # Create local repo
        commands = [
            f"mkdir -p {repo_path}",
            f"cd {repo_path} && git init",
            f"cd {repo_path} && git checkout -b gh-pages",
            f"cd {repo_path} && echo '# M3 Dashboard' > README.md",
            f"cd {repo_path} && git add README.md",
            f"cd {repo_path} && git commit -m 'Initial commit'",
            f"cd {repo_path} && git remote add origin https://github.com/{self.github_username}/{self.repo_name}.git",
            f"cd {repo_path} && git push -u origin gh-pages"
        ]

        for cmd in commands:
            print(f"Running: {cmd}")
            os.system(cmd)

        print(f"✅ GitHub Pages setup complete!")
        print(f"🔗 Dashboard will be available at: {self.dashboard_url}")

    def generate_and_publish_dashboard(self):
        """Generate dashboard and publish to GitHub Pages"""
        print("🔄 Generating M3 dashboard...")

        # Generate dashboard
        try:
            from create_final_m3_dashboard import FinalM3Dashboard
            dashboard = FinalM3Dashboard()
            dashboard_file = dashboard.generate_dashboard()
            print(f"✅ Dashboard generated: {dashboard_file}")
        except Exception as e:
            print(f"❌ Error generating dashboard: {e}")
            return False

        # Clone/update repo
        repo_path = f"/tmp/{self.repo_name}"
        if os.path.exists(repo_path):
            os.system(f"cd {repo_path} && git pull origin gh-pages")
        else:
            os.system(f"git clone -b gh-pages https://github.com/{self.github_username}/{self.repo_name}.git {repo_path}")

        # Copy dashboard file
        import shutil
        target_file = f"{repo_path}/index.html"
        shutil.copy2(dashboard_file, target_file)

        # Update timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')
        with open(f"{repo_path}/last_updated.txt", 'w') as f:
            f.write(f"Last updated: {timestamp}\n")
            f.write(f"Auto-generated from M3 Sep 2025 attendance data\n")

        # Commit and push
        commands = [
            f"cd {repo_path} && git add .",
            f"cd {repo_path} && git commit -m 'Auto-update M3 dashboard - {timestamp}'",
            f"cd {repo_path} && git push origin gh-pages"
        ]

        for cmd in commands:
            result = os.system(cmd)
            if result != 0:
                print(f"❌ Command failed: {cmd}")
                return False

        print(f"✅ Dashboard published successfully!")
        print(f"🔗 Live URL: {self.dashboard_url}")
        return True

    def generate_wordpress_embed_code(self):
        """Generate embed code for WordPress"""
        embed_code = f'''
<div style="width: 100%; height: 800px; border: 1px solid #ddd; border-radius: 8px;">
    <iframe
        src="{self.dashboard_url}"
        width="100%"
        height="100%"
        frameborder="0"
        style="border: none; border-radius: 8px;">
    </iframe>
</div>

<p style="text-align: center; margin-top: 10px;">
    <a href="{self.dashboard_url}" target="_blank" style="color: #0073aa; text-decoration: none;">
        📊 Open Full Dashboard in New Window
    </a>
</p>

<p style="font-size: 12px; color: #666; text-align: center;">
    Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')} |
    Auto-generated from live M3 attendance data
</p>
'''

        print("\n" + "="*60)
        print("📋 WORDPRESS EMBED CODE")
        print("="*60)
        print("Copy this code and paste it in your WordPress visual editor:")
        print("\n" + embed_code)
        print("="*60)

        # Save to file
        with open('wordpress_embed_code.txt', 'w') as f:
            f.write(embed_code)

        return embed_code

def main():
    publisher = GitHubPagesPublisher()

    # Check if repo exists
    repo_exists = os.system(f"curl -s https://api.github.com/repos/{publisher.github_username}/{publisher.repo_name} > /dev/null") == 0

    if not repo_exists:
        print("📦 GitHub repository not found. Setting up...")
        print(f"Please create repository '{publisher.repo_name}' on GitHub first:")
        print(f"https://github.com/new")
        print("Then run this script again.")
        return

    # Generate and publish
    success = publisher.generate_and_publish_dashboard()

    if success:
        publisher.generate_wordpress_embed_code()
        print(f"\n🎉 Dashboard automation complete!")
        print(f"🔗 Dashboard URL: {publisher.dashboard_url}")
        print(f"📋 WordPress embed code saved to: wordpress_embed_code.txt")
    else:
        print("❌ Publishing failed")

if __name__ == "__main__":
    main()