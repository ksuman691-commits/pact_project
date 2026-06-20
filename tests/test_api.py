import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import Base, SessionLocal, engine

# Create test database tables
Base.metadata.create_all(bind=engine)

@pytest.fixture(scope="function")
def db():
    """Database fixture for tests."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client():
    """Test client fixture."""
    return TestClient(app)


class TestAuth:
    def test_register_user(self, client):
        response = client.post(
            "/api/auth/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "full_name": "Test User",
                "password": "testpassword123"
            }
        )
        assert response.status_code == 200
        assert response.json()["email"] == "test@example.com"
    
    def test_login_user(self, client, db):
        from app.services.user_service import UserService
        
        # Create user first
        UserService.create_user(
            db,
            "testuser",
            "test@example.com",
            "Test User",
            "testpassword123"
        )
        
        # Try login
        response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "testpassword123"
            }
        )
        assert response.status_code == 200
        assert "access_token" in response.json()


class TestHealth:
    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    def test_root_endpoint(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert "CirclePact API" in response.json()["message"]
