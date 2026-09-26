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
    created = updated = skipped = 0
    for row in reader:
        barcode = (row.get("barcode") or row.get("ean") or "").strip()
        if not barcode:
            skipped += 1
            continue
        try:
            price = float(row.get("price_ht") or row.get("price") or 0)
            tva = float(row.get("tva") or 0.2)
            cost = float(row.get("cost") or 0)
        except ValueError:
            skipped += 1
            continue
        # un code-barres = un produit : on met à jour au lieu de créer un doublon
        product = session.exec(select(Product).where(Product.barcode == barcode)).first()
        if product:
            updated += 1
        else:
            product = Product(barcode=barcode)
            created += 1
        product.name = row.get("name") or row.get("label") or product.name or "Sans nom"
        product.category = row.get("category") or product.category
        product.price_ht = price
        product.tva = tva
        product.cost = cost
        session.add(product)
    session.commit()
    return {"imported": created + updated, "created": created, "updated": updated, "skipped": skipped}
