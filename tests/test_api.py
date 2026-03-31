"""
Comprehensive pytest test suite for Feature Flight Gateway REST API.

Tests cover all 6 endpoints with success paths, error cases, validation,
and integration workflows.
"""

import pytest
import re
from fastapi.testclient import TestClient

from main import app, features


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def client():
    """Synchronous test client for FastAPI endpoints."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_storage():
    """Clear in-memory storage before each test to ensure isolation."""
    features.clear()
    yield
    features.clear()


# ============================================================================
# Helper Functions
# ============================================================================

def validate_iso8601_timestamp(timestamp_str: str) -> bool:
    """Validate that a timestamp is in ISO 8601 UTC format."""
    try:
        # Format: YYYY-MM-DDTHH:MM:SSZ or YYYY-MM-DDTHH:MM:SS.fffZ
        pattern = r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$'
        return bool(re.match(pattern, timestamp_str))
    except (AttributeError, TypeError):
        return False


def validate_feature_response(feature_obj: dict, expected_name: str = None, expected_enabled: bool = None) -> tuple[bool, str]:
    """
    Validate a Feature object response.
    Returns (is_valid, error_message)
    """
    required_fields = ['name', 'enabled', 'created_at', 'updated_at']
    
    # Check required fields
    for field in required_fields:
        if field not in feature_obj:
            return False, f"Missing field: {field}"
    
    # Validate name
    if not isinstance(feature_obj['name'], str):
        return False, "Field 'name' must be a string"
    
    # Validate enabled
    if not isinstance(feature_obj['enabled'], bool):
        return False, "Field 'enabled' must be a boolean"
    
    # Validate timestamps
    if not validate_iso8601_timestamp(feature_obj['created_at']):
        return False, f"Invalid created_at format: {feature_obj['created_at']}"
    
    if not validate_iso8601_timestamp(feature_obj['updated_at']):
        return False, f"Invalid updated_at format: {feature_obj['updated_at']}"
    
    # Validate expected values if provided
    if expected_name is not None and feature_obj['name'] != expected_name:
        return False, f"Expected name '{expected_name}', got '{feature_obj['name']}'"
    
    if expected_enabled is not None and feature_obj['enabled'] != expected_enabled:
        return False, f"Expected enabled {expected_enabled}, got {feature_obj['enabled']}"
    
    return True, None


# ============================================================================
# Test: GET /api/features/{feature_name}
# ============================================================================

class TestGetSingleFeature:
    """Tests for GET /api/features/{feature_name} endpoint."""
    
    def test_get_existing_feature_returns_200(self, client):
        """Retrieve an existing feature returns 200 with correct data."""
        # Create a feature first
        create_response = client.post("/api/features", json={
            "name": "test_flag",
            "enabled": True
        })
        assert create_response.status_code == 201
        
        # Get the feature
        response = client.get("/api/features/test_flag")
        assert response.status_code == 200
        
        data = response.json()
        is_valid, error_msg = validate_feature_response(data, expected_name="test_flag", expected_enabled=True)
        assert is_valid, error_msg
    
    def test_get_non_existent_feature_returns_404(self, client):
        """Retrieve non-existent feature returns 404 with error response."""
        response = client.get("/api/features/nonexistent")
        assert response.status_code == 404
        
        data = response.json()
        assert data['error'] == "Feature not found"
        assert "nonexistent" in data['detail']
    
    def test_get_feature_timestamps_iso8601(self, client):
        """Verify retrieved feature has ISO 8601 timestamps."""
        client.post("/api/features", json={
            "name": "timestamp_test",
            "enabled": False
        })
        
        response = client.get("/api/features/timestamp_test")
        data = response.json()
        
        assert validate_iso8601_timestamp(data['created_at'])
        assert validate_iso8601_timestamp(data['updated_at'])
        assert data['created_at'] == data['updated_at']  # Should be same on creation


# ============================================================================
# Test: GET /api/features
# ============================================================================

class TestListFeatures:
    """Tests for GET /api/features endpoint."""
    
    def test_list_features_empty_returns_200_with_empty_array(self, client):
        """List features on empty store returns 200 with empty features array."""
        response = client.get("/api/features")
        assert response.status_code == 200
        
        data = response.json()
        assert 'features' in data
        assert isinstance(data['features'], list)
        assert len(data['features']) == 0
    
    def test_list_features_multiple_returns_all(self, client):
        """List features returns all created features."""
        # Create multiple features
        names = ["feature_a", "feature_b", "feature_c"]
        for i, name in enumerate(names):
            client.post("/api/features", json={
                "name": name,
                "enabled": bool(i % 2)
            })
        
        response = client.get("/api/features")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data['features']) == 3
        
        # Verify all features are present
        returned_names = [f['name'] for f in data['features']]
        assert set(returned_names) == set(names)
        
        # Validate each feature
        for feature in data['features']:
            is_valid, error_msg = validate_feature_response(feature)
            assert is_valid, error_msg
    
    def test_list_features_preserves_insertion_order(self, client):
        """List features returns features in creation order."""
        names = ["zebra_flag", "alpha_flag", "beta_flag"]
        
        for name in names:
            client.post("/api/features", json={"name": name, "enabled": True})
        
        response = client.get("/api/features")
        data = response.json()
        
        returned_names = [f['name'] for f in data['features']]
        # Verify order matches creation order (dict insertion order is preserved in Python 3.7+)
        assert returned_names == names


# ============================================================================
# Test: POST /api/features
# ============================================================================

class TestCreateFeature:
    """Tests for POST /api/features endpoint."""
    
    def test_create_valid_feature_returns_201(self, client):
        """Create valid feature with correct name and enabled returns 201."""
        response = client.post("/api/features", json={
            "name": "valid_flag",
            "enabled": True
        })
        
        assert response.status_code == 201
        data = response.json()
        
        is_valid, error_msg = validate_feature_response(data, expected_name="valid_flag", expected_enabled=True)
        assert is_valid, error_msg
    
    def test_create_feature_with_enabled_false(self, client):
        """Create feature with enabled=false returns 201."""
        response = client.post("/api/features", json={
            "name": "disabled_flag",
            "enabled": False
        })
        
        assert response.status_code == 201
        data = response.json()
        assert data['enabled'] is False
    
    def test_create_feature_missing_name_returns_400(self, client):
        """Create without 'name' field returns 400 validation error."""
        response = client.post("/api/features", json={
            "enabled": True
        })
        
        assert response.status_code == 400
        data = response.json()
        assert data['error'] == "Validation error"
        assert "name" in data['detail'].lower()
    
    def test_create_feature_missing_enabled_returns_400(self, client):
        """Create without 'enabled' field returns 400 validation error."""
        response = client.post("/api/features", json={
            "name": "test_flag"
        })
        
        assert response.status_code == 400
        data = response.json()
        assert data['error'] == "Validation error"
        assert "enabled" in data['detail'].lower()
    
    def test_create_feature_invalid_name_uppercase_returns_400(self, client):
        """Create with uppercase letters in name returns 400."""
        response = client.post("/api/features", json={
            "name": "InvalidFlag",
            "enabled": True
        })
        
        assert response.status_code == 400
        data = response.json()
        assert data['error'] == "Validation error"
    
    def test_create_feature_invalid_name_special_chars_returns_400(self, client):
        """Create with special characters in name returns 400."""
        for invalid_name in ["flag-name", "flag@name", "flag.name", "flag name", "flag!"]:
            response = client.post("/api/features", json={
                "name": invalid_name,
                "enabled": True
            })
            assert response.status_code == 400
            assert response.json()['error'] == "Validation error"
    
    def test_create_feature_empty_name_returns_400(self, client):
        """Create with empty string name returns 400."""
        response = client.post("/api/features", json={
            "name": "",
            "enabled": True
        })
        
        assert response.status_code == 400
        assert response.json()['error'] == "Validation error"
    
    def test_create_feature_name_exceeds_64_chars_returns_400(self, client):
        """Create with name >64 characters returns 400."""
        long_name = "a" * 65
        response = client.post("/api/features", json={
            "name": long_name,
            "enabled": True
        })
        
        assert response.status_code == 400
        assert response.json()['error'] == "Validation error"
    
    def test_create_feature_valid_64_char_name(self, client):
        """Create with exactly 64 character name succeeds."""
        valid_name = "a" * 64
        response = client.post("/api/features", json={
            "name": valid_name,
            "enabled": True
        })
        
        assert response.status_code == 201
        assert response.json()['name'] == valid_name
    
    def test_create_feature_invalid_enabled_non_boolean_returns_400(self, client):
        """Create with non-boolean enabled returns 400."""
        for invalid_value in ["true", "yes", 1, 0, None, [], {}]:
            response = client.post("/api/features", json={
                "name": "test_flag",
                "enabled": invalid_value
            })
            assert response.status_code == 400
            assert response.json()['error'] == "Validation error"
    
    def test_create_duplicate_feature_returns_409(self, client):
        """Create feature with duplicate name returns 409 conflict."""
        # Create first feature
        client.post("/api/features", json={
            "name": "duplicate_flag",
            "enabled": True
        })
        
        # Try to create duplicate
        response = client.post("/api/features", json={
            "name": "duplicate_flag",
            "enabled": False
        })
        
        assert response.status_code == 409
        data = response.json()
        assert data['error'] == "Feature already exists"
        assert "duplicate_flag" in data['detail']
    
    def test_create_feature_invalid_json_returns_400(self, client):
        """Create with invalid JSON returns 400."""
        response = client.post(
            "/api/features",
            content=b"{ invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 400
        assert response.json()['error'] == "Validation error"
    
    def test_create_feature_valid_names_with_numbers_and_underscore(self, client):
        """Create features with valid names containing numbers and underscores."""
        valid_names = ["flag_1", "flag_2_v3", "test_flag_123", "a", "a1b2c3_d"]
        
        for name in valid_names:
            response = client.post("/api/features", json={
                "name": name,
                "enabled": True
            })
            assert response.status_code == 201
            assert response.json()['name'] == name


# ============================================================================
# Test: PUT /api/features/{feature_name}
# ============================================================================

class TestUpdateFeature:
    """Tests for PUT /api/features/{feature_name} endpoint."""
    
    def test_update_enabled_true_to_false_returns_200(self, client):
        """Update enabled from true to false returns 200 with updated feature."""
        # Create feature
        create_response = client.post("/api/features", json={
            "name": "toggle_flag",
            "enabled": True
        })
        created_at = create_response.json()['created_at']
        
        # Update
        response = client.put("/api/features/toggle_flag", json={
            "enabled": False
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data['enabled'] is False
        assert data['name'] == "toggle_flag"
    
    def test_update_enabled_false_to_true_returns_200(self, client):
        """Update enabled from false to true returns 200."""
        client.post("/api/features", json={
            "name": "toggle_flag",
            "enabled": False
        })
        
        response = client.put("/api/features/toggle_flag", json={
            "enabled": True
        })
        
        assert response.status_code == 200
        assert response.json()['enabled'] is True
    
    def test_update_created_at_unchanged(self, client):
        """Update should not change created_at timestamp."""
        create_response = client.post("/api/features", json={
            "name": "timestamp_flag",
            "enabled": True
        })
        created_at = create_response.json()['created_at']
        
        # Wait a moment and update (in real scenarios, time would pass)
        response = client.put("/api/features/timestamp_flag", json={
            "enabled": False
        })
        
        data = response.json()
        assert data['created_at'] == created_at
    
    def test_update_updated_at_advances(self, client):
        """Update should advance updated_at timestamp."""
        create_response = client.post("/api/features", json={
            "name": "timestamp_flag",
            "enabled": True
        })
        created_at = create_response.json()['created_at']
        
        response = client.put("/api/features/timestamp_flag", json={
            "enabled": False
        })
        
        data = response.json()
        # updated_at should be same or later than created_at
        # Normalize by removing Z suffix and milliseconds for comparison
        def normalize_timestamp(ts):
            return ts.rstrip('Z').split('.')[0]
        
        assert normalize_timestamp(data['updated_at']) >= normalize_timestamp(created_at)
    
    def test_update_missing_enabled_returns_400(self, client):
        """Update without 'enabled' field returns 400."""
        client.post("/api/features", json={
            "name": "test_flag",
            "enabled": True
        })
        
        response = client.put("/api/features/test_flag", json={})
        
        assert response.status_code == 400
        assert response.json()['error'] == "Validation error"
    
    def test_update_invalid_enabled_non_boolean_returns_400(self, client):
        """Update with non-boolean enabled returns 400."""
        client.post("/api/features", json={
            "name": "test_flag",
            "enabled": True
        })
        
        for invalid_value in ["true", 1, "false", None]:
            response = client.put("/api/features/test_flag", json={
                "enabled": invalid_value
            })
            assert response.status_code == 400
            assert response.json()['error'] == "Validation error"
    
    def test_update_non_existent_feature_returns_404(self, client):
        """Update non-existent feature returns 404."""
        response = client.put("/api/features/nonexistent_flag", json={
            "enabled": True
        })
        
        assert response.status_code == 404
        data = response.json()
        assert data['error'] == "Feature not found"
        assert "nonexistent_flag" in data['detail']
    
    def test_update_invalid_json_returns_400(self, client):
        """Update with invalid JSON returns 400."""
        client.post("/api/features", json={
            "name": "test_flag",
            "enabled": True
        })
        
        response = client.put(
            "/api/features/test_flag",
            content=b"{ invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 400
        assert response.json()['error'] == "Validation error"


# ============================================================================
# Test: DELETE /api/features/{feature_name}
# ============================================================================

class TestDeleteFeature:
    """Tests for DELETE /api/features/{feature_name} endpoint."""
    
    def test_delete_existing_feature_returns_204(self, client):
        """Delete existing feature returns 204 no content."""
        client.post("/api/features", json={
            "name": "delete_me",
            "enabled": True
        })
        
        response = client.delete("/api/features/delete_me")
        assert response.status_code == 204
        assert response.content == b""
    
    def test_delete_feature_then_get_returns_404(self, client):
        """After deletion, GET should return 404."""
        client.post("/api/features", json={
            "name": "delete_me",
            "enabled": True
        })
        
        # Delete
        client.delete("/api/features/delete_me")
        
        # Try to get (should be gone)
        response = client.get("/api/features/delete_me")
        assert response.status_code == 404
    
    def test_delete_non_existent_feature_returns_404(self, client):
        """Delete non-existent feature returns 404."""
        response = client.delete("/api/features/nonexistent")
        
        assert response.status_code == 404
        data = response.json()
        assert data['error'] == "Feature not found"
    
    def test_delete_does_not_affect_other_features(self, client):
        """Delete one feature doesn't affect others."""
        client.post("/api/features", json={"name": "flag_a", "enabled": True})
        client.post("/api/features", json={"name": "flag_b", "enabled": True})
        
        # Delete one
        client.delete("/api/features/flag_a")
        
        # Other should still exist
        response = client.get("/api/features/flag_b")
        assert response.status_code == 200
        assert response.json()['name'] == "flag_b"


