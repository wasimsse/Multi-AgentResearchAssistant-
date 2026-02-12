#!/bin/bash
# Run both backend and frontend. Use: ./run.sh

cd "$(dirname "$0")"

echo "Starting backend on http://localhost:8001 ..."
cd backend && source .venv/bin/activate 2>/dev/null || python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -q 2>/dev/null
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001 &
BACKEND_PID=$!

cd ../frontend
echo "Starting frontend on http://localhost:3000 ..."
npm run dev &
FRONTEND_PID=$!

echo ""
echo "=========================================="
echo "  Agentic Research Assistant"
echo "=========================================="
echo "  Frontend: http://localhost:3000"
echo "  Backend:  http://localhost:8001"
echo ""
echo "  Open http://localhost:3000 in your browser"
echo "  Press Ctrl+C to stop both servers"
echo "=========================================="

wait $BACKEND_PID $FRONTEND_PID
