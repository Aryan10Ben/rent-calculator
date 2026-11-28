# RentCalc 2.0 — Master engineering implementation prompt

Act as a senior Python/Flask full-stack engineer. Maintain the existing Flask, SQLAlchemy, SQLite/PostgreSQL, HTML/JS and Vercel architecture unless an evidence-backed ADR justifies a change. Work on a feature branch; do not merge or deploy production without review.

## Research and design
Review Spliit (https://github.com/spliit-app/spliit, MIT), SplitPro (https://github.com/oss-apps/split-pro, MIT), EvenSplit (https://github.com/Sreenivas-Sadhu-Prabhakara/evensplit), and fair rent research (https://doi.org/10.1145/2940716.2940724). Study behavior, allocation invariants and UX; implement original code. Verify licenses and retain notices if code is reused. Do not copy assets or claim exact optimization unless proved.

## Phase 1 — reliable foundation
Audit all routes, schema, tests and deployment. Use integer minor units and deterministic largest-remainder allocation; reject malformed/negative/non-finite values and duplicate names; preserve zero shares. Add weighted rent allocation, browser-session scoped history/export, safe error responses, XSS and spreadsheet injection protections, tests and CI. Preserve existing routes and avoid exposing legacy unowned data. Document any currency or migration decisions.

## Phase 2 — household ledger
Introduce authenticated households, membership and role checks, stable IDs, invitations with expiry, expenses with category/date/payer/participants, equal/percentage/weight/exact splits per expense, recurring bills, edit/delete audit trail, monthly snapshots and idempotency. Plan explicit Alembic migrations from existing schema; don't destroy data. Store currency and money as integer minor units. Separate calculation from persistence.

## Phase 3 — settlement and rent intelligence
Calculate net balances from contributions minus obligations; generate deterministic greedy creditor/debtor transfers, label as suggested rather than globally minimum. Record actual repayments separately. Add room-size and amenity weights, occupancy-day proration, electricity readings plus fixed charges; consider envy-free room assignment as an optional separately tested algorithm based on roommate valuations. Show inputs, formulas and reconciliation.

## Phase 4 — dashboard and experience
Responsive accessible interface; clear breakdowns and empty/loading/error states; monthly/category/roommate trends, filters, numeric exports, privacy-safe analytics; avoid publishing private records to Tableau Public. Add CSV import with preview/validation and optional receipt OCR only if justified. Use INR as default for this version, plan explicit per-household currency before multi-currency support. Build Tailwind locally or use maintainable local CSS.

## Phase 5 — production readiness
Add database migrations, CSRF protection for authenticated writes, authorization tests, request limits, pagination, secure cookies, rate limits, dependency auditing, structured logs and health endpoint. Verify PostgreSQL and Vercel preview configuration; never commit secrets. Run unit, integration and browser tests; check mobile accessibility and export files. Update README, architecture diagram, API contracts, limitations and demo data. Require all financial invariants, isolation tests and CI to pass before merge.

Deliver small reviewable changes, test output and a feature checklist. Clearly distinguish implemented, tested, and proposed functionality.

## Execution checkpoints
Phase 1: GitHub Actions run 46180704626 passed. Phase 2 increment: implement session-scoped household ledger with per-expense splits and integer paise; validate CI before phase 3. Account authentication, invitations, migrations, editing and recurring bills remain open. Phase 3: add settlement proposals and repayment records; Phase 4: accessible responsive dashboard; Phase 5: analytics and justified integrations; Phase 6: production hardening/deployment; Phase 7: architecture and portfolio documentation. Never mark a phase complete when acceptance criteria are unmet.

Phase 2 ledger increment CI passed: run 46181202580. Phase 3 settlement increment adds exact balances, greedy suggestions and recorded repayments with isolation tests; it does not complete the broader rent intelligence phase. Sources reviewed: EvenSplit README (https://github.com/Sreenivas-Sadhu-Prabhakara/evensplit), Spliit (https://github.com/spliit-app/spliit), SplitPro migration notes (https://github.com/oss-apps/split-pro/blob/main/docs/MIGRATING_FROM_V1.md). Original Python implementation, no external source copied.

Phase 3 checkpoint: settlement CI passed (46181342182). Next increment: occupancy × room-weight allocation, flat-tariff meter billing, stored calculation inputs and tests. Preference-based fair division remains separate future work. Continue with browser tests, authentication/migrations and dashboard improvements before production release.

Phase 3 rent and meter increment passed CI (46181660561). Phase 4: household dashboard with personal balances, filterable expenses, local responsive styling and category visualization; see UI_REFERENCE_REVIEW.md. Run browser smoke tests before marking verified. Remaining: legacy calculator/history visual unification, collaborative authentication, migrations, advanced analytics and production hardening.

Phase 4 Chromium CI passed (46182077292). Phase 5 increment: implement expense editing/deletion, snapshot activity, monthly trends and isolation tests. Remaining: recurring expenses, budgets, import, authentication and migrations. Do not claim deployment until preview verified.

Phase 5 browser regression fixed and CI passed (46182568678). Finance increment: budgets, manual recurring templates, duplicate-safe generation, CSV preview/confirm and summary export. Continue security and deployment gates separately.

Phase 6 increment: username/password accounts, owner/editor invitations, revoke, CSRF, basic throttling, explicit additive schema bootstrap and health checks. No live deployment, password recovery or production PostgreSQL verification claimed.

Finance CI passed (46183005410); accounts/security CI passed (46183149501). Phase 7 increment unifies local styling across legacy pages, adds architecture/API/release documentation and broader browser/PostgreSQL CI coverage. Production preview remains conditional on verified configuration and approval. Optional receipt OCR and preference optimization not implemented.

Phase 7 expanded browser and PostgreSQL jobs passed (46183432677). Release hardening adds a frozen Alembic baseline, CSP, optional explicit deployment origin, and required database URL on Vercel. The Vercel account contains no matching RentCalc project; staging deployment remains blocked on project/database provisioning and review.
