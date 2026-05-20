from fastapi.testclient import TestClient

from app.seed.data import ORDERS


def test_bulk_no_filter_returns_all(client: TestClient, auth_headers: dict):
    """No filters → returns all 50 seed orders (default pageSize=100 covers all)."""
    resp = client.get("/orders/v2/ordersBulk", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == len(ORDERS)


def test_bulk_returns_link_header(client: TestClient, auth_headers: dict):
    resp = client.get("/orders/v2/ordersBulk?pageSize=10", headers=auth_headers)
    assert "link" in resp.headers


def test_bulk_link_header_has_required_rels(client: TestClient, auth_headers: dict):
    resp = client.get("/orders/v2/ordersBulk?pageSize=5&page=1", headers=auth_headers)
    link = resp.headers["link"]
    assert 'rel="first"' in link
    assert 'rel="self"' in link
    assert 'rel="next"' in link
    assert 'rel="prev"' not in link  # page 1 has no prev


def test_bulk_page2_link_has_prev(client: TestClient, auth_headers: dict):
    resp = client.get("/orders/v2/ordersBulk?pageSize=5&page=2", headers=auth_headers)
    link = resp.headers["link"]
    assert 'rel="prev"' in link


def test_bulk_last_page_no_next(client: TestClient, auth_headers: dict):
    total = len(ORDERS)
    resp = client.get(f"/orders/v2/ordersBulk?pageSize={total}&page=1", headers=auth_headers)
    link = resp.headers["link"]
    assert 'rel="next"' not in link


def test_bulk_pagination_page_size(client: TestClient, auth_headers: dict):
    resp = client.get("/orders/v2/ordersBulk?pageSize=10&page=1", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 10


def test_bulk_pagination_page2(client: TestClient, auth_headers: dict):
    resp1 = client.get("/orders/v2/ordersBulk?pageSize=10&page=1", headers=auth_headers)
    resp2 = client.get("/orders/v2/ordersBulk?pageSize=10&page=2", headers=auth_headers)
    guids1 = {o["guid"] for o in resp1.json()}
    guids2 = {o["guid"] for o in resp2.json()}
    assert guids1.isdisjoint(guids2), "Pages should not overlap"


def test_bulk_page_beyond_end_returns_empty(client: TestClient, auth_headers: dict):
    resp = client.get("/orders/v2/ordersBulk?pageSize=100&page=999", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_bulk_business_date_filter(client: TestClient, auth_headers: dict):
    # Pick a business date that exists in seed data
    target_date = ORDERS[0].businessDate
    resp = client.get(f"/orders/v2/ordersBulk?businessDate={target_date}", headers=auth_headers)
    assert resp.status_code == 200
    for order in resp.json():
        assert order["businessDate"] == target_date


def test_bulk_business_date_no_results(client: TestClient, auth_headers: dict):
    resp = client.get("/orders/v2/ordersBulk?businessDate=19990101", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_bulk_start_date_filter(client: TestClient, auth_headers: dict):
    # All seed orders opened within last 90 days from 2026-05-20
    # Use a start_date near the end to get only recent orders
    resp = client.get(
        "/orders/v2/ordersBulk?startDate=2026-05-19T00:00:00Z",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    for order in resp.json():
        assert order["openedDate"] >= "2026-05-19"


def test_bulk_end_date_filter(client: TestClient, auth_headers: dict):
    resp = client.get(
        "/orders/v2/ordersBulk?endDate=2026-02-20T00:00:00Z",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    for order in resp.json():
        assert order["openedDate"] <= "2026-02-20T00:00:00"


def test_bulk_date_range_filter(client: TestClient, auth_headers: dict):
    resp = client.get(
        "/orders/v2/ordersBulk?startDate=2026-03-01T00:00:00Z&endDate=2026-03-31T23:59:59Z",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    for order in resp.json():
        assert "2026-03" in order["openedDate"]


def test_bulk_orders_have_required_fields(client: TestClient, auth_headers: dict):
    resp = client.get("/orders/v2/ordersBulk?pageSize=5", headers=auth_headers)
    for order in resp.json():
        for field in ("guid", "entityType", "openedDate", "businessDate", "source",
                      "checks", "revenueCenter", "server", "diningOption"):
            assert field in order, f"Missing field: {field}"


def test_bulk_scope_strips_customer(client: TestClient, auth_headers: dict):
    from app.main import create_app
    from app.dependencies import get_granted_scopes
    app = create_app()
    app.dependency_overrides[get_granted_scopes] = lambda: set()

    from fastapi.testclient import TestClient as TC
    c = TC(app)
    from tests.conftest import VALID_CREDENTIALS, TOKEN_ENDPOINT
    token_resp = c.post(TOKEN_ENDPOINT, data=VALID_CREDENTIALS)
    token = token_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}", "Toast-Restaurant-External-ID": "test"}

    resp = c.get("/orders/v2/ordersBulk?pageSize=20", headers=headers)
    assert resp.status_code == 200
    for order in resp.json():
        for check in order["checks"]:
            assert "customer" not in check


def test_bulk_missing_restaurant_header_returns_422(client: TestClient, auth_headers: dict):
    headers = {k: v for k, v in auth_headers.items() if k != "Toast-Restaurant-External-ID"}
    resp = client.get("/orders/v2/ordersBulk", headers=headers)
    assert resp.status_code == 422
