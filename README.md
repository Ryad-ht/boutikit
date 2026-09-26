# BoutiKit (Inventaire léger)

![tests](https://github.com/Ryad-ht/boutikit/actions/workflows/tests.yml/badge.svg)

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

## Comment fonctionne un inventaire
1. On crée une session (avec un lieu, ex. « Réserve »).
2. Chaque scan ajoute 1 (ou la quantité saisie) au **compté** du produit pour cette session.
3. L'écart est calculé en direct : `écart = compté − stock théorique`.
4. À la clôture, le stock du lieu est remplacé par les quantités comptées.

## Tests
```bash
cd backend
pip install -r requirements.txt -r requirements-dev.txt
pytest -q
```

## Import CSV
Colonnes recommandées: `barcode,name,category,price_ht,tva,cost`.
Un code-barres déjà connu met à jour le produit existant (pas de doublon). Les lignes sans code-barres sont ignorées.

## Docker
```bash
cd backend
docker build -t boutikit .
docker run -p 8000:8000 boutikit
```

## À venir
- Rôles utilisateurs, alertes stock bas, inventaire tournant, mode offline (PWA)
