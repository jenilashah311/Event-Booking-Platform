def test_register_user(client):
    """Test user registration"""
    response = client.post(
        "/auth/register",
        json={"email": "newuser@example.com", "password": "password123", "role": "user"}
    )
    if response.status_code != 201:
        print(f"Error response: {response.json()}")
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["role"] == "user"
    assert "id" in data


def test_register_organizer(client):
    """Test organizer registration"""
    response = client.post(
        "/auth/register",
        json={"email": "organizer@example.com", "password": "password123", "role": "organizer"}
    )
    if response.status_code != 201:
        print(f"Error response: {response.json()}")
    assert response.status_code == 201
    data = response.json()
    assert data["role"] == "organizer"


def test_register_duplicate_email(client):
    """Test registration with duplicate email"""
    client.post(
        "/auth/register",
        json={"email": "duplicate@example.com", "password": "password123"}
    )
    
    response = client.post(
        "/auth/register",
        json={"email": "duplicate@example.com", "password": "password123"}
    )
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"].lower()


def test_login_success(client):
    """Test successful login"""
    # Register
    client.post(
        "/auth/register",
        json={"email": "logintest@example.com", "password": "password123"}
    )
    
    # Login
    response = client.post(
        "/auth/login",
        json={"email": "logintest@example.com", "password": "password123"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_invalid_credentials(client):
    """Test login with invalid credentials"""
    response = client.post(
        "/auth/login",
        json={"email": "nonexistent@example.com", "password": "wrongpassword"}
    )
    assert response.status_code == 401


def test_get_current_user(client, user_token):
    """Test getting current user profile"""
    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "user@example.com"


def test_unauthorized_access(client):
    """Test accessing protected endpoint without token"""
    response = client.get("/auth/me")
    assert response.status_code == 403
