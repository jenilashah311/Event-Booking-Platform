def test_create_event_as_organizer(client, organizer_token):
    """Test event creation by organizer"""
    response = client.post(
        "/events",
        json={
            "title": "Music Concert",
            "description": "A great concert",
            "starts_at": "2026-12-31T20:00:00",
            "venue": "City Hall",
            "total_tickets": 500
        },
        headers={"Authorization": f"Bearer {organizer_token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Music Concert"
    assert data["total_tickets"] == 500
    assert data["tickets_sold"] == 0
    assert data["remaining_tickets"] == 500


def test_create_event_as_user_forbidden(client, user_token):
    """Test that regular users cannot create events"""
    response = client.post(
        "/events",
        json={
            "title": "Unauthorized Event",
            "starts_at": "2026-12-31T20:00:00",
            "venue": "Test Venue",
            "total_tickets": 100
        },
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 403


def test_list_events(client, sample_event):
    """Test listing all events"""
    response = client.get("/events")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["title"] == "Test Event"


def test_get_event_details(client, sample_event):
    """Test getting event details"""
    event_id = sample_event["id"]
    response = client.get(f"/events/{event_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == event_id
    assert "remaining_tickets" in data


def test_get_nonexistent_event(client):
    """Test getting details of non-existent event"""
    response = client.get("/events/99999")
    assert response.status_code == 404
