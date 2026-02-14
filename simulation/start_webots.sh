#!/bin/bash
set -e

echo "Installing dependencies for VNC..."
apt-get update > /dev/null 2>&1
apt-get install -y x11vnc websockify git python3-pip build-essential python3-dev > /dev/null 2>&1

# Install noVNC if not present
if [ ! -d "/opt/noVNC" ]; then
    echo "Installing noVNC..."
    git clone --quiet --depth 1 https://github.com/novnc/noVNC.git /opt/noVNC
    git clone --quiet --depth 1 https://github.com/novnc/websockify /opt/noVNC/utils/websockify
fi

echo "Starting Xvfb..."
Xvfb :99 -screen 0 1280x720x24 -ac > /tmp/xvfb.log 2>&1 &
sleep 2

echo "Starting VNC server..."
export DISPLAY=:99
# Optimized VNC: lower quality, faster compression for better performance
x11vnc -display :99 -forever -shared -rfbport 5900 -nopw \
    -ncache 10 -ncache_cr -speeds lan -wait 10 -defer 10 \
    -progressive 32 > /tmp/x11vnc.log 2>&1 &
sleep 2

echo "Starting noVNC web interface on port 6080..."
/opt/noVNC/utils/novnc_proxy --vnc localhost:5900 --listen 6080 > /tmp/novnc.log 2>&1 &
sleep 2

echo "Installing Python packages..."
python3 -m pip install -q -r /simulation/requirements.txt

echo "Starting Webots with 3D GUI..."
echo "📺 View 3D simulation at: http://localhost:6080/vnc.html"
webots --mode=fast --stdout --stderr "$@"
