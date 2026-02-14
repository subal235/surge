#!/bin/bash
set -e

echo "Starting VNC-enabled Webots for 3D browser viewing..."

# Start Xvfb virtual display
echo "Starting Xvfb..."
Xvfb :99 -screen 0 1920x1080x24 -ac > /tmp/xvfb.log 2>&1 &
export DISPLAY=:99
sleep 3

# Start x11vnc server
echo "Starting VNC server on port 5900..."
x11vnc -display :99 -forever -shared -rfbport 5900 -nopw > /tmp/x11vnc.log 2>&1 &
sleep 2

# Start noVNC websockify
echo "Starting noVNC on port 6080..."
/opt/noVNC/utils/novnc_proxy --vnc localhost:5900 --listen 6080 > /tmp/novnc.log 2>&1 &
sleep 2

# Install Python dependencies
echo "Installing Python packages..."
if [ -f /simulation/requirements.txt ]; then
    python3 -m pip install -q -r /simulation/requirements.txt
fi

# Start Webots (WITHOUT --batch to show GUI)
echo "Starting Webots with GUI..."
echo "Access 3D view at: http://localhost:6080/vnc.html"

webots --mode=fast --stdout --stderr "$@"
