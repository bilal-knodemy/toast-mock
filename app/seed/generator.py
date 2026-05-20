from __future__ import annotations

import random
import uuid
from datetime import datetime, timedelta, timezone

from faker import Faker

from ..orders.schemas import (
    AppliedDiscount,
    Check,
    Customer,
    DeliveryInfo,
    EntityRef,
    Modifier,
    Order,
    Payment,
    Selection,
    ServerRef,
)

_SOURCES = ["In Store", "Delivery", "Pickup"]
_PAYMENT_TYPES = ["CASH", "CREDIT", "GIFT_CARD"]
_PAYMENT_STATUSES = ["PAID", "OPEN", "CLOSED"]
_APPROVAL_STATUSES = ["APPROVED", "NEEDS_APPROVAL"]
_MENU_ITEMS = [
    ("Burger", 12.99),
    ("Fries", 3.99),
    ("Salad", 9.99),
    ("Steak", 24.99),
    ("Pasta", 14.99),
    ("Wine", 8.99),
    ("Beer", 5.99),
    ("Dessert", 6.99),
    ("Coffee", 3.49),
    ("Sandwich", 10.99),
    ("Soup", 7.49),
    ("Pizza", 15.99),
]
_DISCOUNT_NAMES = ["Happy Hour", "Employee Discount", "Loyalty Reward", "10% Off", "Weekend Special"]
_MODIFIER_NAMES = ["Extra Cheese", "No Onions", "Extra Sauce", "Gluten Free", "Add Bacon", "Light Ice"]


def make_orders(count: int = 50, seed: int = 42) -> list[Order]:
    """Generate `count` realistic fake orders with a fixed random seed."""
    fake = Faker()
    Faker.seed(seed)
    random.seed(seed)

    # Fixed reference data so guids are stable across calls with the same seed
    dining_options = [
        EntityRef(guid=str(uuid.UUID(int=1)), name="Dine In"),
        EntityRef(guid=str(uuid.UUID(int=2)), name="Take Out"),
        EntityRef(guid=str(uuid.UUID(int=3)), name="Delivery"),
    ]
    revenue_centers = [
        EntityRef(guid=str(uuid.UUID(int=4)), name="Main Dining"),
        EntityRef(guid=str(uuid.UUID(int=5)), name="Bar"),
        EntityRef(guid=str(uuid.UUID(int=6)), name="Patio"),
    ]

    base_date = datetime(2026, 5, 20, 12, 0, 0, tzinfo=timezone.utc)
    orders: list[Order] = []

    for _ in range(count):
        opened = base_date - timedelta(
            days=random.randint(0, 90),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        is_closed = random.random() > 0.1
        closed = opened + timedelta(minutes=random.randint(20, 120)) if is_closed else None
        modified = closed if closed else opened + timedelta(minutes=random.randint(1, 10))
        business_date = opened.strftime("%Y%m%d")
        source = random.choice(_SOURCES)

        checks = [
            _make_check(fake, opened, closed, is_closed)
            for _ in range(random.randint(1, 2))
        ]

        orders.append(
            Order(
                guid=str(uuid.uuid4()),
                openedDate=opened,
                closedDate=closed,
                modifiedDate=modified,
                businessDate=business_date,
                source=source,
                voided=random.random() < 0.03,
                deleted=random.random() < 0.02,
                paymentStatus=random.choice(_PAYMENT_STATUSES) if is_closed else "OPEN",
                approvalStatus=random.choice(_APPROVAL_STATUSES),
                revenueCenter=random.choice(revenue_centers),
                server=ServerRef(
                    guid=str(uuid.uuid4()),
                    firstName=fake.first_name(),
                    lastName=fake.last_name(),
                ),
                diningOption=random.choice(dining_options),
                checks=checks,
                deliveryInfo=DeliveryInfo(
                    address1=fake.street_address(),
                    city=fake.city(),
                    state=fake.state_abbr(),
                    zipCode=fake.zipcode(),
                ) if source == "Delivery" else None,
            )
        )

    return orders


def _make_check(fake: Faker, opened: datetime, closed: datetime | None, is_closed: bool) -> Check:
    num_items = random.randint(1, 5)
    selections: list[Selection] = []
    subtotal = 0.0

    for _ in range(num_items):
        item_name, item_price = random.choice(_MENU_ITEMS)
        qty = random.randint(1, 3)
        tax = round(item_price * qty * 0.08, 2)
        selections.append(
            Selection(
                guid=str(uuid.uuid4()),
                itemGuid=str(uuid.uuid4()),
                displayName=item_name,
                price=item_price,
                quantity=qty,
                tax=tax,
                voided=random.random() < 0.05,
                modifiers=_make_modifiers() if random.random() > 0.7 else [],
            )
        )
        subtotal += item_price * qty

    tax_amount = round(subtotal * 0.08, 2)
    tip = round(subtotal * random.uniform(0.0, 0.25), 2) if is_closed else 0.0
    total = round(subtotal + tax_amount + tip, 2)

    discounts: list[AppliedDiscount] = []
    if random.random() < 0.3:
        disc_name = random.choice(_DISCOUNT_NAMES)
        disc_amount = round(subtotal * random.uniform(0.05, 0.20), 2)
        discounts.append(
            AppliedDiscount(
                guid=str(uuid.uuid4()),
                name=disc_name,
                discountAmount=disc_amount,
                discount=EntityRef(guid=str(uuid.uuid4()), name=disc_name),
            )
        )
        total = max(0.0, round(total - disc_amount, 2))

    payments: list[Payment] = []
    if is_closed:
        payments.append(
            Payment(
                guid=str(uuid.uuid4()),
                type=random.choice(_PAYMENT_TYPES),
                amount=round(subtotal + tax_amount, 2),
                tipAmount=tip,
            )
        )

    return Check(
        guid=str(uuid.uuid4()),
        openedDate=opened,
        closedDate=closed,
        amount=round(subtotal, 2),
        taxAmount=tax_amount,
        totalAmount=total,
        selections=selections,
        payments=payments,
        appliedDiscounts=discounts,
        customer=Customer(
            firstName=fake.first_name(),
            lastName=fake.last_name(),
            phone=fake.phone_number(),
            email=fake.email(),
        ),
    )


def _make_modifiers() -> list[Modifier]:
    return [
        Modifier(
            guid=str(uuid.uuid4()),
            displayName=random.choice(_MODIFIER_NAMES),
            price=random.choice([0.0, 0.50, 1.00]),
            quantity=1,
        )
        for _ in range(random.randint(1, 2))
    ]
