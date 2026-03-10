#!/bin/bash

# Event Booking Platform - Setup Script

echo "🚀 Event Booking Platform - Quick Setup"
echo "========================================"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f backend/.env ]; then
    echo "📝 Creating .env file..."
    cp backend/.env.example backend/.env
    echo "✅ Created backend/.env"
else
    echo "✅ backend/.env already exists"
fi

# Build and start containers
echo ""
echo "🏗️  Building Docker containers..."
docker compose build

echo ""
echo "🚀 Starting services..."
docker compose up -d

echo ""
echo "⏳ Waiting for database to be ready..."
sleep 5

# Check if services are running
if docker compose ps | grep -q "Up"; then
    echo "✅ Services are running!"
    echo ""
    echo "📍 API is available at: http://localhost:8000"
    echo "📍 API Documentation: http://localhost:8000/docs"
    echo "📍 Database: localhost:5432"
    echo ""
    echo "🧪 To run tests:"
    echo "   docker compose exec api pytest app/tests/ -v"
    echo ""
    echo "📊 To run load tests:"
    echo "   cd backend && locust -f locustfile.py --host=http://localhost:8000"
    echo ""
    echo "📋 To view logs:"
    echo "   docker compose logs -f"
    echo ""
    echo "🛑 To stop services:"
    echo "   docker compose down"
else
    echo "❌ Failed to start services. Check logs with: docker compose logs"
    exit 1
fi
