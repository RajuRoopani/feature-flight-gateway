# Feature Flight Gateway Service

A lightweight REST API for managing feature flags with in-memory storage. Enable or disable features across environments without redeploying code.

## Table of Contents

- [Features](#features)
- [Installation](#installation)
- [Running the Service](#running-the-service)
- [Running Tests](#running-tests)
- [API Reference](#api-reference)
- [Data Model](#data-model)
- [Example Requests](#example-requests)
- [Error Handling](#error-handling)

---

## Features

- **Simple REST API** — 6 endpoints for full CRUD operations on feature flags
- **In-Memory Storage** — Fast, stateless service (no database required)
- **Request Validation** — Comprehensive input validation with clear error messages
- **ISO 8601 Timestamps** — All timestamps in UTC for consistency
- **JSON Response Format** — Standard error and success response schemas

---

## Installation

### Prerequisites

- Python 3.8+
- pip (Python package manager)

### Setup

1. Clone or navigate to the project directory:
   ```bash
   cd feature-flight-gateway
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

   The `requirements.txt` includes:
   - `fastapi==0.104.1` — Modern async web framework
   - `uvicorn==0.24.0` — ASGI server
   - `pytest==7.4.3` — Testing framework
   - `pytest-asyncio==0.21.1` — Async test support
   - `httpx==0.25.1` — HTTP client for testing

---

## Running the Service

### Start the Server

```bash
python -m uvicorn main:app --reload
```

The service will start at `http://localhost:8000`

### Interactive API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Running Tests

### Run All Tests

```bash
python -m pytest -v
```

### Run Specific Test File

```bash
python -m pytest test_api.py -v
```

### Run Specific Test Class

```bash
python -m pytest test_api.py::TestCreateFeature -v
```

### Run Specific Test

```bash
python -m pytest test_api.py::TestCreateFeature::test_creates_flag_and_returns_201_with_id -v
```

### Test Coverage Summary

The test suite includes **26 comprehensive tests** covering:
- ✅ All 5 CRUD endpoints (GET all, GET single, POST create, PUT update, DELETE)
- ✅ Bulk delete endpoint (DELETE all)
- ✅ All validation rules (required fields, type checks, format validation)
- ✅ All error cases (400, 404, 409 status codes)
- ✅ Complete workflows (create → read → update → delete)
- ✅ Feature independence (multiple features don't interfere)

**Test Results:** All 26 tests pass ✅

---

## API Reference

### Base URL
```
http://localhost:8000/api
```

### Endpoint Summary

| Method | Endpoint | Purpose | Status |
|--------|----------|---------|--------|
| `GET` | `/features` | List all feature flags | 200 (empty list if none) |
| `GET` | `/features/{feature_name}` | Get single feature | 200 / 404 |
| `POST` | `/features` | Create new feature | 201 / 400 / 409 |
| `PUT` | `/features/{feature_name}` | Update feature enabled status | 200 / 400 / 404 |
| `DELETE` | `/features/{feature_name}` | Delete single feature | 204 / 404 |
| `DELETE` | `/features` | Delete all features | 204 |

---

## Data Model

### Feature Object

```json
{
  "name": "string (1-64 chars, [a-z0-9_]+ only, required)",
  "enabled": "boolean (required)",
  "created_at": "ISO 8601 UTC timestamp (auto-generated, read-only)",
  "updated_at": "ISO 8601 UTC timestamp (auto-generated, read-only)"
}
```

### Field Constraints

| Field | Type | Constraints | Example |
|-------|------|-------------|---------|
| `name` | string | Required, 1-64 chars, pattern `[a-z0-9_]+` | `auth_v2` |
| `enabled` | boolean | Required | `true` / `false` |
| `created_at` | string | Auto-generated, ISO 8601 UTC | `2024-01-15T10:30:00Z` |
| `updated_at` | string | Auto-generated, ISO 8601 UTC | `2024-01-15T10:35:00Z` |

---

## Example Requests

### 1. Create a Feature Flag

**Request:**
```bash
curl -X POST http://localhost:8000/api/features \
  -H "Content-Type: application/json" \
  -d '{
    "name": "payment_redesign",
    "enabled": false
  }'
```

**Response (201 Created):**
```json
{
  "name": "payment_redesign",
  "enabled": false,
  "created_at": "2024-01-17T14:20:00Z",
  "updated_at": "2024-01-17T14:20:00Z"
}
```

---

### 2. List All Feature Flags

**Request:**
```bash
curl -X GET http://localhost:8000/api/features
```

**Response (200 OK):**
```json
{
  "features": [
    {
      "name": "auth_v2",
      "enabled": true,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    },
    {
      "name": "payment_redesign",
      "enabled": false,
      "created_at": "2024-01-17T14:20:00Z",
      "updated_at": "2024-01-17T14:20:00Z"
    }
  ]
}
```

---

### 3. Get a Single Feature Flag

**Request:**
```bash
curl -X GET http://localhost:8000/api/features/auth_v2
```

**Response (200 OK):**
```json
{
  "name": "auth_v2",
  "enabled": true,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**Response (404 Not Found):**
```json
{
  "error": "Feature not found",
  "detail": "Feature 'unknown_flag' does not exist"
}
```

---

### 4. Update a Feature Flag

**Request:**
```bash
curl -X PUT http://localhost:8000/api/features/payment_redesign \
  -H "Content-Type: application/json" \
  -d '{"enabled": true}'
```

**Response (200 OK):**
```json
{
  "name": "payment_redesign",
  "enabled": true,
  "created_at": "2024-01-17T14:20:00Z",
  "updated_at": "2024-01-17T14:25:00Z"
}
```

---

### 5. Delete a Feature Flag

**Request:**
```bash
curl -X DELETE http://localhost:8000/api/features/payment_redesign
```

**Response (204 No Content):**
```
(empty body)
```

---

### 6. Delete All Feature Flags

**Request:**
```bash
curl -X DELETE http://localhost:8000/api/features
```

**Response (204 No Content):**
```
(empty body)
```

---

## Error Handling

All error responses follow a consistent JSON schema:

```json
{
  "error": "<error_type>",
  "detail": "<human_readable_message>"
}
```

### Error Types and HTTP Status Codes

| HTTP Status | Error Type | Example Scenario |
|---|---|---|
| **400** | `Validation error` | Missing required field, invalid format, wrong type |
| **404** | `Feature not found` | Requested feature doesn't exist |
| **409** | `Feature already exists` | Trying to create a flag with duplicate name |

### Error Examples

#### 400 — Missing Required Field
```json
{
  "error": "Validation error",
  "detail": "Field 'name' is required"
}
```

#### 400 — Invalid Name Format
```json
{
  "error": "Validation error",
  "detail": "Field 'name' must match pattern [a-z0-9_]+ and be 1-64 characters"
}
```

#### 400 — Invalid Type
```json
{
  "error": "Validation error",
  "detail": "Field 'enabled' must be a boolean"
}
```

#### 404 — Feature Not Found
```json
{
  "error": "Feature not found",
  "detail": "Feature 'unknown_flag' does not exist"
}
```

#### 409 — Duplicate Creation
```json
{
  "error": "Feature already exists",
  "detail": "Feature 'payment_redesign' already exists"
}
```

---

## Python Requests Examples

### Using Python `requests` Library

```python
import requests

BASE_URL = "http://localhost:8000/api"

# Create a feature
response = requests.post(f"{BASE_URL}/features", json={
    "name": "auth_v2",
    "enabled": True
})
print(response.status_code)  # 201
print(response.json())

# List all features
response = requests.get(f"{BASE_URL}/features")
print(response.json())

# Get single feature
response = requests.get(f"{BASE_URL}/features/auth_v2")
print(response.json())

# Update feature
response = requests.put(f"{BASE_URL}/features/auth_v2", json={"enabled": False})
print(response.json())

# Delete feature
response = requests.delete(f"{BASE_URL}/features/auth_v2")
print(response.status_code)  # 204
```

---

## Project Structure

```
feature-flight-gateway/
├── main.py              # FastAPI application with 6 endpoints
├── models.py            # Feature dataclass and utility methods
├── test_api.py          # Comprehensive test suite (26 tests)
├── tests.py             # Original test suite (28 tests)
├── requirements.txt     # Python dependencies
├── pytest.ini           # Pytest configuration
├── conftest.py          # Pytest fixtures
└── README.md            # This file
```

### File Descriptions

- **`main.py`** — FastAPI application with:
  - Global in-memory storage (`features: dict[str, Feature]`)
  - 6 REST endpoints (GET all, GET one, POST, PUT, DELETE one, DELETE all)
  - Request validation helpers
  - Error response helpers

- **`models.py`** — Feature data model:
  - `Feature` dataclass with name, enabled, created_at, updated_at
  - `Feature.create()` class method for instantiation with timestamps
  - `Feature.to_dict()` for JSON serialization
  - `Feature.update_enabled()` for status updates with timestamp

- **`test_api.py`** — Test suite (26 tests):
  - Class-based organization by endpoint/feature
  - Covers all CRUD operations
  - Validates all error cases
  - Integration tests for workflows

- **`requirements.txt`** — Python package dependencies

- **`pytest.ini`** — Pytest configuration for test discovery and asyncio mode

---

## Architecture Notes

### In-Memory Storage

The service uses a simple Python dict for storage:

```python
features: Dict[str, Feature] = {}
```

**Characteristics:**
- O(1) GET, PUT, DELETE operations by feature name
- O(n) for listing all features
- No persistence — all data lost on service restart
- Thread-safe for async event loop (no explicit locks needed)

### Validation Strategy

All POST/PUT requests are validated:

1. **JSON Parsing** — Returns 400 if invalid JSON
2. **Required Fields** — Returns 400 if missing name or enabled
3. **Type Validation** — Returns 400 if types are wrong (name must be string, enabled must be bool)
4. **Format Validation** — Returns 400 if name doesn't match `[a-z0-9_]+` or exceeds 64 chars
5. **Business Rules** — Returns 409 if creating duplicate, 404 if updating non-existent

### Timestamps

- **Format:** ISO 8601 UTC (e.g., `2024-01-15T10:30:00Z`)
- **created_at** — Set on feature creation, never changes
- **updated_at** — Set on creation, updated on every PUT operation
- **Generation:** Uses Python `datetime.now(timezone.utc)`

---

## Limitations & Future Enhancements

### Current Limitations

- **In-memory only** — No persistence; data lost on restart
- **Single instance** — No replication or clustering
- **No authentication** — Open API (suitable for internal use only)
- **No advanced features** — No percentage rollouts, targeting, scheduling, etc.

### Future Enhancements

- Add PostgreSQL backend for persistence
- Add API authentication (API keys or OAuth)
- Add feature flag targeting (user IDs, environments, etc.)
- Add percentage-based rollouts for gradual deployments
- Add audit logging (who changed what, when)
- Add analytics/usage metrics
- Add feature flag dependencies (flag A depends on flag B)

---

## License

Internal use only.
