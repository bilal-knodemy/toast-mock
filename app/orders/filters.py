from datetime import datetime
from typing import Optional

from .schemas import Order


def filter_orders(
    orders: list[Order],
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    business_date: Optional[str] = None,
) -> list[Order]:
    """Filter orders by businessDate OR startDate/endDate range on openedDate."""
    result = orders
    if business_date:
        result = [o for o in result if o.businessDate == business_date]
    else:
        if start_date:
            # Make start_date timezone-aware if necessary for comparison
            sd = _ensure_aware(start_date)
            result = [o for o in result if o.openedDate >= sd]
        if end_date:
            ed = _ensure_aware(end_date)
            result = [o for o in result if o.openedDate <= ed]
    return result


def _ensure_aware(dt: datetime) -> datetime:
    """Attach UTC timezone to a naive datetime so it compares with aware datetimes."""
    if dt.tzinfo is None:
        from datetime import timezone

        return dt.replace(tzinfo=timezone.utc)
    return dt


def paginate(
    items: list,
    page: int,
    page_size: int,
) -> tuple[list, int, int]:
    """Paginate a list.

    Returns (page_items, total_pages, total_count).
    page_size is hard-capped at 100 per Toast spec.
    """
    page_size = min(page_size, 100)
    total = len(items)
    total_pages = max(1, (total + page_size - 1) // page_size)
    start = (page - 1) * page_size
    end = start + page_size
    return items[start:end], total_pages, total


def build_link_header(
    base_url: str,
    page: int,
    total_pages: int,
    query_params: dict,
) -> str:
    """Build RFC 5988 Link header string for pagination.

    Preserves all original query params, only varying `page`.
    No rel="last" is included (matching real Toast API behaviour).
    """

    def url(p: int) -> str:
        params = {**query_params, "page": p}
        qs = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{base_url}?{qs}"

    parts = [f'<{url(1)}>; rel="first"', f'<{url(page)}>; rel="self"']
    if page > 1:
        parts.append(f'<{url(page - 1)}>; rel="prev"')
    if page < total_pages:
        parts.append(f'<{url(page + 1)}>; rel="next"')
    return ", ".join(parts)
