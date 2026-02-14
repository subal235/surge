#!/bin/bash
# Helper script to run the robot simulation in Docker

if [ -z "$1" ]; then
    echo "Usage: ./run-robot.sh <RUN_ID> [--no-ai]"
    echo ""
    echo "Example:"
    echo "  ./run-robot.sh d18a8aa7-66e6-4d8e-bb9a-bcf6811c8edd --no-ai"
    echo "  ./run-robot.sh d18a8aa7-66e6-4d8e-bb9a-bcf6811c8edd"
    echo ""
    echo "To create a new run:"
    echo '  RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs -H "Content-Type: application/json" -d '"'"'{"robot_id": "robot_001"}'"'"' | jq -r '"'"'.id'"'"')'
    exit 1
fi

RUN_ID=$1
NO_AI=$2

echo "🤖 Starting robot simulation for run: $RUN_ID"
echo ""

# Get OpenAI key from environment or use empty
OPENAI_KEY=${OPENAI_API_KEY:-}

if [ "$NO_AI" = "--no-ai" ]; then
    echo "Mode: Rule-based (no AI)"
    docker run --rm \
      --network surge_network \
      -e BACKEND_URL=ws://surge_backend:8000 \
      -e BACKEND_API_URL=http://surge_backend:8000 \
      -v "$(pwd)/simulation:/app" \
      python:3.11-slim \
      bash -c "cd /app && pip install -q -r requirements.txt && PYTHONPATH=/app python robot/agent.py $RUN_ID --no-ai"
else
    echo "Mode: AI-powered (OpenAI)"
    if [ -z "$OPENAI_KEY" ]; then
        echo "⚠️  Warning: OPENAI_API_KEY not set. Robot will use rule-based planning."
        echo "   Set it with: export OPENAI_API_KEY=sk-your-key"
        echo ""
    fi
    docker run --rm \
      --network surge_network \
      -e BACKEND_URL=ws://surge_backend:8000 \
      -e BACKEND_API_URL=http://surge_backend:8000 \
      -e OPENAI_API_KEY="$OPENAI_KEY" \
      -v "$(pwd)/simulation:/app" \
      python:3.11-slim \
      bash -c "cd /app && pip install -q -r requirements.txt && PYTHONPATH=/app python robot/agent.py $RUN_ID"
fi
