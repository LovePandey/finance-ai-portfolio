# WerkOS — Betriebscockpit (demo)

Portfolio-grade prototype of WerkOS: vertical SaaS + embedded finance for the
German Handwerk. FastAPI backend with a seeded synthetic tenant base, a React
dashboard styled as a German engineering drawing (dark steel, safety orange,
DIN title block, tripwire lamps), and the cash-flow-forecast underwriting
engine described as the product's moat feature.

This is a demo/prototype: seeded data + statistical modeling, no real banking,
payments, or KYC integration.

## Run it

Backend:
```
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000
```
First run seeds `werkos.db` (SQLite) with ~12 synthetic Handwerk tenants.
Set `WERKOS_RESEED=1` to force a reseed.

Frontend:
```
cd frontend
npm install
npm run dev
```
Open http://127.0.0.1:5173 (backend must be running on :8000).

## What it shows

- **Workflow wedge**: jobs and e-invoicing-flagged invoices per tenant.
- **Payments**: Pay-by-Bank vs manual Überweisung, with a reconciliation
  queue for unmatched manual transfers.
- **Financing**: a 13-week cash-inflow forecast (trailing average + trend +
  trade seasonality) feeding an underwriting risk score and offer terms.
- **Tripwires**: the three platform health thresholds from the strategy doc —
  payments attach, acquired-base retention, blended CAC payback — computed
  live from the seeded tenant base, not hardcoded.

See `backend/app/seed.py` and `backend/app/services/` for the modeling
assumptions (tagged inline).
