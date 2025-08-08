from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlmodel import SQLModel, Session, select
from ..db import get_session
from ..models import Product
import csv, io

router = APIRouter(prefix="/products", tags=["products"])

@router.get("")
def list_products(q: str | None = None, session: Session = Depends(get_session)):
    stmt = select(Product)
    if q:
        q_like = f"%{q}%"
        stmt = stmt.where((Product.name.ilike(q_like)) | (Product.barcode.ilike(q_like)))
    return session.exec(stmt).all()

@router.post("")
def create_product(product: Product, session: Session = Depends(get_session)):
    session.add(product)
    session.commit()
    session.refresh(product)
    return product

@router.post("/import")
async def import_products(file: UploadFile = File(...), session: Session = Depends(get_session)):
    if not file.filename.endswith((".csv", ".txt")):
        raise HTTPException(400, "Provide a CSV file.")
    content = await file.read()
    text = content.decode("utf-8", errors="ignore")
    reader = csv.DictReader(io.StringIO(text))
    count = 0
    for row in reader:
        product = Product(
            barcode=row.get("barcode") or row.get("ean") or "",
            name=row.get("name") or row.get("label") or "Sans nom",
            category=row.get("category") or None,
            price_ht=float(row.get("price_ht") or row.get("price") or 0) if row.get("price_ht") or row.get("price") else 0.0,
            tva=float(row.get("tva") or 0.2),
            cost=float(row.get("cost") or 0.0),
        )
        session.add(product)
        count += 1
    session.commit()
    return {"imported": count}
