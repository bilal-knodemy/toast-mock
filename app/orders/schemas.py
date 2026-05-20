from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class EntityRef(BaseModel):
    guid: str
    name: str


class ServerRef(BaseModel):
    guid: str
    firstName: str
    lastName: str


class Modifier(BaseModel):
    guid: str
    displayName: str
    price: float
    quantity: int


class Selection(BaseModel):
    guid: str
    itemGuid: str
    displayName: str
    price: float
    quantity: int
    tax: float
    voided: bool
    modifiers: list[Modifier] = Field(default_factory=list)


class Payment(BaseModel):
    guid: str
    type: str
    amount: float
    tipAmount: float


class AppliedDiscount(BaseModel):
    guid: str
    name: str
    discountAmount: float
    discount: EntityRef


class Customer(BaseModel):
    """Scope-gated: requires guest.pi:read"""

    firstName: str
    lastName: str
    phone: str
    email: str


class DeliveryInfo(BaseModel):
    """Scope-gated: requires delivery_info.address:read"""

    address1: str
    address2: Optional[str] = None
    city: str
    state: str
    zipCode: str


class Check(BaseModel):
    guid: str
    entityType: str = "Check"
    openedDate: datetime
    closedDate: Optional[datetime] = None
    amount: float
    taxAmount: float
    totalAmount: float
    selections: list[Selection] = Field(default_factory=list)
    payments: list[Payment] = Field(default_factory=list)
    appliedDiscounts: list[AppliedDiscount] = Field(default_factory=list)
    customer: Optional[Customer] = None


class Order(BaseModel):
    model_config = ConfigDict()

    guid: str
    entityType: str = "Order"
    openedDate: datetime
    closedDate: Optional[datetime] = None
    modifiedDate: datetime
    businessDate: str
    source: str
    voided: bool
    deleted: bool
    paymentStatus: str
    approvalStatus: str
    promisedDate: Optional[datetime] = None
    revenueCenter: EntityRef
    server: ServerRef
    diningOption: EntityRef
    checks: list[Check] = Field(default_factory=list)
    deliveryInfo: Optional[DeliveryInfo] = None
