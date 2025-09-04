#!/bin/bash

# Setup script for auto-recovery monitoring LaunchAgent
# This creates a LaunchAgent that monitors for system updates and automatically restores the extraction jobs

PROJECT_DIR="/Users/rajeshpanchanathan/Documents/genwise/projects/zoom-extraction-system"
LOG_DIR="$PROJECT_DIR/logs"
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"

echo "🔧 Setting up auto-recovery monitor for system updates..."

# Ensure directories exist
mkdir -p "$LOG_DIR"
mkdir -p "$LAUNCH_AGENTS_DIR"

# Unload existing recovery agent if it exists
launchctl unload "$LAUNCH_AGENTS_DIR/com.genwise.zoom.autorecovery.plist" 2>/dev/null || true

# Create Auto-Recovery Monitor LaunchAgent
cat > "$LAUNCH_AGENTS_DIR/com.genwise.zoom.autorecovery.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.genwise.zoom.autorecovery</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>$PROJECT_DIR/scripts/cron/auto_recovery_monitor.sh</string>
    </array>
    <key>StartInterval</key>
    <integer>3600</integer>
    <key>RunAtLoad</key>
    <true/>
    <key>StandardOutPath</key>
    <string>$LOG_DIR/auto_recovery_launchd.log</string>
    <key>StandardErrorPath</key>
    <string>$LOG_DIR/auto_recovery_launchd_error.log</string>
    <key>KeepAlive</key>
    <false/>
    <key>LaunchOnlyOnce</key>
    <false/>
</dict>
</plist>
EOF

# Load the Auto-Recovery LaunchAgent
echo "📥 Loading auto-recovery monitor LaunchAgent..."
launchctl load "$LAUNCH_AGENTS_DIR/com.genwise.zoom.autorecovery.plist"

# Enable it to persist across reboots
echo "🔒 Enabling auto-recovery persistence across system restarts..."
launchctl enable "gui/$(id -u)/com.genwise.zoom.autorecovery" 2>/dev/null || true

# Verify it's loaded
echo "🔍 Verifying auto-recovery monitor is loaded..."
launchctl list | grep autorecovery

# Run it once immediately to establish baseline
echo "🏃 Running initial auto-recovery check..."
"$PROJECT_DIR/scripts/cron/auto_recovery_monitor.sh"

echo ""
echo "✅ AUTO-RECOVERY MONITOR setup complete!"
echo "🔄 This monitor will:"
echo "   • Check every hour for system updates"
echo "   • Automatically restore LaunchAgents after macOS updates"
echo "   • Send email notifications (if configured)"
echo "   • Run immediately after system restart"
echo ""
echo "📅 Monitor runs: Every hour + at system startup"
echo "📝 Logs: $LOG_DIR/auto_recovery*.log"
echo ""
echo "🛠️  Management commands:"
echo "   Check status: launchctl list | grep autorecovery" 
echo "   Manual run: $PROJECT_DIR/scripts/cron/auto_recovery_monitor.sh"
echo "   Disable: launchctl disable gui/\$(id -u)/com.genwise.zoom.autorecovery"
echo ""
echo "💡 Pro tip: This monitor also detects if extraction jobs break for any reason"
echo "    and automatically fixes them, providing true \"set it and forget it\" reliability!"