from fastapi import APIRouter, Depends, Response
from sqlmodel import Session, select
import csv, io
from ..db import get_session
from ..models import InventoryLine, InventorySession, Product

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/inventory/{session_id}/csv")
def inventory_csv(session_id: int, session: Session = Depends(get_session)):
    lines = session.exec(select(InventoryLine).where(InventoryLine.session_id == session_id)).all()
    si = io.StringIO()
    writer = csv.writer(si)
    writer.writerow(["product_id", "barcode", "name", "counted_qty", "previous_qty", "delta", "scanned_at"])
    for l in lines:
        p = session.get(Product, l.product_id)
        writer.writerow([l.product_id, p.barcode if p else "", p.name if p else "", l.counted_qty, l.previous_qty, l.delta, l.scanned_at])
    output = si.getvalue().encode("utf-8")
    return Response(content=output, media_type="text/csv")
