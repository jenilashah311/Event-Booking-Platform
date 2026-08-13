import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db import Base, get_db
from app.models import UserRole

# Test database - use 'db' hostname when running in Docker, 'localhost' otherwise
DB_HOST = os.getenv("DB_HOST", "db")
SQLALCHEMY_TEST_DATABASE_URL = f"postgresql://postgres:postgres@{DB_HOST}:5432/eventdb_test"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    pool_pre_ping=True,
    pool_size=30,
    max_overflow=30
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables once at module level
Base.metadata.create_all(bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test"""
    # Flush Redis before test
    from app.redis import redis_client
    try:
        redis_client.flushdb()
    except Exception:
        pass

    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        # Clean up all data after each test
        session.rollback()
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        session.commit()
        session.close()
        
        # Flush Redis after test
        try:
            redis_client.flushdb()
        except Exception:
            pass


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with test database"""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()





@pytest.fixture
def user_token(client):
    """Register a regular user and return auth token"""
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "password123", "role": "user"}
    )
    assert response.status_code == 201
    
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "password123"}
    )
    return response.json()["access_token"]


@pytest.fixture
def organizer_token(client):
    """Register an organizer and return auth token"""
    response = client.post(
        "/auth/register",
        json={"email": "organizer@example.com", "password": "password123", "role": "organizer"}
    )
    assert response.status_code == 201
    
    response = client.post(
        "/auth/login",
        json={"email": "organizer@example.com", "password": "password123"}
    )
    return response.json()["access_token"]


@pytest.fixture
def sample_event(client, organizer_token):
    """Create a sample event"""
    response = client.post(
        "/events",
        json={
            "title": "Test Event",
            "description": "A test event",
            "starts_at": "2026-12-31T23:59:59",
            "venue": "Test Venue",
            "total_tickets": 100
        },
        headers={"Authorization": f"Bearer {organizer_token}"}
    )
    assert response.status_code == 201
    return response.json()
