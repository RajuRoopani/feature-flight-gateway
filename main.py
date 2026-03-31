"""
Feature Flight Gateway Service - REST API for managing feature flags.
"""

import re
from typing import Any, Dict
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse, Response
from models import Feature

# Global in-memory storage for features
features: Dict[str, Feature] = {}

app = FastAPI(
    title="Feature Flight Gateway",
    description="REST API for managing feature flags",
    version="1.0.0"
)


# ============================================================================
# Error Response Helpers
# ============================================================================

def create_error_response(status_code: int, error_type: str, detail: str) -> JSONResponse:
    """Create a standardized error response."""
    return JSONResponse(
        status_code=status_code,
        content={"error": error_type, "detail": detail}
    )


# ============================================================================
# Validation Helpers
# ============================================================================

def validate_feature_name(name: Any) -> tuple[bool, str | None]:
    """
    Validate feature name format.
    Returns: (is_valid, error_message)
    """
    if not isinstance(name, str):
        return False, "Field 'name' must be a string"
    
    if not (1 <= len(name) <= 64):
        return False, "Field 'name' must match pattern [a-z0-9_]+ and be 1-64 characters"
    
    if not re.match(r"^[a-z0-9_]+$", name):
        return False, "Field 'name' must match pattern [a-z0-9_]+ and be 1-64 characters"
    
    return True, None


def validate_enabled_field(enabled: Any) -> tuple[bool, str | None]:
    """
    Validate enabled field type.
    Returns: (is_valid, error_message)
    """
    if not isinstance(enabled, bool):
        return False, "Field 'enabled' must be a boolean"
    
    return True, None


# ============================================================================
# Endpoints
# ============================================================================

@app.get("/api/features/{feature_name}")
async def get_feature(feature_name: str):
    """
    Retrieve a single feature flag by name.
    
    Returns:
        - 200: Feature object with name, enabled, created_at, updated_at
        - 404: Feature not found
    """
    if feature_name not in features:
        return create_error_response(
            404,
            "Feature not found",
            f"Feature '{feature_name}' does not exist"
        )
    
    return JSONResponse(status_code=200, content=features[feature_name].to_dict())


@app.get("/api/features")
async def list_features() -> Dict[str, list]:
    """
    List all feature flags.
    
    Returns:
        - 200: Object with 'features' array (empty if no flags exist)
    """
    return {
        "features": [feature.to_dict() for feature in features.values()]
    }


@app.post("/api/features")
async def create_feature(request: Request):
    """
    Create a new feature flag.
    
    Request body:
        - name: string, required, must match [a-z0-9_]+, 1-64 chars
        - enabled: boolean, required
    
    Returns:
        - 201: Created Feature object
        - 400: Validation error (missing/invalid fields)
        - 409: Feature already exists
    """
    # Parse JSON
    try:
        body = await request.json()
    except Exception:
        return create_error_response(
            400,
            "Validation error",
            "Invalid JSON"
        )
    
    # Validate required fields
    if "name" not in body:
        return create_error_response(
            400,
            "Validation error",
            "Field 'name' is required"
        )
    
    if "enabled" not in body:
        return create_error_response(
            400,
            "Validation error",
            "Field 'enabled' is required"
        )
    
    # Validate name
    is_valid, error_msg = validate_feature_name(body["name"])
    if not is_valid:
        return create_error_response(
            400,
            "Validation error",
            error_msg
        )
    
    # Validate enabled
    is_valid, error_msg = validate_enabled_field(body["enabled"])
    if not is_valid:
        return create_error_response(
            400,
            "Validation error",
            error_msg
        )
    
    # Check if feature already exists
    if body["name"] in features:
        return create_error_response(
            409,
            "Feature already exists",
            f"Feature '{body['name']}' already exists"
        )
    
    # Create feature
    feature = Feature.create(name=body["name"], enabled=body["enabled"])
    features[body["name"]] = feature
    
    return JSONResponse(status_code=201, content=feature.to_dict())


@app.put("/api/features/{feature_name}")
async def update_feature(feature_name: str, request: Request):
    """
    Update the enabled status of an existing feature flag.
    
    Request body:
        - enabled: boolean, required
    
    Returns:
        - 200: Updated Feature object
        - 400: Validation error
        - 404: Feature not found
    """
    # Parse JSON
    try:
        body = await request.json()
    except Exception:
        return create_error_response(
            400,
            "Validation error",
            "Invalid JSON"
        )
    
    # Validate required field
    if "enabled" not in body:
        return create_error_response(
            400,
            "Validation error",
            "Field 'enabled' is required and must be a boolean"
        )
    
    # Validate enabled field type
    is_valid, error_msg = validate_enabled_field(body["enabled"])
    if not is_valid:
        return create_error_response(
            400,
            "Validation error",
            "Field 'enabled' is required and must be a boolean"
        )
    
    # Check if feature exists
    if feature_name not in features:
        return create_error_response(
            404,
            "Feature not found",
            f"Feature '{feature_name}' does not exist"
        )
    
    # Update feature
    features[feature_name].update_enabled(body["enabled"])
    
    return JSONResponse(status_code=200, content=features[feature_name].to_dict())


@app.delete("/api/features/{feature_name}")
async def delete_feature(feature_name: str):
    """
    Delete a feature flag by name.
    
    Returns:
        - 204: No Content (success)
        - 404: Feature not found
    """
    if feature_name not in features:
        return create_error_response(
            404,
            "Feature not found",
            f"Feature '{feature_name}' does not exist"
        )
    
    del features[feature_name]
    return Response(status_code=204)


@app.delete("/api/features")
async def delete_all_features():
    """
    Delete all feature flags (bulk clear).
    
    Returns:
        - 204: No Content (success, always succeeds)
    """
    features.clear()
    return Response(status_code=204)

