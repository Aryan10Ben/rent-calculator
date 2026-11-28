# Rent Calculator

A modern web application to split rent and shared expenses fairly among roommates. Built with Python, Flask, and Tailwind CSS. Deployable to Vercel Serverless with PostgreSQL.

## Features
- Dynamic roommate management.
- Split expenses evenly or by custom percentages.
- Automatic electricity bill calculation (units * rate).
- Downloadable breakdowns in PDF and Excel formats.
- Tableau-ready CSV export for analytics.
- Modern, responsive UI inspired by Splitwise.

## Local Setup

1. **Clone the repository and cd into it**:
   ```bash
   git clone https://github.com/Aryan10Ben/rent-calculator.git
   cd rent-calculator
   ```

2. **Create a virtual environment and install dependencies**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Environment Setup**:
   Copy `.env.example` to `.env`. For local development, the default SQLite database is sufficient.
   ```bash
   cp .env.example .env
   ```

4. **Run the application**:
   ```bash
   python api/index.py
   ```
   Open `http://localhost:5001` in your browser.

## Deployment to Vercel

1. **Push to GitHub**:
   Initialize a git repository, commit your code, and push it to a new GitHub repository.
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin <your-repo-url>
   git push -u origin main
   ```

2. **Provision a Postgres Database**:
   Log into your Vercel dashboard, go to the Storage tab, and create a new Postgres database.

3. **Deploy on Vercel**:
   - Go to your Vercel Dashboard and click "Add New..." -> "Project".
   - Import your GitHub repository.
   - In the "Environment Variables" section, add a stable random `SECRET_KEY` and a `DATABASE_URL` variable, using the PostgreSQL URL provided by your Vercel Postgres database.
   - Click "Deploy". Vercel will automatically detect the Python environment and configure it using `vercel.json` and `api/index.py`.

## Connecting to Tableau

1. Go to your deployed app's `/history` page.
2. Click "Export Tableau CSV" to download the normalized expense data.
3. Open Tableau Public (or Desktop) and connect to the downloaded CSV file.
4. Build your charts (e.g., Spend by Category, Total Amount Owed per Roommate).
5. Publish your workbook to Tableau Public.
6. Copy the Embed Code provided by Tableau Public.
7. (Optional) You can manually edit `templates/history.html` to paste the embed code if you want the dashboard visible inside the app.

## RentCalc 2.0 foundation
- Equal, percentage and weighted splits; enter relative weights such as 2:1:1 for different room sizes.
- Exact minor-unit reconciliation with deterministic largest-remainder rounding; zero-percent shares are valid.
- INR display and numeric spreadsheet amounts. Existing records are not converted or assigned a new currency.
- Browser-session private history and exports. This is not account authentication: clearing cookies or rotating SECRET_KEY loses access. Old unowned rows are deliberately hidden; no data is deleted. Set SECRET_KEY locally for persistent access and on Vercel for deployment.
- Built-in expense-label spending overview across saved calculations; do not upload private data to Tableau Public.
- PDF uses Latin-1 fallback for unsupported names; full Unicode support and database minor-unit migration are future work. Current database columns remain floating point for compatibility.

Run `python -m unittest discover -v` after installing dependencies. See [implementation roadmap](docs/IMPLEMENTATION_PROMPT.md) for household accounts, ledger, settlement and production hardening.

## Household ledger (phase 2 increment)
Visit /households to create private browser-session households and record dated, categorized expenses with a payer and selected participants. Each expense supports equal, weighted, percentage or exact allocations, persisted in integer paise with stable member IDs. Existing calculation tables are unchanged. This is a single-browser ledger, not a collaborative account system. Invitations, account recovery, edit/delete audit, recurring bills, explicit migrations and settlements remain pending. New tables are created by existing db.create_all initialization; do not treat this as a production migration strategy.

## Settlement engine (phase 3 increment)
Household balances are paid expenses minus allocated shares plus sent repayments minus received repayments. Greedy largest-creditor/debtor matching creates deterministic suggested transfers (not a proof of minimum transfer count). Record actual repayments separately; no money is moved by the app. Copy suggested transfers into a chat. New ledger and repayment amounts are stored as integer paise. Room preference optimization, meter readings, monthly filtering, multi-user accounts and production migrations remain pending.

## Occupancy and meter billing
The household expense form now supports occupancy × room weight: the full bill is allocated proportionally to days occupied times relative room weight (zero days gives zero share). Billing periods are 1–31 days. Meter billing computes consumption from two readings, uses a single INR/kWh tariff and adds fixed charges; the server rounds energy charges half-up to paise and ignores any client-entered total. Both may be combined and original inputs are persisted in a separate ledger_details table. This is a flat-tariff calculator, not an official utility tariff or vacancy discount. No slab billing, meter rollover, or room preference optimization yet.

## Dashboard (phase 4)
Open /dashboard (also /households). The dashboard uses a local responsive CSS system, household selection, all-time totals, personal net balances, category breakdowns, searchable transactions and month/category filters. Filters affect expenses and category charts only; settlement and personal balances are all-time. Viewing a member does not authenticate as that member. Based on workflow patterns in SplitPro and Spliit, with original code. Quick calculator and history remain separate legacy views. Browser smoke test: install playwright, run playwright install chromium, then python scripts/browser_smoke.py.

## Expense management and activity (phase 5 increment)
Edit or delete expenses from the ledger, with balances recalculated from source transactions. Activity stores before/after snapshots (latest 100 displayed); this is session-scoped history, not a tamper-proof audit log. Edit form preserves occupancy/meter inputs, and other split modes load as exact allocations; change them explicitly if desired. Monthly spending shows up to 12 most recent recorded months, excluding months with no transactions. Recurring expenses, budgets, CSV imports and account authentication remain outstanding.

## Budget and bill planning
Dashboard supports monthly budget vs actual, equal-split recurring templates (manual generation for selected month, clamped to month end, duplicate occurrences prevented), pause/resume, CSV preview/confirm and summary export. Import format: date,label,category,payer,amount; payer must match a household member; imports split equally. CSV export is not a full-fidelity backup. Same normalized batch cannot be imported twice. No automatic scheduler or bank connection.

## Accounts and release preparation
Visit /account to register, log in or join a household with a single-use 24-hour invite. Guest registration claims that browser's owned records; existing-account login does not merge guest data. Owners can revoke editor access. Editors can change all household records; accounts are not mapped to individual roommate identities. Logout revokes all account sessions. Password hashes, basic per-key login throttling, CSRF token checks for authenticated writes, origin checks, security headers and health endpoint added. Email verification, password recovery, hardened distributed rate limiting and role-specific transaction permissions remain open. Before production, back up PostgreSQL, run DATABASE_URL=... python scripts/migrate.py, configure SECRET_KEY and disable automatic schema creation. The additive bootstrap checks existing columns and creates missing tables; it is not a general-purpose Alembic migration history. Test on staging before deployment.

## Interface and validation
Dashboard, account, calculator and history share the green/neutral local CSS design. Calculator/history no longer require Tailwind CDN, external fonts or icon libraries. CI includes SQLite unit/integration tests, Chromium dashboard/account/finance/calculator workflows, and a disposable PostgreSQL integration job. See [architecture, API and release checklist](docs/ARCHITECTURE.md). A production deployment must use a reviewed schema and separate staging database.

## Versioned schema migration
The bootstrap command now runs Alembic against a frozen baseline revision, 20261129_0001. Existing tables are preserved and checked for missing expected columns; backup and review constraints/types before adopting a legacy database. New changes should use additional revision files, not edit this baseline. Vercel requires DATABASE_URL and SECRET_KEY; configure a separate preview database and optional PUBLIC_ORIGIN. No live deployment is claimed.
