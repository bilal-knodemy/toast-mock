from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.auth import store as token_store
from tests.conftest import RESTAURANT_HEADER, TOKEN_ENDPOINT, VALID_CREDENTIALS


def test_token_happy_path(client: TestClient):
    resp = client.post(TOKEN_ENDPOINT, data=VALID_CREDENTIALS)
    assert resp.status_code == 200
    body = resp.json()
    assert "access_token" in body
    assert body["token_type"] == "Bearer"
    assert body["expires_in"] == 3600
    assert len(body["access_token"]) > 10


def test_token_wrong_client_id(client: TestClient):
    resp = client.post(TOKEN_ENDPOINT, data={**VALID_CREDENTIALS, "client_id": "wrong-id"})
    assert resp.status_code == 401


def test_token_wrong_client_secret(client: TestClient):
    resp = client.post(TOKEN_ENDPOINT, data={**VALID_CREDENTIALS, "client_secret": "wrong-secret"})
    assert resp.status_code == 401


def test_token_wrong_grant_type(client: TestClient):
    resp = client.post(TOKEN_ENDPOINT, data={**VALID_CREDENTIALS, "grant_type": "password"})
    assert resp.status_code == 400


def test_expired_token_rejected(client: TestClient, auth_headers: dict):
    """Simulate an expired token by manually backdating its expiry."""
    token = auth_headers["Authorization"].removeprefix("Bearer ")
    # Backdate expiry to the past
    token_store._active_tokens[token] = datetime.now(timezone.utc) - timedelta(seconds=1)

    resp = client.get(
        "/orders/v2/ordersBulk",
        headers=auth_headers,
    )
    assert resp.status_code == 401


def test_missing_auth_header_rejected(client: TestClient):
    resp = client.get("/orders/v2/ordersBulk", headers=RESTAURANT_HEADER)
    assert resp.status_code == 422


def test_invalid_bearer_prefix_rejected(client: TestClient):
    resp = client.get(
        "/orders/v2/ordersBulk",
        headers={"Authorization": "Token abc123", **RESTAURANT_HEADER},
    )
    assert resp.status_code == 401
