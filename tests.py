"""
Comprehensive test suite for Feature Flight Gateway Service.
Uses TestClient for synchronous testing of async endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from main import app, features


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_features():
    """Clear features before and after each test."""
    features.clear()
    yield
    features.clear()


# ============================================================================
# GET /api/features/{feature_name} - Get Single Feature
# ============================================================================

def test_get_feature_success(client):
    """Test retrieving an existing feature."""
    # Create a feature
    client.post("/api/features", json={"name": "auth_v2", "enabled": True})
    
    # Get the feature
    response = client.get("/api/features/auth_v2")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "auth_v2"
    assert data["enabled"] is True
    assert "created_at" in data
    assert "updated_at" in data


def test_get_feature_not_found(client):
    """Test retrieving a non-existent feature."""
    response = client.get("/api/features/nonexistent")
    assert response.status_code == 404
    data = response.json()
    assert data["error"] == "Feature not found"
    assert "nonexistent" in data["detail"]


# ============================================================================
# GET /api/features - List All Features
# ============================================================================

def test_list_features_empty(client):
    """Test listing features when none exist."""
    response = client.get("/api/features")
    assert response.status_code == 200
    data = response.json()
    assert "features" in data
    assert data["features"] == []


def test_list_features_multiple(client):
    """Test listing multiple features."""
    # Create multiple features
    client.post("/api/features", json={"name": "feature_a", "enabled": True})
    client.post("/api/features", json={"name": "feature_b", "enabled": False})
    client.post("/api/features", json={"name": "feature_c", "enabled": True})
    
    # List all
    response = client.get("/api/features")
    assert response.status_code == 200
    data = response.json()
    assert len(data["features"]) == 3
    
    names = [f["name"] for f in data["features"]]
    assert "feature_a" in names
    assert "feature_b" in names
    assert "feature_c" in names


# ============================================================================
# POST /api/features - Create Feature
# ============================================================================

def test_create_feature_success(client):
    """Test successfully creating a feature."""
    response = client.post(
        "/api/features",
        json={"name": "payment_redesign", "enabled": False}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "payment_redesign"
    assert data["enabled"] is False
    assert "created_at" in data
    assert "updated_at" in data


def test_create_feature_missing_name(client):
    """Test creating feature without name."""
    response = client.post(
        "/api/features",
        json={"enabled": True}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"] == "Validation error"
    assert "name" in data["detail"].lower()


def test_create_feature_missing_enabled(client):
    """Test creating feature without enabled."""
    response = client.post(
        "/api/features",
        json={"name": "test_flag"}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"] == "Validation error"
    assert "enabled" in data["detail"].lower()


def test_create_feature_invalid_name_uppercase(client):
    """Test creating feature with uppercase letters (invalid)."""
    response = client.post(
        "/api/features",
        json={"name": "PaymentRedesign", "enabled": True}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"] == "Validation error"
    assert "pattern" in data["detail"].lower()


def test_create_feature_invalid_name_hyphen(client):
    """Test creating feature with hyphen (invalid)."""
    response = client.post(
        "/api/features",
        json={"name": "payment-redesign", "enabled": True}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"] == "Validation error"


def test_create_feature_invalid_name_spaces(client):
    """Test creating feature with spaces (invalid)."""
    response = client.post(
        "/api/features",
        json={"name": "payment redesign", "enabled": True}
    )
    assert response.status_code == 400


def test_create_feature_invalid_name_too_long(client):
    """Test creating feature with name > 64 chars."""
    long_name = "a" * 65
    response = client.post(
        "/api/features",
        json={"name": long_name, "enabled": True}
    )
    assert response.status_code == 400


def test_create_feature_invalid_name_empty(client):
    """Test creating feature with empty name."""
    response = client.post(
        "/api/features",
        json={"name": "", "enabled": True}
    )
    assert response.status_code == 400


def test_create_feature_invalid_enabled_type(client):
    """Test creating feature with invalid enabled type."""
    response = client.post(
        "/api/features",
        json={"name": "test_flag", "enabled": "true"}
    )
    assert response.status_code == 400
    data = response.json()
    assert "boolean" in data["detail"].lower()


def test_create_feature_duplicate(client):
    """Test creating a feature that already exists."""
    # Create first
    client.post("/api/features", json={"name": "test_flag", "enabled": True})
    
    # Try to create again
    response = client.post(
        "/api/features",
        json={"name": "test_flag", "enabled": False}
    )
    assert response.status_code == 409
    data = response.json()
    assert data["error"] == "Feature already exists"
    assert "test_flag" in data["detail"]


def test_create_feature_valid_names(client):
    """Test creating features with various valid names."""
    valid_names = [
        "a",  # min length
        "auth_v2",
        "new_dashboard",
        "feature_123",
        "test_flag_with_underscores",
        "a" * 64  # max length
    ]
    
    for name in valid_names:
        response = client.post(
            "/api/features",
            json={"name": name, "enabled": True}
        )
        assert response.status_code == 201, f"Failed for name: {name}"
        assert response.json()["name"] == name


# ============================================================================
# PUT /api/features/{feature_name} - Update Feature
# ============================================================================

def test_update_feature_success(client):
    """Test successfully updating a feature."""
    # Create feature
    client.post("/api/features", json={"name": "test_flag", "enabled": True})
    
    # Update it
    response = client.put(
        "/api/features/test_flag",
        json={"enabled": False}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "test_flag"
    assert data["enabled"] is False
    
    # Verify by reading it back
    get_response = client.get("/api/features/test_flag")
    assert get_response.json()["enabled"] is False


def test_update_feature_not_found(client):
    """Test updating a non-existent feature."""
    response = client.put(
        "/api/features/nonexistent",
        json={"enabled": True}
    )
    assert response.status_code == 404
    data = response.json()
    assert data["error"] == "Feature not found"


def test_update_feature_missing_enabled(client):
    """Test updating feature without enabled field."""
    # Create feature
    client.post("/api/features", json={"name": "test_flag", "enabled": True})
    
    # Try to update without enabled
    response = client.put(
        "/api/features/test_flag",
        json={}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"] == "Validation error"


def test_update_feature_invalid_enabled_type(client):
    """Test updating feature with invalid enabled type."""
    # Create feature
    client.post("/api/features", json={"name": "test_flag", "enabled": True})
    
    # Try to update with string
    response = client.put(
        "/api/features/test_flag",
        json={"enabled": "false"}
    )
    assert response.status_code == 400


def test_update_feature_preserves_created_at(client):
    """Test that update preserves created_at."""
    # Create feature
    create_response = client.post(
        "/api/features",
        json={"name": "test_flag", "enabled": True}
    )
    created_at = create_response.json()["created_at"]
    
    # Update feature
    update_response = client.put(
        "/api/features/test_flag",
        json={"enabled": False}
    )
    assert update_response.json()["created_at"] == created_at
    assert update_response.json()["updated_at"] != created_at


# ============================================================================
# DELETE /api/features/{feature_name} - Delete Single Feature
# ============================================================================

def test_delete_feature_success(client):
    """Test successfully deleting a feature."""
    # Create feature
    client.post("/api/features", json={"name": "test_flag", "enabled": True})
    
    # Delete it
    response = client.delete("/api/features/test_flag")
    assert response.status_code == 204
    assert response.content == b""
    
    # Verify it's gone
    get_response = client.get("/api/features/test_flag")
    assert get_response.status_code == 404


def test_delete_feature_not_found(client):
    """Test deleting a non-existent feature."""
    response = client.delete("/api/features/nonexistent")
    assert response.status_code == 404
    data = response.json()
    assert data["error"] == "Feature not found"


# ============================================================================
# DELETE /api/features - Delete All Features
# ============================================================================

def test_delete_all_features_success(client):
    """Test successfully deleting all features."""
    # Create multiple features
    client.post("/api/features", json={"name": "feature_a", "enabled": True})
    client.post("/api/features", json={"name": "feature_b", "enabled": True})
    client.post("/api/features", json={"name": "feature_c", "enabled": True})
    
    # Verify they exist
    list_response = client.get("/api/features")
    assert len(list_response.json()["features"]) == 3
    
    # Delete all
    response = client.delete("/api/features")
    assert response.status_code == 204
    assert response.content == b""
    
    # Verify all are gone
    list_response = client.get("/api/features")
    assert len(list_response.json()["features"]) == 0


def test_delete_all_features_empty(client):
    """Test deleting all features when storage is empty."""
    response = client.delete("/api/features")
    assert response.status_code == 204


# ============================================================================
# Integration Tests
# ============================================================================

def test_create_read_update_delete_workflow(client):
    """Test complete CRUD workflow."""
    # Create
    create_response = client.post(
        "/api/features",
        json={"name": "integration_test", "enabled": True}
    )
    assert create_response.status_code == 201
    
    # Read
    get_response = client.get("/api/features/integration_test")
    assert get_response.status_code == 200
    assert get_response.json()["enabled"] is True
    
    # Update
    update_response = client.put(
        "/api/features/integration_test",
        json={"enabled": False}
    )
    assert update_response.status_code == 200
    assert update_response.json()["enabled"] is False
    
    # Read again to verify
    get_response = client.get("/api/features/integration_test")
    assert get_response.json()["enabled"] is False
    
    # Delete
    delete_response = client.delete("/api/features/integration_test")
    assert delete_response.status_code == 204
    
    # Verify deleted
    get_response = client.get("/api/features/integration_test")
    assert get_response.status_code == 404


def test_multiple_features_independent(client):
    """Test that multiple features are independent."""
    # Create two features
    client.post("/api/features", json={"name": "flag_a", "enabled": True})
    client.post("/api/features", json={"name": "flag_b", "enabled": False})
    
    # Update flag_a
    client.put("/api/features/flag_a", json={"enabled": False})
    
    # Verify flag_b unchanged
    flag_b = client.get("/api/features/flag_b")
    assert flag_b.json()["enabled"] is False
    
    # Delete flag_a
    client.delete("/api/features/flag_a")
    
    # Verify flag_b still exists
    flag_b = client.get("/api/features/flag_b")
    assert flag_b.status_code == 200


def test_error_response_format(client):
    """Test that all error responses have consistent format."""
    # 400 error
    resp_400 = client.post("/api/features", json={"enabled": True})
    assert resp_400.status_code == 400
    assert "error" in resp_400.json()
    assert "detail" in resp_400.json()
    
    # 404 error
    resp_404 = client.get("/api/features/nonexistent")
    assert resp_404.status_code == 404
    assert "error" in resp_404.json()
    assert "detail" in resp_404.json()
    
    # 409 error
    client.post("/api/features", json={"name": "test", "enabled": True})
    resp_409 = client.post("/api/features", json={"name": "test", "enabled": False})
    assert resp_409.status_code == 409
    assert "error" in resp_409.json()
    assert "detail" in resp_409.json()


def test_json_parsing_error(client):
    """Test handling of invalid JSON payload."""
    response = client.post(
        "/api/features",
        content="{invalid json",
        headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"] == "Validation error"
