from typing import Optional
from datetime import datetime, timezone
from sqlmodel import SQLModel, Field, Relationship

def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    barcode: str = Field(index=True, unique=True)
    name: str
    category: Optional[str] = None
    price_ht: Optional[float] = 0.0
    tva: Optional[float] = 0.2
    cost: Optional[float] = 0.0

class Location(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str

class Stock(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id")
    location_id: int = Field(foreign_key="location.id")
    qty: float = 0.0

class InventorySession(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    location_id: Optional[int] = Field(default=None, foreign_key="location.id")
    status: str = "open"  # open/closed
    created_at: datetime = Field(default_factory=utcnow)
    user_id: Optional[int] = None

class InventoryLine(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="inventorysession.id")
    product_id: int = Field(foreign_key="product.id")
    counted_qty: float = 0.0
    previous_qty: float = 0.0
    delta: float = 0.0
    scanned_at: datetime = Field(default_factory=utcnow)
    user_id: Optional[int] = None

class StockMove(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id")
    from_loc: Optional[int] = Field(default=None)
    to_loc: Optional[int] = Field(default=None)
    qty: float = 0.0
    type: str = "adjustment"
    reason: Optional[str] = None
    created_at: datetime = Field(default_factory=utcnow)
    user_id: Optional[int] = None
