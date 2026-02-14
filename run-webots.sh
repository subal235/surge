#!/bin/bash
# Helper script to run Webots simulation with Surge backend

if [ -z "$1" ]; then
    echo "Usage: ./run-webots.sh <RUN_ID>"
    echo ""
    echo "First, create a run:"
    echo '  RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs -H "Content-Type: application/json" -d '"'"'{"robot_id": "robot_001"}'"'"' | jq -r '"'"'.id'"'"')'
    echo ""
    echo "Then run Webots:"
    echo "  ./run-webots.sh \$RUN_ID"
    exit 1
fi

RUN_ID=$1

echo "🤖 Starting Webots with Surge backend"
echo "Run ID: $RUN_ID"
echo ""

# Set environment variables
export RUN_ID=$RUN_ID
export BACKEND_URL="ws://localhost:8000"
export ROBOT_ID="robot_001"

# Open Webots with the world file
WORLD_FILE="$(pwd)/simulation/webots_world/worlds/warehouse.wbt"

echo "Opening Webots..."
echo "World: $WORLD_FILE"
echo ""
echo "After Webots opens:"
echo "1. The world should load automatically"
echo "2. Click the ▶️  (Play) button to start"
echo "3. Robot will connect to backend and start moving"
echo "4. Open dashboard: http://localhost:3000"
echo ""

# Launch Webots. Use the bundled binary so environment variables are passed through.
WEBOTS_BIN="/Applications/Webots.app/Contents/MacOS/webots"
if [ -x "$WEBOTS_BIN" ]; then
    echo "Launching Webots via binary: $WEBOTS_BIN"
    "$WEBOTS_BIN" --stdout "$WORLD_FILE" &
else
    # Fallback to 'open' (note: open does NOT pass environment variables to the app on macOS)
    if [ -d "/Applications/Webots.app" ]; then
        echo "WARNING: Webots binary not found. Falling back to 'open -a' (env vars may not be passed)."
        open -a Webots "$WORLD_FILE"
    else
        echo "❌ Webots not found at /Applications/Webots.app"
        echo "Please install Webots from: https://cyberbotics.com/#download"
        exit 1
    fi
fi

echo "✅ Webots launched!"
echo ""
echo "Environment variables set:"
echo "  RUN_ID=$RUN_ID"
echo "  BACKEND_URL=$BACKEND_URL"
echo "  ROBOT_ID=$ROBOT_ID"
