"""Module-level seed data — generated once at import time with a fixed random seed.

Both ORDERS (list) and ORDERS_BY_GUID (dict) are available for use by routers.
"""

from ..config import get_settings
from ..orders.schemas import Order
from .generator import make_orders

_settings = get_settings()

ORDERS: list[Order] = make_orders(
    count=_settings.seed_order_count,
    seed=_settings.seed_random_seed,
)

ORDERS_BY_GUID: dict[str, Order] = {o.guid: o for o in ORDERS}
