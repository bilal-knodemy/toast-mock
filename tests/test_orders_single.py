from fastapi.testclient import TestClient

from app.seed.data import ORDERS
from tests.conftest import RESTAURANT_HEADER


def test_get_existing_order(client: TestClient, auth_headers: dict, sample_order_guid: str):
    resp = client.get(f"/orders/v2/orders/{sample_order_guid}", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["guid"] == sample_order_guid
    assert body["entityType"] == "Order"


def test_get_order_has_expected_fields(client: TestClient, auth_headers: dict, sample_order_guid: str):
    resp = client.get(f"/orders/v2/orders/{sample_order_guid}", headers=auth_headers)
    body = resp.json()
    for field in ("guid", "entityType", "openedDate", "businessDate", "source", "checks",
                  "revenueCenter", "server", "diningOption", "paymentStatus", "approvalStatus"):
        assert field in body, f"Missing field: {field}"


def test_get_nonexistent_order_returns_404(client: TestClient, auth_headers: dict):
    resp = client.get("/orders/v2/orders/00000000-0000-0000-0000-000000000000", headers=auth_headers)
    assert resp.status_code == 404


def test_get_order_missing_auth_returns_422(client: TestClient, sample_order_guid: str):
    resp = client.get(f"/orders/v2/orders/{sample_order_guid}", headers=RESTAURANT_HEADER)
    assert resp.status_code == 422


def test_get_order_missing_restaurant_header_returns_422(client: TestClient, auth_headers: dict, sample_order_guid: str):
    headers = {k: v for k, v in auth_headers.items() if k != "Toast-Restaurant-External-ID"}
    resp = client.get(f"/orders/v2/orders/{sample_order_guid}", headers=headers)
    assert resp.status_code == 422


def test_scope_strips_customer_without_guest_pi_scope(client: TestClient, auth_headers: dict):
    """Without guest.pi:read scope, customer field must be absent from all checks."""
    from unittest.mock import patch
    with patch("app.orders.router.get_granted_scopes", return_value=lambda: set()):
        # Find an order that has a customer in at least one check
        order_with_customer = next(
            (o for o in ORDERS if any(c.customer for c in o.checks)), None
        )
        assert order_with_customer is not None

        # Override scopes dependency to return empty set
        from app.main import create_app
        from app.dependencies import get_granted_scopes
        app = create_app()
        app.dependency_overrides[get_granted_scopes] = lambda: set()

        from fastapi.testclient import TestClient as TC
        c = TC(app)
        # Get a fresh token for this client
        from tests.conftest import VALID_CREDENTIALS, TOKEN_ENDPOINT
        token_resp = c.post(TOKEN_ENDPOINT, data=VALID_CREDENTIALS)
        token = token_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "Toast-Restaurant-External-ID": "test"}

        resp = c.get(f"/orders/v2/orders/{order_with_customer.guid}", headers=headers)
        assert resp.status_code == 200
        for check in resp.json()["checks"]:
            assert "customer" not in check


def test_scope_strips_delivery_info_without_address_scope(client: TestClient, auth_headers: dict):
    """Without delivery_info.address:read scope, deliveryInfo must be absent."""
    delivery_order = next((o for o in ORDERS if o.deliveryInfo is not None), None)
    assert delivery_order is not None

    from app.main import create_app
    from app.dependencies import get_granted_scopes
    app = create_app()
    app.dependency_overrides[get_granted_scopes] = lambda: {"guest.pi:read"}  # no address scope

    from fastapi.testclient import TestClient as TC
    c = TC(app)
    from tests.conftest import VALID_CREDENTIALS, TOKEN_ENDPOINT
    token_resp = c.post(TOKEN_ENDPOINT, data=VALID_CREDENTIALS)
    token = token_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}", "Toast-Restaurant-External-ID": "test"}

    resp = c.get(f"/orders/v2/orders/{delivery_order.guid}", headers=headers)
    assert resp.status_code == 200
    assert "deliveryInfo" not in resp.json()


def test_both_scopes_present_includes_all_fields(client: TestClient, auth_headers: dict):
    """With both scopes, both customer and deliveryInfo appear."""
    delivery_order = next(
        (o for o in ORDERS if o.deliveryInfo is not None and any(c.customer for c in o.checks)),
        None,
    )
    assert delivery_order is not None
    resp = client.get(f"/orders/v2/orders/{delivery_order.guid}", headers=auth_headers)
    body = resp.json()
    assert "deliveryInfo" in body
    assert body["deliveryInfo"] is not None
    customer_found = any("customer" in c for c in body["checks"])
    assert customer_found
