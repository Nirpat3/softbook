# Softbook Backup Summary (2026-05-09)

## Backup files created
- `app.py.bak-2026-05-09-core-trnx`
- `templates/dashboard.html.bak-2026-05-09-core-trnx`

## Core changes now working
- Reconciliation dashboard replaced with transaction workspace.
- Transaction list includes:
  - Date/time
  - Description
  - Reference
  - Debit/credit
  - Reconcile status
  - Account
  - Bank account
  - Vendor/customer
- Top filters:
  - Search
  - Date range
  - Vendor/customer
  - Bank account
  - Reconcile status
- View options:
  - List
  - Block
  - Grid
- Right-side profile drawer on transaction click:
  - Notes
  - Description override
  - Comment
  - Previous reconciliation history
- KPI dashboard cards:
  - Current balance
  - Reconciled count
  - Pending count
  - Attention-needed items with click-through
- Bank-specific top tabs (folder-like behavior) for filtered transactions.
- Last selected organization remembered in browser local storage (`softbook:last-org-id`).

## Backend hardening
- Added SQLite persistence (`softbook.db`) with tables:
  - `reconciliation_events`
  - `transaction_annotations`
- Added/updated API endpoints:
  - `GET /api/reconciliations/<org_id>`
  - `GET/PATCH /api/transaction-details/<org_id>/<bank_item_id>`
  - `GET /api/dashboard-summary/<org_id>`
  - `POST /api/reconcile` now persists to DB
  - `GET /api/bank-transactions/<org_id>` now pulls all authorised bank transactions

## Validation completed
- `python3 -m py_compile app.py reconciliation_engine.py` passed.
- Route map confirms new API endpoints are registered.
- SQLite schema confirmed.

## Remaining validations (requires live browser OAuth session)
- End-to-end UI flow against live Xero org data.
- Mark reconciled + notes save + history render under real tenant data.
- Dashboard attention click-through with live transactions.
