from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from ..dependencies import get_granted_scopes, require_auth, require_restaurant_header
from .filters import build_link_header, filter_orders, paginate
from .schemas import Order

router = APIRouter()


def _apply_scope_filter(order: Order, scopes: set[str]) -> dict:
    """Serialize order to dict and strip scope-gated fields not covered by granted scopes."""
    data = order.model_dump(mode="json")
    if "guest.pi:read" not in scopes:
        for check in data.get("checks", []):
            check.pop("customer", None)
    if "delivery_info.address:read" not in scopes:
        data.pop("deliveryInfo", None)
    return data


@router.get("/orders/v2/orders")
def list_order_guids(
    start_date: Optional[datetime] = Query(None, alias="startDate"),
    end_date: Optional[datetime] = Query(None, alias="endDate"),
    _token: str = Depends(require_auth),
    _restaurant: str = Depends(require_restaurant_header),
) -> list[str]:
    """Return a list of order GUIDs filtered by startDate/endDate.

    This matches the tap-toast client's expected behaviour: it fetches GUIDs here,
    then calls GET /orders/v2/orders/{guid} for each one individually.
    """
    from ..seed.data import ORDERS

    filtered = filter_orders(ORDERS, start_date, end_date)
    return [o.guid for o in filtered]


@router.get("/orders/v2/orders/{guid}")
def get_order(
    guid: str,
    _token: str = Depends(require_auth),
    _restaurant: str = Depends(require_restaurant_header),
    scopes: set[str] = Depends(get_granted_scopes),
) -> dict:
    """Retrieve a single order by GUID."""
    from ..seed.data import ORDERS_BY_GUID

    order = ORDERS_BY_GUID.get(guid)
    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Order {guid!r} not found")
    return _apply_scope_filter(order, scopes)


@router.get("/orders/v2/ordersBulk")
def get_orders_bulk(
    request: Request,
    response: Response,
    start_date: Optional[datetime] = Query(None, alias="startDate"),
    end_date: Optional[datetime] = Query(None, alias="endDate"),
    business_date: Optional[str] = Query(None, alias="businessDate"),
    page_size: int = Query(100, alias="pageSize", ge=1, le=100),
    page: int = Query(1, ge=1),
    _token: str = Depends(require_auth),
    _restaurant: str = Depends(require_restaurant_header),
    scopes: set[str] = Depends(get_granted_scopes),
) -> list[dict]:
    """Retrieve multiple orders with optional date filtering and pagination.

    Pagination links are returned in the Link response header (RFC 5988).
    Maximum 100 orders per page (Toast API limit).
    """
    from ..seed.data import ORDERS

    filtered = filter_orders(ORDERS, start_date, end_date, business_date)
    page_items, total_pages, _ = paginate(filtered, page, page_size)

    # Build Link header preserving all query params except 'page'
    query_params: dict = {}
    if start_date:
        query_params["startDate"] = start_date.isoformat()
    if end_date:
        query_params["endDate"] = end_date.isoformat()
    if business_date:
        query_params["businessDate"] = business_date
    query_params["pageSize"] = page_size

    base_url = str(request.url).split("?")[0]
    response.headers["Link"] = build_link_header(base_url, page, total_pages, query_params)

    return [_apply_scope_filter(o, scopes) for o in page_items]
