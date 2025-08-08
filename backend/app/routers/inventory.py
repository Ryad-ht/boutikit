from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
from ..db import get_session
from ..models import Product, InventorySession, InventoryLine, Stock, Location

router = APIRouter(prefix="/inventory", tags=["inventory"])

class ScanPayload(BaseModel):
    barcode: str
    qty: float | None = 1
    location_id: int | None = None

@router.post("/sessions")
def create_session(name: str, location_id: int | None = None, session: Session = Depends(get_session)):
    inv = InventorySession(name=name, location_id=location_id)
    session.add(inv)
    session.commit()
    session.refresh(inv)
    return inv

@router.get("/sessions")
def list_sessions(session: Session = Depends(get_session)):
    return session.exec(select(InventorySession).order_by(InventorySession.id.desc())).all()

@router.post("/{session_id}/scan")
def scan_barcode(session_id: int, payload: ScanPayload, session: Session = Depends(get_session)):
    inv = session.get(InventorySession, session_id)
    if not inv or inv.status != "open":
        raise HTTPException(404, "Session not found or closed")
    product = session.exec(select(Product).where(Product.barcode == payload.barcode)).first()
    if not product:
        # create placeholder product
        product = Product(barcode=payload.barcode, name=f"Produit {payload.barcode}")
        session.add(product)
        session.commit()
        session.refresh(product)
    loc_id = payload.location_id or inv.location_id
    if not loc_id:
        # ensure there is a default location
        loc = session.exec(select(Location).where(Location.name == "Général")).first()
        if not loc:
            loc = Location(name="Général")
            session.add(loc)
            session.commit()
            session.refresh(loc)
        loc_id = loc.id
    stock = session.exec(select(Stock).where((Stock.product_id == product.id) & (Stock.location_id == loc_id))).first()
    previous_qty = stock.qty if stock else 0.0
    counted_qty = (payload.qty or 1) + previous_qty
    delta = counted_qty - previous_qty
    line = InventoryLine(
        session_id=inv.id,
        product_id=product.id,
        counted_qty=counted_qty,
        previous_qty=previous_qty,
        delta=delta,
    )
    if not stock:
        stock = Stock(product_id=product.id, location_id=loc_id, qty=counted_qty)
        session.add(stock)
    else:
        stock.qty = counted_qty
    session.add(line)
    session.commit()
    session.refresh(line)
    return {"line_id": line.id, "product": product, "counted_qty": counted_qty}

@router.post("/{session_id}/close")
def close_session(session_id: int, session: Session = Depends(get_session)):
    inv = session.get(InventorySession, session_id)
    if not inv or inv.status != "open":
        raise HTTPException(404, "Session not found or already closed")
    inv.status = "closed"
    session.add(inv)
    session.commit()
    return {"status": "closed", "session_id": inv.id}
