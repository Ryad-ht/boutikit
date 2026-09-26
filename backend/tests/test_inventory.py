import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine, select
from sqlmodel.pool import StaticPool

from app.db import get_session
from app.main import app
from app.models import Location, Product, Stock


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def add_stock(session, barcode, qty):
    loc = Location(name="Réserve")
    product = Product(barcode=barcode, name="Stylo")
    session.add(loc)
    session.add(product)
    session.commit()
    session.add(Stock(product_id=product.id, location_id=loc.id, qty=qty))
    session.commit()
    return loc, product


def test_scan_counts_within_session_and_computes_gap(client, session):
    loc, _ = add_stock(session, "123", 10)
    inv = client.post("/inventory/sessions", params={"name": "Mars", "location_id": loc.id}).json()

    client.post(f"/inventory/{inv['id']}/scan", json={"barcode": "123", "qty": 3})
    data = client.post(f"/inventory/{inv['id']}/scan", json={"barcode": "123", "qty": 4}).json()

    assert data["previous_qty"] == 10
    assert data["counted_qty"] == 7
    assert data["delta"] == -3


def test_stock_is_only_updated_when_session_closes(client, session):
    loc, product = add_stock(session, "123", 10)
    inv = client.post("/inventory/sessions", params={"name": "Mars", "location_id": loc.id}).json()
    client.post(f"/inventory/{inv['id']}/scan", json={"barcode": "123", "qty": 7})

    stock = session.exec(select(Stock).where(Stock.product_id == product.id)).one()
    assert stock.qty == 10

    assert client.post(f"/inventory/{inv['id']}/close").json()["status"] == "closed"
    session.refresh(stock)
    assert stock.qty == 7


def test_scan_rejected_on_closed_session(client):
    inv = client.post("/inventory/sessions", params={"name": "Mars"}).json()
    client.post(f"/inventory/{inv['id']}/close")
    resp = client.post(f"/inventory/{inv['id']}/scan", json={"barcode": "123"})
    assert resp.status_code == 404


def test_csv_import_updates_existing_barcode(client, session):
    csv1 = "barcode,name,price_ht\n111,Cahier,2.5\n,Sans code,1\n"
    csv2 = "barcode,name,price_ht\n111,Cahier A4,3\n"
    r1 = client.post("/products/import", files={"file": ("p.csv", csv1, "text/csv")}).json()
    r2 = client.post("/products/import", files={"file": ("p.csv", csv2, "text/csv")}).json()

    assert r1 == {"imported": 1, "created": 1, "updated": 0, "skipped": 1}
    assert r2["updated"] == 1
    products = session.exec(select(Product)).all()
    assert len(products) == 1
    assert products[0].name == "Cahier A4"
    assert products[0].price_ht == 3


def test_html_pages_render(client):
    assert client.get("/").status_code == 200
    assert client.get("/products").status_code == 200
    resp = client.post("/new-session", data={"name": "Avril", "location": "Réserve"}, follow_redirects=False)
    assert resp.status_code == 303
    assert client.get(resp.headers["location"]).status_code == 200
