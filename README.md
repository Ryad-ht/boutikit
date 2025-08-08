# BoutiKit (Inventaire léger)

Inventaire pour petits magasins (PC + smartphone), scan caméra (ZXing), FastAPI + SQLite, HTMX + Tailwind.

## Démarrage rapide
```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Ouvrir: http://127.0.0.1:8000/

## Fonctionnalités MVP
- Sessions d'inventaire (création, scan, clôture)
- Scan caméra via navigateur (ZXing, getUserMedia)
- Produits (liste, recherche, import CSV)
- Export CSV des lignes d'inventaire

## Import CSV
Colonnes recommandées: `barcode,name,category,price_ht,tva,cost`

## Docker
```bash
cd backend
docker build -t boutikit .
docker run -p 8000:8000 boutikit
```

## À venir
- Rôles utilisateurs, alertes stock bas, inventaire tournant, mode offline (PWA)
