#!/bin/bash

echo "🔧 Fair Maps - Quick Troubleshooting Tool"
echo "========================================="

# Function to check if port is in use
check_port() {
    local port=$1
    local service=$2
    if netstat -an | grep ":$port " > /dev/null 2>&1; then
        echo "✅ Port $port ($service) is in use"
    else
        echo "❌ Port $port ($service) is not in use"
    fi
}

# Check required ports
echo ""
echo "📡 Checking Ports:"
check_port 8000 "Backend API"
check_port 3000 "Frontend Dev Server"

# Check if backend API is responding
echo ""
echo "🔍 Testing Backend API:"
if curl -s http://localhost:8000/api/disasters > /dev/null 2>&1; then
    echo "✅ Backend API is responding"
    disaster_count=$(curl -s http://localhost:8000/api/disasters | grep -o '"id":' | wc -l)
    echo "📊 Found $disaster_count disasters in database"
else
    echo "❌ Backend API is not responding"
    echo "💡 Make sure backend is running with: python main.py"
fi

# Check if frontend is accessible
echo ""
echo "🌐 Testing Frontend:"
if curl -s http://localhost:3000 > /dev/null 2>&1; then
    echo "✅ Frontend is accessible"
else
    echo "❌ Frontend is not accessible"
    echo "💡 Make sure frontend is running with: npm start"
fi

echo ""
echo "🏁 Quick Actions:"
echo "To kill processes on busy ports:"
echo "  Backend (8000): taskkill /F /PID \$(netstat -ano | findstr :8000 | awk '{print \$5}')"
echo "  Frontend (3000): taskkill /F /PID \$(netstat -ano | findstr :3000 | awk '{print \$5}')"
echo ""
echo "To restart services:"
echo "  1. Backend: cd hackathon_api && python main.py"
echo "  2. Frontend: cd frontend && npm start"
