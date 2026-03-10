"""
Complete end-to-end workflow test covering all major features.
"""
import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta


def test_complete_user_workflow(client: TestClient):
    """Test complete workflow: register users, create event, book tickets, view bookings."""
    
    # 1. Register an organizer
    organizer_data = {
        "email": "organizer@workflow.com",
        "password": "secure123",
        "role": "organizer"
    }
    response = client.post("/auth/register", json=organizer_data)
    assert response.status_code == 201
    
    # 2. Login as organizer
    response = client.post("/auth/login", json={
        "email": organizer_data["email"],
        "password": organizer_data["password"]
    })
    assert response.status_code == 200
    organizer_token = response.json()["access_token"]
    
    # 3. Create an event
    event_data = {
        "title": "Tech Conference 2026",
        "description": "Annual technology conference with industry leaders",
        "starts_at": (datetime.now() + timedelta(days=30)).isoformat(),
        "venue": "Convention Center, San Francisco",
        "total_tickets": 50
    }
    response = client.post(
        "/events",
        json=event_data,
        headers={"Authorization": f"Bearer {organizer_token}"}
    )
    assert response.status_code == 201
    event = response.json()
    event_id = event["id"]
    assert event["title"] == event_data["title"]
    assert event["total_tickets"] == 50
    assert event["remaining_tickets"] == 50
    
    # 4. List all events (public endpoint)
    response = client.get("/events")
    assert response.status_code == 200
    events = response.json()
    assert len(events) >= 1
    assert any(e["id"] == event_id for e in events)
    
    # 5. Get event details
    response = client.get(f"/events/{event_id}")
    assert response.status_code == 200
    event_detail = response.json()
    assert event_detail["id"] == event_id
    assert event_detail["remaining_tickets"] == 50
    
    # 6. Register users
    users = []
    for i in range(3):
        user_data = {
            "email": f"user{i}@workflow.com",
            "password": "userpass123",
            "role": "user"
        }
        response = client.post("/auth/register", json=user_data)
        assert response.status_code == 201
        
        # Login user
        response = client.post("/auth/login", json={
            "email": user_data["email"],
            "password": user_data["password"]
        })
        assert response.status_code == 200
        users.append(response.json()["access_token"])
    
    # 7. Users book tickets
    bookings = []
    quantities = [5, 10, 3]
    for i, token in enumerate(users):
        response = client.post(
            f"/events/{event_id}/book",
            json={"quantity": quantities[i]},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 201
        booking = response.json()
        assert booking["quantity"] == quantities[i]
        assert booking["status"] == "confirmed"
        bookings.append(booking)
    
    # 8. Verify event tickets are updated
    response = client.get(f"/events/{event_id}")
    assert response.status_code == 200
    event_updated = response.json()
    expected_sold = sum(quantities)
    assert event_updated["tickets_sold"] == expected_sold
    assert event_updated["remaining_tickets"] == 50 - expected_sold
    
    # 9. User views their bookings
    response = client.get(
        "/events/bookings/me",
        headers={"Authorization": f"Bearer {users[0]}"}
    )
    assert response.status_code == 200
    user_bookings = response.json()
    assert len(user_bookings) == 1
    assert user_bookings[0]["quantity"] == quantities[0]
    assert user_bookings[0]["event"]["title"] == event_data["title"]
    
    # 10. Organizer views all event bookings
    response = client.get(
        f"/events/{event_id}/bookings",
        headers={"Authorization": f"Bearer {organizer_token}"}
    )
    assert response.status_code == 200
    event_bookings = response.json()
    assert len(event_bookings) == 3
    total_booked = sum(b["quantity"] for b in event_bookings)
    assert total_booked == expected_sold
    
    # 11. Try to overbook (should fail)
    response = client.post(
        f"/events/{event_id}/book",
        json={"quantity": 100},  # More than remaining
        headers={"Authorization": f"Bearer {users[1]}"}
    )
    assert response.status_code == 409
    assert "not enough tickets" in response.json()["detail"].lower()
    
    # 12. Regular user cannot view event bookings
    response = client.get(
        f"/events/{event_id}/bookings",
        headers={"Authorization": f"Bearer {users[0]}"}
    )
    assert response.status_code == 403


def test_authentication_and_authorization(client: TestClient):
    """Test authentication and authorization rules."""
    
    # 1. Cannot access protected endpoints without auth
    response = client.get("/auth/me")
    assert response.status_code == 403
    
    # 2. Register and login user
    user_data = {
        "email": "testuser@auth.com",
        "password": "pass123",
        "role": "user"
    }
    client.post("/auth/register", json=user_data)
    response = client.post("/auth/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    assert response.status_code == 200
    assert response.status_code == 200
    user_token = response.json()["access_token"]
    
    # 3. Can access /auth/me with valid token
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {user_token}"})
    assert response.status_code == 200
    user_info = response.json()
    assert user_info["email"] == user_data["email"]
    assert user_info["role"] == "user"
    
    # 4. User cannot create events
    event_data = {
        "title": "Test Event",
        "description": "Should fail",
        "starts_at": datetime.now().isoformat(),
        "venue": "Test Venue",
        "total_tickets": 10
    }
    response = client.post(
        "/events",
        json=event_data,
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 403
    
    # 5. Register organizer
    org_data = {
        "email": "organizer@auth.com",
        "password": "pass123",
        "role": "organizer"
    }
    client.post("/auth/register", json=org_data)
    response = client.post("/auth/login", json={
        "email": org_data["email"],
        "password": org_data["password"]
    })
    assert response.status_code == 200
    org_token = response.json()["access_token"]
    
    # 6. Organizer can create events
    response = client.post(
        "/events",
        json=event_data,
        headers={"Authorization": f"Bearer {org_token}"}
    )
    assert response.status_code == 201


def test_edge_cases(client: TestClient):
    """Test various edge cases and error conditions."""
    
    # Setup: Create organizer and event
    org_data = {"email": "org@edge.com", "password": "password123", "role": "organizer"}
    client.post("/auth/register", json=org_data)
    response = client.post("/auth/login", json={"email": org_data["email"], "password": org_data["password"]})
    assert response.status_code == 200
    org_token = response.json()["access_token"]
    
    event_data = {
        "title": "Edge Case Event",
        "description": "Testing edge cases",
        "starts_at": datetime.now().isoformat(),
        "venue": "Test Venue",
        "total_tickets": 5
    }
    response = client.post("/events", json=event_data, headers={"Authorization": f"Bearer {org_token}"})
    event_id = response.json()["id"]
    
    # Setup: Create user
    user_data = {"email": "user@edge.com", "password": "password123", "role": "user"}
    client.post("/auth/register", json=user_data)
    response = client.post("/auth/login", json={"email": user_data["email"], "password": user_data["password"]})
    assert response.status_code == 200
    user_token = response.json()["access_token"]
    
    # 1. Book zero tickets (should fail)
    response = client.post(
        f"/events/{event_id}/book",
        json={"quantity": 0},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 422
    
    # 2. Book negative tickets (should fail)
    response = client.post(
        f"/events/{event_id}/book",
        json={"quantity": -5},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 422
    
    # 3. Get non-existent event
    response = client.get("/events/99999")
    assert response.status_code == 404
    
    # 4. Book tickets for non-existent event
    response = client.post(
        "/events/99999/book",
        json={"quantity": 1},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 404
    
    # 5. Duplicate email registration
    response = client.post("/auth/register", json=org_data)
    assert response.status_code == 400
    
    # 6. Invalid login credentials
    response = client.post("/auth/login", json={"email": "org@edge.com", "password": "wrongpass"})
    assert response.status_code == 401
    
    # 7. Book all remaining tickets successfully
    response = client.post(
        f"/events/{event_id}/book",
        json={"quantity": 5},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 201
    
    # 8. Try to book when sold out
    response = client.post(
        f"/events/{event_id}/book",
        json={"quantity": 1},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 409