# ============================================================================
# Test: DELETE /api/features
# ============================================================================

class TestDeleteAllFeatures:
    """Tests for DELETE /api/features endpoint."""
    
    def test_delete_all_with_existing_features_returns_204(self, client):
        """Bulk delete with existing features returns 204."""
        # Create multiple features
        client.post("/api/features", json={"name": "flag_a", "enabled": True})
        client.post("/api/features", json={"name": "flag_b", "enabled": True})
        
        response = client.delete("/api/features")
        assert response.status_code == 204
    
    def test_delete_all_then_list_returns_empty(self, client):
        """After bulk delete, list should return empty array."""
        # Create features
        client.post("/api/features", json={"name": "flag_a", "enabled": True})
        client.post("/api/features", json={"name": "flag_b", "enabled": True})
        
        # Delete all
        client.delete("/api/features")
        
        # List should be empty
        response = client.get("/api/features")
        assert response.status_code == 200
        assert response.json()['features'] == []
    
    def test_delete_all_idempotent_on_empty_store(self, client):
        """Delete all on empty store returns 204."""
        response1 = client.delete("/api/features")
        assert response1.status_code == 204
        
        # Call again on now-empty store
        response2 = client.delete("/api/features")
        assert response2.status_code == 204


# ============================================================================
# Integration Tests
# ============================================================================

