from fastapi import FastAPI, Request, Depends, UploadFile, File, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from .db import init_db, get_session
from .models import Product, InventorySession, Location
from .routers import products as products_router
from .routers import inventory as inventory_router
from .routers import reports as reports_router
import os

app = FastAPI(title="BoutiKit (Inventaire)")

BASE_DIR = os.path.dirname(__file__)
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
static_dir = os.path.join(BASE_DIR, "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir, exist_ok=True)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

app.include_router(products_router.router)
app.include_router(inventory_router.router)
app.include_router(reports_router.router)

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
def home(request: Request, session: Session = Depends(get_session)):
    sessions = session.exec(select(InventorySession).order_by(InventorySession.id.desc())).all()
    return templates.TemplateResponse("home.html", {"request": request, "sessions": sessions})

@app.post("/new-session")
def new_session(name: str = Form(...), location: str | None = Form(None), session: Session = Depends(get_session)):
    loc_id = None
    if location:
        loc = session.exec(select(Location).where(Location.name == location)).first()
        if not loc:
            loc = Location(name=location)
            session.add(loc)
            session.commit()
            session.refresh(loc)
        loc_id = loc.id
    inv = InventorySession(name=name, location_id=loc_id)
    session.add(inv)
    session.commit()
    return RedirectResponse(url=f"/scan/{inv.id}", status_code=303)

@app.get("/scan/{session_id}", response_class=HTMLResponse)
def scan_page(session_id: int, request: Request, session: Session = Depends(get_session)):
    inv = session.get(InventorySession, session_id)
    if not inv:
        return RedirectResponse("/")
    return templates.TemplateResponse("scan.html", {"request": request, "session_id": session_id})

@app.get("/products", response_class=HTMLResponse)
def products_page(request: Request, q: str | None = None, session: Session = Depends(get_session)):
    stmt = select(Product)
    if q:
        like = f"%{q}%"
        stmt = stmt.where((Product.name.ilike(like)) | (Product.barcode.ilike(like)))
    prods = session.exec(stmt).all()
    return templates.TemplateResponse("products.html", {"request": request, "products": prods, "q": q or ""})
