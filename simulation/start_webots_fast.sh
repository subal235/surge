#!/bin/bash
set -e

echo "🚀 Starting Webots with VNC (fast mode - no installation needed)..."

echo "Starting Xvfb..."
Xvfb :99 -screen 0 1280x720x24 -ac > /tmp/xvfb.log 2>&1 &
sleep 2

echo "Starting VNC server..."
export DISPLAY=:99
x11vnc -display :99 -forever -shared -rfbport 5900 -nopw \
    -ncache 10 -ncache_cr -speeds lan -wait 10 -defer 10 \
    -progressive 32 > /tmp/x11vnc.log 2>&1 &
sleep 2

echo "Starting noVNC web interface on port 6080..."
/opt/noVNC/utils/novnc_proxy --vnc localhost:5900 --listen 6080 > /tmp/novnc.log 2>&1 &
sleep 2

echo "✅ VNC ready at http://localhost:6080/vnc.html"
echo "Starting Webots with 3D GUI..."

webots --mode=fast --stdout --stderr "$@"