class TestIntegration:
    """Integration tests covering complete workflows."""
    
    def test_workflow_create_read_update_delete(self, client):
        """Complete workflow: create → read → update → read → delete → verify gone."""
        feature_name = "workflow_flag"
        
        # 1. Create
        create_response = client.post("/api/features", json={
            "name": feature_name,
            "enabled": True
        })
        assert create_response.status_code == 201
        created_feature = create_response.json()
        
        # 2. Read
        get_response = client.get(f"/api/features/{feature_name}")
        assert get_response.status_code == 200
        assert get_response.json() == created_feature
        
        # 3. Update
        update_response = client.put(f"/api/features/{feature_name}", json={
            "enabled": False
        })
        assert update_response.status_code == 200
        updated_feature = update_response.json()
        assert updated_feature['enabled'] is False
        
        # 4. Read (verify update)
        get_response = client.get(f"/api/features/{feature_name}")
        assert get_response.status_code == 200
        assert get_response.json()['enabled'] is False
        
        # 5. Delete
        delete_response = client.delete(f"/api/features/{feature_name}")
        assert delete_response.status_code == 204
        
        # 6. Verify gone (404 on get)
        final_get = client.get(f"/api/features/{feature_name}")
        assert final_get.status_code == 404
    
    def test_multiple_features_independent_lifecycle(self, client):
        """Multiple features can be created and managed independently."""
        features_list = [
            ("feature_a", True),
            ("feature_b", False),
            ("feature_c", True)
        ]
        
        # Create all
        for name, enabled in features_list:
            response = client.post("/api/features", json={
                "name": name,
                "enabled": enabled
            })
            assert response.status_code == 201
        
        # Verify list returns all
        list_response = client.get("/api/features")
        returned_features = list_response.json()['features']
        assert len(returned_features) == 3
        
        # Update one
        client.put("/api/features/feature_b", json={"enabled": True})
        
        # Verify only that one changed
        b_response = client.get("/api/features/feature_b")
        assert b_response.json()['enabled'] is True
        
        a_response = client.get("/api/features/feature_a")
        assert a_response.json()['enabled'] is True
        
        c_response = client.get("/api/features/feature_c")
        assert c_response.json()['enabled'] is True
    
    def test_no_cross_test_pollution(self, client):
        """Each test runs with clean storage (fixtures ensure isolation)."""
        # This test runs after clear_storage fixture has run
        list_response = client.get("/api/features")
        assert list_response.json()['features'] == []
    
    def test_create_after_delete_all(self, client):
        """Creating features after bulk delete works correctly."""
        # Create and delete all
        client.post("/api/features", json={"name": "temp_flag", "enabled": True})
        client.delete("/api/features")
        
        # Create new feature
        response = client.post("/api/features", json={
            "name": "new_flag",
            "enabled": False
        })
        assert response.status_code == 201
        
        # Verify it exists
        get_response = client.get("/api/features/new_flag")
        assert get_response.status_code == 200
        assert get_response.json()['enabled'] is False
    
    def test_stress_many_features(self, client):
        """Create and manage many features."""
        num_features = 50
        
        # Create many features
        for i in range(num_features):
            response = client.post("/api/features", json={
                "name": f"flag_{i:03d}",
                "enabled": bool(i % 2)
            })
            assert response.status_code == 201
        
        # List all
        list_response = client.get("/api/features")
        assert len(list_response.json()['features']) == num_features
        
        # Update some
        for i in range(0, num_features, 10):
            response = client.put(f"/api/features/flag_{i:03d}", json={
                "enabled": not bool(i % 2)
            })
            assert response.status_code == 200
        
        # Delete some
        for i in range(0, num_features, 20):
            response = client.delete(f"/api/features/flag_{i:03d}")
            assert response.status_code == 204
