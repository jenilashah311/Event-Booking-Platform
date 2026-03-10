# Event Booking Platform - API Quick Reference

## Base URL
```
http://localhost:8000
```

## Authentication Endpoints

### Register User
```bash
POST /auth/register
{
  "email": "user@example.com",
  "password": "password123",
  "role": "user"  # or "organizer"
}
# Response: 201 Created
```

### Login
```bash
POST /auth/login
{
  "email": "user@example.com",
  "password": "password123"
}
# Response: {"access_token": "eyJ...", "token_type": "bearer"}
```

### Get Profile
```bash
GET /auth/me
Authorization: Bearer <token>
# Response: User profile object
```

## Event Endpoints

### Create Event (Organizer Only)
```bash
POST /events
Authorization: Bearer <organizer_token>
{
  "title": "Concert",
  "description": "Amazing show",
  "starts_at": "2026-12-31T20:00:00",
  "venue": "City Hall",
  "total_tickets": 500
}
# Response: 201 Created
```

### List Events
```bash
GET /events?skip=0&limit=100
# Response: Array of events
```

### Get Event Details
```bash
GET /events/{event_id}
# Response: Event object with remaining_tickets
```

## Booking Endpoints

### Book Tickets
```bash
POST /events/{event_id}/book
Authorization: Bearer <token>
{
  "quantity": 2
}
# Response: 201 Created (success)
# Response: 409 Conflict (sold out)
```

### Get My Bookings
```bash
GET /events/bookings/me
Authorization: Bearer <token>
# Response: Array of user's bookings
```

### Get Event Bookings (Organizer Only)
```bash
GET /events/{event_id}/bookings
Authorization: Bearer <organizer_token>
# Response: Array of all bookings for the event
```

## Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 409 | Conflict (e.g., sold out) |
| 500 | Internal Server Error |

## cURL Examples

### Complete Workflow
```bash
# 1. Register as organizer
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"organizer@test.com","password":"pass123","role":"organizer"}'

# 2. Login as organizer
ORG_TOKEN=$(curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"organizer@test.com","password":"pass123"}' \
  | jq -r '.access_token')

# 3. Create event
EVENT_ID=$(curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ORG_TOKEN" \
  -d '{"title":"Test Event","starts_at":"2026-12-31T20:00:00","venue":"Hall","total_tickets":100}' \
  | jq -r '.id')

# 4. Register as user
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@test.com","password":"pass123","role":"user"}'

# 5. Login as user
USER_TOKEN=$(curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@test.com","password":"pass123"}' \
  | jq -r '.access_token')

# 6. Book tickets
curl -X POST http://localhost:8000/events/$EVENT_ID/book \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $USER_TOKEN" \
  -d '{"quantity":2}'

# 7. View my bookings
curl http://localhost:8000/events/bookings/me \
  -H "Authorization: Bearer $USER_TOKEN"

# 8. View event details
curl http://localhost:8000/events/$EVENT_ID
```

## Python Examples

### Using requests
```python
import requests

BASE_URL = "http://localhost:8000"

# Register and login
response = requests.post(f"{BASE_URL}/auth/register", json={
    "email": "test@example.com",
    "password": "password123",
    "role": "user"
})

response = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "test@example.com",
    "password": "password123"
})
token = response.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# List events
events = requests.get(f"{BASE_URL}/events").json()

# Book ticket
booking = requests.post(
    f"{BASE_URL}/events/1/book",
    json={"quantity": 1},
    headers=headers
).json()
```

### Using httpx (async)
```python
import httpx
import asyncio

async def book_ticket():
    async with httpx.AsyncClient() as client:
        # Login
        response = await client.post(
            "http://localhost:8000/auth/login",
            json={"email": "user@example.com", "password": "password123"}
        )
        token = response.json()["access_token"]
        
        # Book
        response = await client.post(
            "http://localhost:8000/events/1/book",
            json={"quantity": 2},
            headers={"Authorization": f"Bearer {token}"}
        )
        return response.json()

asyncio.run(book_ticket())
```

## JavaScript/Fetch Examples

```javascript
// Register
const register = await fetch('http://localhost:8000/auth/register', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'user@example.com',
    password: 'password123',
    role: 'user'
  })
});

// Login
const loginRes = await fetch('http://localhost:8000/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'user@example.com',
    password: 'password123'
  })
});
const { access_token } = await loginRes.json();

// Book ticket
const booking = await fetch('http://localhost:8000/events/1/book', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${access_token}`
  },
  body: JSON.stringify({ quantity: 2 })
});
const bookingData = await booking.json();
```
