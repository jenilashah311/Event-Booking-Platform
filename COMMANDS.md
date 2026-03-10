# Event Booking Platform - Quick Start Commands

# Start the platform
docker compose up --build

# View logs
docker compose logs -f

# Run tests
docker compose exec api pytest app/tests/ -v

# Run specific test
docker compose exec api pytest app/tests/test_booking_concurrency.py -v

# Access database
docker compose exec db psql -U postgres -d eventdb

# Stop services
docker compose down

# Clean everything (including volumes)
docker compose down -v

# Run migrations
docker compose exec api alembic upgrade head

# Create new migration
docker compose exec api alembic revision --autogenerate -m "description"

# Load testing with Locust
cd backend && locust -f locustfile.py --host=http://localhost:8000

# Load testing with Python script
cd backend && python load_test.py
