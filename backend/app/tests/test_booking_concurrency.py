import asyncio
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient


def test_book_tickets_success(client, user_token, sample_event):
    """Test successful ticket booking"""
    event_id = sample_event["id"]
    
    response = client.post(
        f"/events/{event_id}/book",
        json={"quantity": 2},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["quantity"] == 2
    assert data["status"] == "confirmed"
    assert data["event_id"] == event_id


def test_book_tickets_insufficient_quantity(client, user_token, sample_event):
    """Test booking more tickets than available"""
    event_id = sample_event["id"]
    
    # Try to book more than available
    response = client.post(
        f"/events/{event_id}/book",
        json={"quantity": 150},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 409
    assert "not enough" in response.json()["detail"].lower()


def test_get_my_bookings(client, user_token, sample_event):
    """Test retrieving user's bookings"""
    event_id = sample_event["id"]
    
    # Make a booking
    client.post(
        f"/events/{event_id}/book",
        json={"quantity": 1},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    # Get bookings
    response = client.get(
        "/events/bookings/me",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["quantity"] == 1


def test_organizer_view_event_bookings(client, organizer_token, sample_event, user_token):
    """Test organizer viewing bookings for their event"""
    event_id = sample_event["id"]
    
    # User makes a booking
    client.post(
        f"/events/{event_id}/book",
        json={"quantity": 3},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    # Organizer views bookings
    response = client.get(
        f"/events/{event_id}/bookings",
        headers={"Authorization": f"Bearer {organizer_token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["quantity"] == 3


def test_user_cannot_view_event_bookings(client, user_token, sample_event):
    """Test that regular users cannot view event bookings"""
    event_id = sample_event["id"]
    
    response = client.get(
        f"/events/{event_id}/bookings",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 403


def test_concurrency_single_booking(client, organizer_token):
    """
    Test concurrency control with multiple simultaneous bookings.
    
    This is the critical test for race condition prevention.
    Creates event with 100 tickets and fires 200 parallel booking requests.
    Should result in exactly 100 successful bookings and 100 failures.
    """
    # Create event with limited tickets
    response = client.post(
        "/events",
        json={
            "title": "Concurrency Test Event",
            "description": "Testing concurrent bookings",
            "starts_at": "2026-12-31T23:59:59",
            "venue": "Test Venue",
            "total_tickets": 100
        },
        headers={"Authorization": f"Bearer {organizer_token}"}
    )
    event_id = response.json()["id"]
    
    # Create multiple users
    user_tokens = []
    for i in range(50):
        reg_response = client.post(
            "/auth/register",
            json={"email": f"concurrency_user_{i}@example.com", "password": "password123"}
        )
        assert reg_response.status_code == 201
        
        login_response = client.post(
            "/auth/login",
            json={"email": f"concurrency_user_{i}@example.com", "password": "password123"}
        )
        user_tokens.append(login_response.json()["access_token"])
    
    # Function to make a booking request
    def make_booking(token):
        try:
            response = client.post(
                f"/events/{event_id}/book",
                json={"quantity": 1},
                headers={"Authorization": f"Bearer {token}"}
            )
            return response.status_code
        except Exception as e:
            return 500
    
    # Fire concurrent requests
    results = []
    with ThreadPoolExecutor(max_workers=20) as executor:
        # Each user tries to book 4 times (50 users * 4 = 200 attempts)
        futures = []
        for token in user_tokens:
            for _ in range(4):
                futures.append(executor.submit(make_booking, token))
        
        # Collect results
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
    
    # Count successful and failed bookings
    successful = results.count(201)
    failed = results.count(409)
    
    print(f"\nConcurrency Test Results:")
    print(f"Total attempts: {len(results)}")
    print(f"Successful bookings: {successful}")
    print(f"Failed bookings (409): {failed}")
    print(f"Other errors: {len(results) - successful - failed}")
    
    # Verify the event state
    event_response = client.get(f"/events/{event_id}")
    event_data = event_response.json()
    
    print(f"Final tickets_sold: {event_data['tickets_sold']}")
    print(f"Remaining tickets: {event_data['remaining_tickets']}")
    
    # Assertions
    assert successful == 100, f"Expected exactly 100 successful bookings, got {successful}"
    assert event_data['tickets_sold'] == 100, f"Expected tickets_sold=100, got {event_data['tickets_sold']}"
    assert event_data['remaining_tickets'] == 0, f"Expected remaining_tickets=0, got {event_data['remaining_tickets']}"
    assert failed > 0, "Expected some bookings to fail due to sold out"


def test_book_nonexistent_event(client, user_token):
    """Test booking tickets for non-existent event"""
    response = client.post(
        "/events/99999/book",
        json={"quantity": 1},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 404
