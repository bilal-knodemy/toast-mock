import pytest
from fastapi.testclient import TestClient

from app.auth.store import revoke_all
from app.main import create_app
from app.seed.data import ORDERS

TOKEN_ENDPOINT = "/authentication/v1/oauth/token"
VALID_CREDENTIALS = {
    "grant_type": "client_credentials",
    "client_id": "mock-client-id",
    "client_secret": "mock-client-secret",
}
RESTAURANT_HEADER = {"Toast-Restaurant-External-ID": "f4a1b2c3-d4e5-f6a7-b8c9-d0e1f2a3b4c5"}


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(create_app())


@pytest.fixture(autouse=True)
def reset_tokens():
    """Clear all tokens before and after each test to prevent state bleed."""
    revoke_all()
    yield
    revoke_all()


@pytest.fixture
def auth_headers(client: TestClient) -> dict:
    """Return valid Authorization + restaurant headers by hitting the token endpoint."""
    resp = client.post(TOKEN_ENDPOINT, data=VALID_CREDENTIALS)
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}", **RESTAURANT_HEADER}


@pytest.fixture(scope="session")
def sample_order_guid() -> str:
    """Return the guid of the first seed order for use in single-order tests."""
    return ORDERS[0].guid
