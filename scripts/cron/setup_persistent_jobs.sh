#!/bin/bash

# Enhanced setup script for macOS LaunchAgents with restart persistence
# This ensures daily Zoom extraction runs even after power outages and restarts

PROJECT_DIR="/Users/rajeshpanchanathan/Documents/genwise/projects/zoom-extraction-system"
LOG_DIR="$PROJECT_DIR/logs"
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"

echo "🚀 Setting up PERSISTENT LaunchAgents for daily Zoom extraction..."

# Ensure directories exist
mkdir -p "$LOG_DIR"
mkdir -p "$LAUNCH_AGENTS_DIR"

# Unload existing agents if they exist (cleanup)
launchctl unload "$LAUNCH_AGENTS_DIR/com.genwise.personal.zoom.extraction.plist" 2>/dev/null || true
launchctl unload "$LAUNCH_AGENTS_DIR/com.genwise.admin.zoom.extraction.plist" 2>/dev/null || true

# Create Personal Account LaunchAgent (with restart persistence)
cat > "$LAUNCH_AGENTS_DIR/com.genwise.personal.zoom.extraction.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.genwise.personal.zoom.extraction</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>$PROJECT_DIR/scripts/cron/run_personal_daily.sh</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>1</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>$LOG_DIR/personal_launchd.log</string>
    <key>StandardErrorPath</key>
    <string>$LOG_DIR/personal_launchd_error.log</string>
    <key>RunAtLoad</key>
    <false/>
    <key>KeepAlive</key>
    <false/>
    <key>LaunchOnlyOnce</key>
    <false/>
</dict>
</plist>
EOF

# Create Admin Account LaunchAgent (with restart persistence)
cat > "$LAUNCH_AGENTS_DIR/com.genwise.admin.zoom.extraction.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.genwise.admin.zoom.extraction</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>$PROJECT_DIR/scripts/cron/run_admin_daily.sh</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>3</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>$LOG_DIR/admin_launchd.log</string>
    <key>StandardErrorPath</key>
    <string>$LOG_DIR/admin_launchd_error.log</string>
    <key>RunAtLoad</key>
    <false/>
    <key>KeepAlive</key>
    <false/>
    <key>LaunchOnlyOnce</key>
    <false/>
</dict>
</plist>
EOF

# Load the LaunchAgents
echo "📥 Loading personal extraction LaunchAgent..."
launchctl load "$LAUNCH_AGENTS_DIR/com.genwise.personal.zoom.extraction.plist"

echo "📥 Loading admin extraction LaunchAgent..."
launchctl load "$LAUNCH_AGENTS_DIR/com.genwise.admin.zoom.extraction.plist"

# Enable them to persist across reboots (this is the key step)
echo "🔒 Enabling persistence across system restarts..."
launchctl enable "gui/$(id -u)/com.genwise.personal.zoom.extraction" 2>/dev/null || true
launchctl enable "gui/$(id -u)/com.genwise.admin.zoom.extraction" 2>/dev/null || true

# Verify they're loaded and will persist
echo "🔍 Verifying LaunchAgents are loaded..."
launchctl list | grep genwise

# Check if they're enabled for user domain
echo "🔍 Checking persistence settings..."
launchctl print-disabled "gui/$(id -u)" | grep genwise || echo "✅ Jobs are enabled and will persist"

echo ""
echo "✅ PERSISTENT setup complete!"
echo "🔄 These jobs will now survive:"
echo "   • System restarts"  
echo "   • Power outages"
echo "   • User logouts (with auto-login enabled)"
echo ""
echo "📅 Personal extraction: Daily at 1:00 AM IST"
echo "📅 Admin extraction: Daily at 3:00 AM IST"
echo "📝 Logs: $LOG_DIR/"
echo ""
echo "🛠️  Management commands:"
echo "   Check status: launchctl list | grep genwise"
echo "   Manual test: $PROJECT_DIR/scripts/cron/run_personal_daily.sh"
echo "   Disable: launchctl disable gui/\$(id -u)/com.genwise.personal.zoom.extraction"
echo ""
echo "⚠️  Note: For maximum reliability after power outages:"
echo "   1. Enable 'Start up automatically after power failure' in Energy Saver"
echo "   2. Set up automatic login for your user account"
echo "   3. Ensure this script is run once manually after any major system updates"