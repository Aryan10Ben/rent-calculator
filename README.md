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
   git clone <repo-url>
   cd "Rent calculator"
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
   - In the "Environment Variables" section, add a `DATABASE_URL` variable, using the PostgreSQL URL provided by your Vercel Postgres database.
   - Click "Deploy". Vercel will automatically detect the Python environment and configure it using `vercel.json` and `api/index.py`.

## Connecting to Tableau

1. Go to your deployed app's `/history` page.
2. Click "Export Tableau CSV" to download the normalized expense data.
3. Open Tableau Public (or Desktop) and connect to the downloaded CSV file.
4. Build your charts (e.g., Spend by Category, Total Amount Owed per Roommate).
5. Publish your workbook to Tableau Public.
6. Copy the Embed Code provided by Tableau Public.
7. (Optional) You can manually edit `templates/history.html` to paste the embed code if you want the dashboard visible inside the app.
