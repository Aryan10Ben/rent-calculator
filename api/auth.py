"""Accounts, session revocation and one-time household editor invitations."""
import hashlib
import re
import secrets
from datetime import datetime,timedelta
from flask import Blueprint,session,request,jsonify,render_template
from werkzeug.security import generate_password_hash,check_password_hash
from sqlalchemy import or_,select,update
from sqlalchemy.exc import IntegrityError
try:
    from api.models import db,Account,Household,CalculationOwner,HouseholdAccess,HouseholdInvite,AuthAttempt
except ImportError:
    from models import db,Account,Household,CalculationOwner,HouseholdAccess,HouseholdInvite,AuthAttempt

DUMMY=generate_password_hash("unused-random-placeholder")
def current_account():
    aid=session.get("account_id")
    if aid is None:return None
    a=db.session.get(Account,aid)
    if not a or a.session_version!=session.get("session_version"):
        session.clear();return None
    return a

def accessible(token):
    a=current_account()
    if not a:return Household.query.filter_by(owner_token=token)
    return Household.query.filter(or_(Household.owner_token==token,Household.id.in_(select(HouseholdAccess.household_id).where(HouseholdAccess.account_id==a.id))))

def csrf_token():
    if "csrf" not in session:session["csrf"]=secrets.token_urlsafe(32)
    return session["csrf"]

def credentials():
    d=request.get_json(silent=True)
    if not isinstance(d,dict):raise ValueError("Expected credentials")
    u,p=d.get("username"),d.get("password")
    if not isinstance(u,str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{3,40}",u) or not isinstance(p,str) or not 12<=len(p)<=128:
        raise ValueError("Use a 3–40 character username and 12–128 character password")
    return u.lower(),p

def limited(key):
    digest=hashlib.sha256(key.encode()).hexdigest();now=datetime.utcnow()
    row=db.session.get(AuthAttempt,digest)
    if not row:row=AuthAttempt(key=digest,count=0,window_start=now);db.session.add(row)
    if now-row.window_start>=timedelta(minutes=15):row.count=0;row.window_start=now
    if row.count>=8:return True
    row.count+=1
    try:db.session.commit()
    except IntegrityError:db.session.rollback();return True
    return False

def create_auth(owner_token):
    bp=Blueprint("auth",__name__)
    @bp.errorhandler(ValueError)
    def bad(e):
        db.session.rollback();return jsonify(error=str(e)),400
    def establish(a):
        session.clear();session["account_id"]=a.id;session["session_version"]=a.session_version;csrf_token()
    @bp.get("/account")
    def page():
        csrf_token();return render_template("account.html")
    @bp.get("/api/session")
    def status():
        a=current_account();return jsonify(username=a.username if a else None,csrf=csrf_token())
    @bp.post("/api/account/register")
    def register():
        if current_account():raise ValueError("Sign out first")
        u,p=credentials()
        if limited("register:"+str(request.remote_addr)):return jsonify(error="Try again later"),429
        old=owner_token();token=secrets.token_hex(32)
        a=Account(username=u,password_hash=generate_password_hash(p),owner_token=token)
        db.session.add(a)
        try:
            db.session.flush()
            db.session.execute(update(Household).where(Household.owner_token==old).values(owner_token=token))
            db.session.execute(update(CalculationOwner).where(CalculationOwner.owner_token==old).values(owner_token=token))
            db.session.commit()
        except IntegrityError:db.session.rollback();raise ValueError("Username unavailable")
        establish(a);return jsonify(ok=True),201
    @bp.post("/api/account/login")
    def login():
        if current_account():raise ValueError("Sign out first")
        u,p=credentials()
        if limited("login:"+u+":"+str(request.remote_addr)):return jsonify(error="Try again later"),429
        a=Account.query.filter_by(username=u).first()
        valid=check_password_hash(a.password_hash if a else DUMMY,p)
        if not a or not valid:return jsonify(error="Invalid credentials"),401
        establish(a);return jsonify(ok=True)
    @bp.post("/api/account/logout")
    def logout():
        a=current_account()
        if a:a.session_version+=1;db.session.commit()
        session.clear();csrf_token();return jsonify(ok=True)
    def owned(gid):
        a=current_account()
        if not a:return None,None
        return a,Household.query.filter_by(id=gid,owner_token=a.owner_token).first_or_404()
    @bp.get("/api/households/<int:gid>/sharing")
    def sharing(gid):
        a=current_account()
        g=accessible(owner_token()).filter(Household.id==gid).first_or_404()
        owner=bool(a and g.owner_token==a.owner_token)
        editors=[] if not owner else [{"id":x.id,"username":db.session.get(Account,x.account_id).username} for x in HouseholdAccess.query.filter_by(household_id=gid)]
        return jsonify(owner=owner,editors=editors)
    @bp.post("/api/households/<int:gid>/invites")
    def invite(gid):
        a,g=owned(gid)
        if not a:return jsonify(error="Sign in first"),401
        if HouseholdInvite.query.filter_by(household_id=gid,used=False).filter(HouseholdInvite.expires_at>datetime.utcnow()).count()>=20:raise ValueError("Too many active invites")
        code=secrets.token_urlsafe(32)
        db.session.add(HouseholdInvite(household_id=gid,digest=hashlib.sha256(code.encode()).hexdigest(),expires_at=datetime.utcnow()+timedelta(hours=24)))
        db.session.commit();return jsonify(code=code,expires_hours=24),201
    @bp.post("/api/account/join")
    def join():
        a=current_account()
        if not a:return jsonify(error="Sign in first"),401
        d=request.get_json(silent=True);code=d.get("code") if isinstance(d,dict) else None
        if not isinstance(code,str) or len(code)>100:raise ValueError("Invalid invite")
        digest=hashlib.sha256(code.encode()).hexdigest()
        inv=HouseholdInvite.query.filter_by(digest=digest).first()
        if not inv or inv.used or inv.expires_at<=datetime.utcnow():raise ValueError("Invite invalid, expired or used")
        g=db.session.get(Household,inv.household_id)
        if g.owner_token==a.owner_token or HouseholdAccess.query.filter_by(household_id=g.id,account_id=a.id).first():raise ValueError("Already a household editor")
        changed=db.session.execute(update(HouseholdInvite).where(HouseholdInvite.id==inv.id,HouseholdInvite.used==False).values(used=True))
        if changed.rowcount!=1:raise ValueError("Invite already used")
        db.session.add(HouseholdAccess(household_id=g.id,account_id=a.id))
        try:db.session.commit()
        except IntegrityError:db.session.rollback();raise ValueError("Already joined")
        return jsonify(ok=True,household_id=g.id)
    @bp.delete("/api/households/<int:gid>/editors/<int:access_id>")
    def revoke(gid,access_id):
        a,g=owned(gid)
        if not a:return jsonify(error="Sign in first"),401
        row=HouseholdAccess.query.filter_by(id=access_id,household_id=gid).first_or_404()
        db.session.delete(row);db.session.commit();return jsonify(ok=True)
    return bp
