# RentCalc architecture and engineering notes

## Runtime
```mermaid
flowchart LR
    Browser --> Flask
    Flask --> Auth[Accounts and session checks]
    Flask --> Ledger[Household ledger]
    Flask --> Calculator[Allocation and billing]
    Ledger --> Finance[Budgets and recurring templates]
    Ledger --> Settlement[Net balances and transfer suggestions]
    Auth --> SQL[(SQLite or PostgreSQL)]
    Ledger --> SQL
    Finance --> SQL
    Flask --> Exports[PDF XLSX CSV]
```

## Data model
- Account owns guest-claimed households and calculation snapshots through a stable random ownership token.
- Household contains members, ledger entries, repayments and activity. Account access and invite tables manage collaboration.
- LedgerEntry stores amount in integer paise and a stable-ID allocation map; optional LedgerDetail stores meter/occupancy inputs.
- MonthlyBudget is unique per household and month. RecurringBill has unique month occurrence records. ImportBatch prevents a repeated normalized CSV batch.
- Original one-off calculation tables retain legacy floating-point storage for backward compatibility; new ledger uses integer paise.

## Financial invariants
Largest-remainder allocation ensures sum(shares) = total, including awkward fractional shares. The net formula is paid minus share plus sent repayments minus received repayments. Net balances sum to zero. Greedy matching largest creditors/debtors costs O(n log n) for the matching step; it does not claim globally minimum transfers.

## API surface
- GET /api/health, GET /api/session; POST /api/account/register, login, logout, join
- GET/POST /api/households; GET /api/households/:id
- POST /api/households/:id/expenses; PATCH/DELETE /api/households/:id/expenses/:entry
- POST /api/households/:id/repayments
- GET /api/households/:id/finance; POST budgets, bills, bills/generate, bills/:id/toggle, imports
- GET /api/households/:id/expenses.csv; GET sharing; POST invites; DELETE editors/:access
- POST /api/calculate; GET /api/history; GET /export/pdf/:id, /export/excel/:id, /export/tableau

Authenticated writes require session cookies and X-CSRF-Token; shared editor rights allow household-level edits, not personal identity impersonation. Invitation codes are stored as hashes and expire after 24 hours.

## Deployment checklist
1. Back up the target database and review existing schemas. The Alembic baseline is additive and deliberately has no destructive downgrade.
2. Set DATABASE_URL and a strong persistent SECRET_KEY in deployment configuration, never commit them.
3. Run python scripts/migrate.py against a staging database, then validate health and data ownership.
4. Use a Vercel preview environment with separate PostgreSQL database and verify real HTTPS origin handling.
5. Run Python tests, Chromium smoke and PostgreSQL smoke before release. Do not point a preview at production data.
6. Review remaining limitations: no automatic scheduler, no email recovery, no granular editor roles, no full backup/import format, bounded but unpaginated household payload, versioned additive Alembic baseline (legacy constraints and types require manual review), no OCR or bank integration. Production traffic and concurrency require further security and operational review.

## Interview discussion
Explain why fixed-point storage matters, how largest remainders conserve money, why transactions are the source of truth, why invitation tokens are hashed, how duplicate generation is prevented with unique keys, and the trade-off between client-side filtering of bounded data and server pagination. Describe implemented behavior rather than claiming optimization or deployment that has not been verified.
