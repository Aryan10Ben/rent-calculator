import os
import secrets
from flask import Flask, render_template, request, jsonify, send_file, session
from sqlalchemy import text
from dotenv import load_dotenv

# Try to import from api.models for Vercel vs local compatibility
try:
    from api.models import db, Calculation, Roommate, Expense, CalculationOwner
    from api.calc import calculate_splits
    from api.export import generate_pdf, generate_excel, generate_tableau_csv
except ImportError:
    from models import db, Calculation, Roommate, Expense, CalculationOwner
    from calc import calculate_splits
    from export import generate_pdf, generate_excel, generate_tableau_csv

load_dotenv()

# Determine paths dynamically so it works in both Vercel (/var/task/api) and local dev
template_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'templates'))
static_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static'))

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir, static_url_path='/static')

# Config DB
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///local.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

secret = os.environ.get("SECRET_KEY")
if os.environ.get("VERCEL") and not os.environ.get("DATABASE_URL"):
    raise RuntimeError("DATABASE_URL is required on Vercel")
if os.environ.get("VERCEL") and not secret:
    raise RuntimeError("SECRET_KEY is required on Vercel")
app.config.update(SECRET_KEY=secret or secrets.token_hex(32),
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=bool(os.environ.get("VERCEL")),
                  MAX_CONTENT_LENGTH=256 * 1024)
db.init_app(app)

# Local development only. Production schema is provisioned explicitly.
if not os.environ.get("VERCEL") and os.environ.get("AUTO_CREATE_SCHEMA","1")=="1":
    with app.app_context():
        db.create_all()
try:
    from api.auth import create_auth,current_account,csrf_token
except ImportError:
    from auth import create_auth,current_account,csrf_token

def owner_token():
    account=current_account()
    if account:return account.owner_token
    if "owner_token" not in session:
        session["owner_token"] = secrets.token_hex(32)
    return session["owner_token"]

try:
    from api.ledger import create_ledger
except ImportError:
    from ledger import create_ledger
app.register_blueprint(create_ledger(owner_token))
app.register_blueprint(create_auth(owner_token))

@app.before_request
def guard_writes():
    if request.method not in ("POST","PATCH","DELETE","PUT"):return
    origin=request.headers.get("Origin")
    allowed={request.host_url.rstrip("/")}
    for env in ("PUBLIC_ORIGIN","VERCEL_URL"):
        value=os.environ.get(env)
        if value:
            allowed.add((value if "://" in value else "https://"+value).rstrip("/"))
    if request.headers.get("Sec-Fetch-Site")=="cross-site" or (origin and origin.rstrip("/") not in allowed):
        return jsonify(error="Cross-origin write rejected"),403
    if request.method!="DELETE" and not request.is_json:return jsonify(error="JSON required"),415
    if current_account() or request.path.startswith("/api/account/"):
        supplied=request.headers.get("X-CSRF-Token","")
        if not secrets.compare_digest(supplied,csrf_token()):return jsonify(error="Invalid CSRF token"),403

@app.get("/api/health")
def health():
    try:db.session.execute(text("SELECT 1"));return jsonify(status="ok")
    except Exception:db.session.rollback();return jsonify(status="unavailable"),503

@app.after_request
def private_cache(response):
    if request.path.startswith(("/api/", "/export/", "/households","/dashboard","/account")):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="same-origin"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    if request.path.startswith(("/dashboard","/households","/account","/api/session","/api/account/")) or request.path=="/":
        response.set_cookie("rc_csrf",csrf_token(),secure=app.config["SESSION_COOKIE_SECURE"],samesite="Lax",httponly=False)
    return response

def owned_calculations():
    return Calculation.query.join(CalculationOwner, CalculationOwner.calculation_id == Calculation.id).filter(CalculationOwner.owner_token == owner_token())

@app.route('/')
def index():
    owner_token()
    return render_template('index.html')

@app.route('/history')
def history():
    return render_template('history.html')

@app.route('/api/calculate', methods=['POST'])
def api_calculate():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'status': 'error', 'message': 'Expected a JSON object'}), 400
    roommates_data = data.get('roommates', [])
    expenses_data = data.get('expenses', [])
    split_mode = data.get('split_mode', 'equal')
    
    try:
        results = calculate_splits(roommates_data, expenses_data, split_mode)
        
        # Save to DB
        calc = Calculation(
            total_rent=results['total_actual'],
            split_mode=split_mode
        )
        db.session.add(calc)
        db.session.flush()
        db.session.add(CalculationOwner(calculation_id=calc.id, owner_token=owner_token()))
        
        for e in expenses_data:
            expense = Expense(
                calculation_id=calc.id,
                label=e['label'].strip(),
                amount=float(e['amount']),
                split_equally=e.get('split_equally', False)
            )
            db.session.add(expense)
            
        for name, r_data in results['roommates'].items():
            rm = Roommate(
                calculation_id=calc.id,
                name=name,
                split_percentage=r_data['percentage'] if split_mode != 'equal' else None,
                total_owed=r_data['total']
            )
            db.session.add(rm)
            
        db.session.commit()
        results['calculation_id'] = calc.id
        
        return jsonify({'status': 'success', 'data': results})
    except ValueError as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'message': str(e)}), 400
    except Exception:
        db.session.rollback()
        app.logger.exception("Calculation failed")
        return jsonify({'status': 'error', 'message': 'Unable to save calculation'}), 500

@app.route('/api/history', methods=['GET'])
def api_get_history():
    calcs = owned_calculations().order_by(Calculation.created_at.desc()).all()
    return jsonify({'status': 'success', 'data': [c.to_dict() for c in calcs]})

@app.route('/export/pdf/<int:calc_id>')
def export_pdf(calc_id):
    calc = owned_calculations().filter(Calculation.id == calc_id).first_or_404()
    pdf_bytes = generate_pdf(calc, calc.roommates)
    return send_file(pdf_bytes, download_name=f'rent_split_{calc_id}.pdf', as_attachment=True, mimetype='application/pdf')

@app.route('/export/excel/<int:calc_id>')
def export_excel(calc_id):
    calc = owned_calculations().filter(Calculation.id == calc_id).first_or_404()
    excel_bytes = generate_excel(calc, calc.roommates, calc.expenses)
    return send_file(excel_bytes, download_name=f'rent_split_{calc_id}.xlsx', as_attachment=True, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@app.route('/export/tableau')
def export_tableau():
    calcs = owned_calculations().all()
    csv_bytes = generate_tableau_csv(calcs)
    return send_file(csv_bytes, download_name='tableau_export.csv', as_attachment=True, mimetype='text/csv')

if __name__ == '__main__':
    app.run(port=5001)
