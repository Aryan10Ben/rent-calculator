# RentCalc 2.0

A household finance application for roommates to split rent and bills, manage shared expenses, track repayments and plan monthly spending.

**Stack:** Python · Flask · SQLAlchemy · PostgreSQL / SQLite · HTML / CSS / JavaScript · Alembic · GitHub Actions · Playwright

[**Live RentCalc application →**](https://rent-calculator-nine.vercel.app/dashboard) · [**Sample-data demo**](https://rentcalc-demo.vercel.app) · [**Source and PR**](https://github.com/Aryan10Ben/rent-calculator/pull/1) · [**Passing CI**](https://github.com/Aryan10Ben/rent-calculator/actions/runs/46185112953) · [**Live API smoke test**](https://github.com/Aryan10Ben/rent-calculator/actions/runs/46185327212)

RentCalc 2.0 runs on Vercel with a dedicated Neon PostgreSQL database (Alembic revision `20261129_0001`). The live health endpoint, page routes, JavaScript and CSS assets returned HTTP 200; a public HTTPS smoke test independently verified guest ledger writes and session isolation. The separate sample-data demo is browser-local and does not connect to the backend. The full v2 source is on `feat/rentcalc-v2-foundation` under review in PR #1; the default `main` branch retains the original application until release.

## What it does

| Module | Features |
| --- | --- |
| Dashboard | Household selection, personal balances, total expenses, outstanding payments, category and monthly spending |
| Expense ledger | Dated and categorized expenses, payer and participant selection, search, filters, editing and deletion |
| Splitting engine | Equal, percentage, weighted, exact-amount and occupancy × room-weight allocations |
| Rent and utilities | Occupancy-aware rent, electricity meter readings, unit tariff and fixed charges |
| Settlements | Exact net balances, greedy transfer suggestions, logged repayments |
| Planning | Monthly budgets, recurring templates, manual duplicate-safe monthly bill generation |
| Data tools | Validated CSV preview/import, summary export, one-off calculation PDF/Excel exports |
| Collaboration | Account registration/login, one-time household invitations, owner/editor access and revocation |
| Activity | Before/after expense snapshots |

The interface is responsive and uses local CSS and JavaScript rather than external styling CDNs. Reference-informed features were independently implemented after studying SplitPro and Spliit.

## Run locally

```bash
git clone https://github.com/Aryan10Ben/rent-calculator.git
cd rent-calculator
git checkout feat/rentcalc-v2-foundation
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set a stable random `SECRET_KEY` in `.env` for persistent guest sessions. For a migration-backed local setup, set `DATABASE_URL` to an absolute SQLite path (e.g. `sqlite:////absolute/path/rentcalc.db`), so both Flask and Alembic use the same file.

```bash
python scripts/migrate.py
python -m api.index
```

Open http://localhost:5001/dashboard. Other routes: `/` (quick calculator), `/history`, `/account`.

## How it works

```mermaid
flowchart LR
    UI[Responsive browser UI] --> Flask
    Flask --> Auth[Account and household access]
    Flask --> Ledger[Expense and repayment ledger]
    Flask --> Calc[Allocation engine]
    Ledger --> Net[Net balances and settlement]
    Ledger --> Finance[Budget and recurring tools]
    Ledger --> DB[(PostgreSQL or SQLite)]
    Auth --> DB
    Finance --> DB
```

New household financial records use integer paise. Largest-remainder allocation ensures shares sum to the exact expense total. Settlement computes paid minus allocated share plus repayments sent minus repayments received. Greedy creditor/debtor matching proposes transfers without moving real money or claiming globally minimum transfer count.

Guest registration transfers the current browser's owned records to a new account. A household owner may invite editors using single-use codes expiring after 24 hours. Editors can modify shared expenses; selecting a roommate in the UI changes the balance perspective, not authorization identity.

## CSV format

```csv
date,label,category,payer,amount
2026-11-01,November rent,Rent,Alice,15000.00
2026-11-10,Electricity,Electricity,Bob,1000.00
```

Payer names must match household members. Import is equal-split, previewed and confirmed before saving. Repeated normalized batches are rejected. CSV export is a summary, not a full-fidelity backup.

## Tests

```bash
python -m unittest discover -v
pip install playwright
playwright install chromium
python scripts/browser_smoke.py
```

GitHub Actions includes SQLite unit/integration tests, JavaScript syntax checks, Chromium workflows and a disposable PostgreSQL service smoke test. The CI runs and commits are linked from [PR #1](https://github.com/Aryan10Ben/rent-calculator/pull/1).

## Deployment

**Production:** https://rent-calculator-nine.vercel.app/dashboard  
**Health check:** https://rent-calculator-nine.vercel.app/api/health  
**Hosting:** Vercel (Flask) + Neon PostgreSQL 16. Credentials are stored in Vercel environment variables, not the repository.


Use a separate staging PostgreSQL database, a stable strong `SECRET_KEY`, `DATABASE_URL` and optional exact HTTPS `PUBLIC_ORIGIN`. Apply the frozen Alembic baseline with `python scripts/migrate.py` before deploying. Vercel does not auto-create the production schema. Back up and review existing database types/constraints before migrating; the baseline preserves existing tables and rejects missing expected columns.

See [architecture, API and release checklist](https://github.com/Aryan10Ben/rent-calculator/blob/feat/rentcalc-v2-foundation/docs/ARCHITECTURE.md) for details.

## Known limitations

- INR only; flat electricity tariff; occupancy weights redistribute the full bill rather than applying vacancy discounts.
- Recurring bills are generated manually for a selected month; no background scheduler.
- No email verification, account recovery, granular transaction roles or production-grade distributed rate limiting.
- Legacy one-off calculation storage still uses floats; new household ledger uses integer paise. PDF built-in fonts have limited Unicode coverage.
- Household payloads are bounded but not server-paginated; activity snapshots are not a tamper-proof audit trail.
- Receipt OCR, bank integration, preference-based room assignment and full-fidelity backup are not implemented.
- The full backend and standalone demo are deployed. The dedicated new database was initialized from the reviewed baseline; an existing production database has not been migrated. The public live smoke test passed guest household creation, exact allocation, expense deletion and cross-session isolation. Live account registration and the remaining financial workflows were tested in CI against disposable local services, not exhaustively on production.

## Engineering references

- [Architecture and API](https://github.com/Aryan10Ben/rent-calculator/blob/feat/rentcalc-v2-foundation/docs/ARCHITECTURE.md)
- [Source-level UI review](https://github.com/Aryan10Ben/rent-calculator/blob/feat/rentcalc-v2-foundation/docs/UI_REFERENCE_REVIEW.md)
- [Implementation prompt and checkpoints](https://github.com/Aryan10Ben/rent-calculator/blob/feat/rentcalc-v2-foundation/docs/IMPLEMENTATION_PROMPT.md)
- [Spliit](https://github.com/spliit-app/spliit) and [SplitPro](https://github.com/oss-apps/split-pro)
