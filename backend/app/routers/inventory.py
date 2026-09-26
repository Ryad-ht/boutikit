from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
from ..db import get_session
from ..models import Product, InventorySession, InventoryLine, Stock, Location

router = APIRouter(prefix="/inventory", tags=["inventory"])

DEFAULT_LOCATION = "Général"


class ScanPayload(BaseModel):
    barcode: str
    qty: float | None = 1


def resolve_location_id(session: Session, inv: InventorySession) -> int:
    """Emplacement de la session, ou l'emplacement par défaut s'il n'y en a pas."""
    if inv.location_id:
        return inv.location_id
    loc = session.exec(select(Location).where(Location.name == DEFAULT_LOCATION)).first()
    if not loc:
        loc = Location(name=DEFAULT_LOCATION)
        session.add(loc)
        session.commit()
        session.refresh(loc)
    return loc.id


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
    """Compte un article pendant l'inventaire.

    Le stock n'est pas modifié pendant le comptage : chaque produit a une seule
    ligne par session, avec la quantité théorique (previous_qty), la quantité
    comptée (counted_qty) et l'écart (delta). Le stock est mis à jour à la clôture.
    """
    inv = session.get(InventorySession, session_id)
    if not inv or inv.status != "open":
        raise HTTPException(404, "Session not found or closed")
    qty = payload.qty if payload.qty is not None else 1
    if qty <= 0:
        raise HTTPException(400, "Quantity must be positive")

    product = session.exec(select(Product).where(Product.barcode == payload.barcode)).first()
    if not product:
        # produit inconnu : on crée une fiche provisoire à compléter plus tard
        product = Product(barcode=payload.barcode, name=f"Produit {payload.barcode}")
        session.add(product)
        session.commit()
        session.refresh(product)

    line = session.exec(
        select(InventoryLine).where(
            (InventoryLine.session_id == inv.id) & (InventoryLine.product_id == product.id)
        )
    ).first()
    if not line:
        loc_id = resolve_location_id(session, inv)
        stock = session.exec(
            select(Stock).where((Stock.product_id == product.id) & (Stock.location_id == loc_id))
        ).first()
        line = InventoryLine(
            session_id=inv.id,
            product_id=product.id,
            previous_qty=stock.qty if stock else 0.0,
            counted_qty=0.0,
        )
    line.counted_qty += qty
    line.delta = line.counted_qty - line.previous_qty
    session.add(line)
    session.commit()
    session.refresh(line)
    return {
        "line_id": line.id,
        "product": product,
        "counted_qty": line.counted_qty,
        "previous_qty": line.previous_qty,
        "delta": line.delta,
    }


@router.post("/{session_id}/close")
def close_session(session_id: int, session: Session = Depends(get_session)):
    """Clôture la session et remplace le stock par les quantités comptées."""
    inv = session.get(InventorySession, session_id)
    if not inv or inv.status != "open":
        raise HTTPException(404, "Session not found or already closed")
    loc_id = resolve_location_id(session, inv)
    lines = session.exec(select(InventoryLine).where(InventoryLine.session_id == inv.id)).all()
    for line in lines:
        stock = session.exec(
            select(Stock).where((Stock.product_id == line.product_id) & (Stock.location_id == loc_id))
        ).first()
        if stock:
            stock.qty = line.counted_qty
        else:
            stock = Stock(product_id=line.product_id, location_id=loc_id, qty=line.counted_qty)
        session.add(stock)
    inv.status = "closed"
    session.add(inv)
    session.commit()
    return {"status": "closed", "session_id": inv.id, "lines": len(lines)}
