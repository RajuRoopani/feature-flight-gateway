"""
Comprehensive test suite for Feature Flight Gateway Service API.
Tests all CRUD operations and error cases using FastAPI TestClient.
"""

import pytest
from fastapi.testclient import TestClient
from main import app, features


@pytest.fixture
def client() -> TestClient:
    """Create a test client for the Feature Flight Gateway API."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_features():
    """Clear features storage before and after each test to ensure isolation."""
    features.clear()
    yield
    features.clear()


# ============================================================================
# AC1: GET /api/features - List All Features
# ============================================================================

class TestListAllFeatures:
    """Test suite for GET /api/features endpoint (AC1)."""

    def test_returns_empty_list_initially(self, client: TestClient):
        """AC1: GET /api/features returns empty list when no flags exist."""
        response = client.get("/api/features")
        assert response.status_code == 200
        data = response.json()
        assert "features" in data
        assert data["features"] == []

    def test_returns_multiple_features(self, client: TestClient):
        """AC1: GET /api/features returns all created features."""
        # Create three features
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
# AC2: GET /api/features/{feature_name} - Get Single Feature
# ============================================================================

class TestGetSingleFeature:
    """Test suite for GET /api/features/{feature_name} endpoint (AC2)."""

    def test_returns_feature_object_with_correct_fields(self, client: TestClient):
        """AC2: GET /api/features/{id} returns feature with name, enabled, created_at, updated_at."""
        # Create a feature
        client.post("/api/features", json={"name": "auth_v2", "enabled": True})

        # Retrieve it
        response = client.get("/api/features/auth_v2")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "auth_v2"
        assert data["enabled"] is True
        assert "created_at" in data
        assert "updated_at" in data
        # Verify timestamp format is ISO 8601
        assert "T" in data["created_at"]
        assert "Z" in data["created_at"]

    def test_returns_404_for_missing_feature(self, client: TestClient):
        """AC2: GET /api/features/{id} returns 404 if missing."""
        response = client.get("/api/features/nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "Feature not found"
        assert "nonexistent" in data["detail"]


# ============================================================================
# AC3: POST /api/features - Create Feature
# ============================================================================

class TestCreateFeature:
    """Test suite for POST /api/features endpoint (AC3)."""

    def test_creates_flag_and_returns_201_with_id(self, client: TestClient):
        """AC3: POST /api/features creates a flag, returns 201 with id (name)."""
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

    def test_validates_missing_name(self, client: TestClient):
        """AC3: POST validation - missing name returns 400."""
        response = client.post("/api/features", json={"enabled": True})
        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "Validation error"
        assert "name" in data["detail"].lower()

    def test_validates_missing_enabled(self, client: TestClient):
        """AC3: POST validation - missing enabled returns 400."""
        response = client.post("/api/features", json={"name": "test_flag"})
        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "Validation error"
        assert "enabled" in data["detail"].lower()

    def test_validates_name_is_string(self, client: TestClient):
        """AC3: POST validation - non-string name returns 400."""
        response = client.post(
            "/api/features",
            json={"name": 123, "enabled": True}
        )
        assert response.status_code == 400
        assert "string" in response.json()["detail"].lower()

    def test_validates_enabled_is_boolean(self, client: TestClient):
        """AC3: POST validation - non-boolean enabled returns 400."""
        response = client.post(
            "/api/features",
            json={"name": "test_flag", "enabled": "true"}
        )
        assert response.status_code == 400
        assert "boolean" in response.json()["detail"].lower()

    def test_validates_name_format(self, client: TestClient):
        """AC3: POST validation - invalid name format returns 400."""
        invalid_names = [
            "PaymentRedesign",      # uppercase
            "payment-redesign",     # hyphen
            "payment redesign",     # space
            "payment@redesign",     # special char
            "",                     # empty
            "a" * 65,              # too long
        ]

        for invalid_name in invalid_names:
            response = client.post(
                "/api/features",
                json={"name": invalid_name, "enabled": True}
            )
            assert response.status_code == 400, f"Failed for name: {invalid_name}"
            assert "pattern" in response.json()["detail"].lower() or \
                   "character" in response.json()["detail"].lower()

    def test_accepts_valid_names(self, client: TestClient):
        """AC3: POST validation - accepts all valid name formats."""
        valid_names = [
            "a",                    # min length
            "auth_v2",
            "new_dashboard",
            "feature_123",
            "test_flag_with_underscores",
            "a" * 64,              # max length
        ]

        for valid_name in valid_names:
            response = client.post(
                "/api/features",
                json={"name": valid_name, "enabled": True}
            )
            assert response.status_code == 201, f"Failed for name: {valid_name}"
            assert response.json()["name"] == valid_name

    def test_rejects_duplicate_feature(self, client: TestClient):
        """AC3: POST validation - duplicate name returns 409."""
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


# ============================================================================
# AC4: PUT /api/features/{feature_name} - Update Feature
# ============================================================================

class TestUpdateFeature:
    """Test suite for PUT /api/features/{feature_name} endpoint (AC4)."""

    def test_updates_enabled_status_returns_200(self, client: TestClient):
        """AC4: PUT /api/features/{id} updates enabled status or returns 404."""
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

    def test_returns_404_for_missing_feature(self, client: TestClient):
        """AC4: PUT /api/features/{id} returns 404 if missing."""
        response = client.put(
            "/api/features/nonexistent",
            json={"enabled": True}
        )
        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "Feature not found"

    def test_validates_missing_enabled_field(self, client: TestClient):
        """AC4: PUT validation - missing enabled returns 400."""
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
        assert "enabled" in data["detail"].lower()

    def test_validates_enabled_is_boolean(self, client: TestClient):
        """AC4: PUT validation - non-boolean enabled returns 400."""
        # Create feature
        client.post("/api/features", json={"name": "test_flag", "enabled": True})

        # Try to update with string
        response = client.put(
            "/api/features/test_flag",
            json={"enabled": "false"}
        )
        assert response.status_code == 400
        assert "boolean" in response.json()["detail"].lower()

    def test_preserves_created_at_on_update(self, client: TestClient):
        """AC4: PUT preserves created_at, only updates updated_at."""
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
        # updated_at should change
        assert update_response.json()["updated_at"] != created_at


# ============================================================================
# AC5: DELETE /api/features/{feature_name} - Delete Feature (Optional)
# ============================================================================

class TestDeleteFeature:
    """Test suite for DELETE /api/features/{feature_name} endpoint (AC5)."""

    def test_deletes_feature_returns_204(self, client: TestClient):
        """AC5: DELETE /api/features/{id} removes flag."""
        # Create feature
        client.post("/api/features", json={"name": "test_flag", "enabled": True})

        # Delete it
        response = client.delete("/api/features/test_flag")
        assert response.status_code == 204
        assert response.content == b""

        # Verify it's gone
        get_response = client.get("/api/features/test_flag")
        assert get_response.status_code == 404

    def test_returns_404_for_missing_feature(self, client: TestClient):
        """AC5: DELETE /api/features/{id} returns 404 if missing."""
        response = client.delete("/api/features/nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "Feature not found"

    def test_delete_all_features(self, client: TestClient):
        """AC5: DELETE /api/features (bulk) removes all flags."""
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

        # Verify all are gone
        list_response = client.get("/api/features")
        assert len(list_response.json()["features"]) == 0

    def test_delete_all_when_empty_succeeds(self, client: TestClient):
        """AC5: DELETE /api/features succeeds even if storage is empty."""
        response = client.delete("/api/features")
        assert response.status_code == 204


# ============================================================================
# Error Handling Tests
# ============================================================================

class TestErrorHandling:
    """Test suite for comprehensive error handling across all endpoints."""

    def test_error_response_format_is_consistent(self, client: TestClient):
        """All error responses have consistent format: {error, detail}."""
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

    def test_invalid_json_returns_400(self, client: TestClient):
        """POST with invalid JSON returns 400."""
        response = client.post(
            "/api/features",
            content="{invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 400
        assert response.json()["error"] == "Validation error"


# ============================================================================
# Integration Tests
# ============================================================================

class TestIntegration:
    """Integration tests for complete workflows."""

    def test_create_read_update_delete_workflow(self, client: TestClient):
        """Complete CRUD workflow: Create → Read → Update → Read → Delete → Not Found."""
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

    def test_multiple_features_are_independent(self, client: TestClient):
        """Multiple features can be created and managed independently."""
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

    def test_list_includes_all_created_features(self, client: TestClient):
        """GET /api/features returns all created features in any order."""
        # Create features
        for i in range(5):
            client.post(
                "/api/features",
                json={"name": f"flag_{i}", "enabled": (i % 2 == 0)}
            )

        # List all
        response = client.get("/api/features")
        assert response.status_code == 200
        features_list = response.json()["features"]
        assert len(features_list) == 5

        names = [f["name"] for f in features_list]
        for i in range(5):
            assert f"flag_{i}" in names
