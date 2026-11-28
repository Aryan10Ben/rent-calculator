"""Household expense allocation and session-scoped routes."""
from datetime import date
from flask import Blueprint, jsonify, request, render_template
try:
    from api.calc import allocate, clean_name, money, number
    from api.models import db, Household, HouseholdMember, LedgerEntry, Repayment, LedgerDetail, ExpenseActivity
except ImportError:
    from calc import allocate, clean_name, money, number
    from models import db, Household, HouseholdMember, LedgerEntry, Repayment, LedgerDetail, ExpenseActivity

try:
    from api.settlement import net_balances, suggest_transfers
except ImportError:
    from settlement import net_balances, suggest_transfers

try:
    from api.rent_tools import occupancy_shares, electricity_charge
except ImportError:
    from rent_tools import occupancy_shares, electricity_charge

def prepare_entry(data, member_ids):
    if not isinstance(data, dict):
        raise ValueError("Expected an expense object")
    details = {}
    if "meter" in data:
        if data.get("category") != "Electricity":
            raise ValueError("Meter billing requires the Electricity category")
        total, details["meter"] = electricity_charge(data["meter"])
    else:
        total = money(data.get("amount"))
    if total <= 0:
        raise ValueError("Expense amount must be positive")
    payer = data.get("payer_id")
    if type(payer) is not int or payer not in member_ids:
        raise ValueError("Choose a household payer")
    participants = data.get("participants")
    if not isinstance(participants, list) or not participants:
        raise ValueError("Select at least one participant")
    if any(type(p) is not int or p not in member_ids for p in participants):
        raise ValueError("Invalid participant")
    if len(set(participants)) != len(participants):
        raise ValueError("Duplicate participant")
    mode = data.get("split_mode", "equal")
    values = data.get("values", {})
    if mode == "equal":
        shares = allocate(total, [1] * len(participants))
    elif mode == "occupancy":
        shares, details["occupancy"] = occupancy_shares(total, participants, data.get("occupancy"))
    else:
        if not isinstance(values, dict) or set(values) != {str(p) for p in participants}:
            raise ValueError("Provide one share for every selected participant")
        if mode == "exact":
            shares = [money(values[str(p)]) for p in participants]
            if sum(shares) != total:
                raise ValueError("Exact shares must sum to the expense amount")
        elif mode in ("percentage", "weighted"):
            weights = [number(values[str(p)], "Share") for p in participants]
            if mode == "percentage" and sum(weights) != 100:
                raise ValueError("Percentages must sum to 100")
            shares = allocate(total, weights)
        else:
            raise ValueError("Unknown split mode")
    return total, payer, mode, {str(p): s for p, s in zip(participants, shares)}, details

def split_entry(data, member_ids):
    return prepare_entry(data, member_ids)[:4]

def snapshot(e):
    return {"id":e.id,"label":e.label,"category":e.category,"date":e.expense_date.isoformat(),
            "payer_id":e.payer_id,"amount_minor":e.amount_minor,"split_mode":e.split_mode,
            "shares":dict(e.shares),"details":e.detail.inputs if e.detail else {}}

def serialize(group):
    expenses=[snapshot(e) for e in group.entries]
    repayments=[{"id":p.id,"sender_id":p.sender_id,"receiver_id":p.receiver_id,
                 "amount_minor":p.amount_minor,"date":p.payment_date.isoformat()} for p in group.repayments]
    balances=net_balances([m.id for m in group.members],expenses,repayments)
    return {"id":group.id,"name":group.name,
            "members":[{"id":m.id,"name":m.name} for m in group.members],
            "expenses":expenses,"repayments":repayments,"balances":balances,
            "suggested_transfers":suggest_transfers(balances),
            "activity":[{"id":a.id,"action":a.action,"at":a.created_at.isoformat()+"Z","before":a.before,"after":a.after} for a in group.activity[-100:]]}

try:
    from api.auth import accessible
except ImportError:
    from auth import accessible

def create_ledger(owner_token):
    bp = Blueprint("ledger", __name__)
    def owned(group_id):
        return accessible(owner_token()).filter(Household.id==group_id).first_or_404()

    @bp.errorhandler(ValueError)
    def invalid(error):
        db.session.rollback()
        return jsonify(error=str(error)), 400

    @bp.get("/dashboard")
    @bp.get("/households")
    def page():
        owner_token()
        return render_template("households.html")

    @bp.route("/api/households", methods=["GET","POST"])
    def groups():
        token = owner_token()
        if request.method == "GET":
            return jsonify([{"id":g.id,"name":g.name} for g in accessible(token).order_by(Household.id).limit(100)])
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Expected household data")
        names = data.get("members")
        if not isinstance(names,list) or not 2 <= len(names) <= 30:
            raise ValueError("Provide 2–30 members")
        names = [clean_name(n,"Member name") for n in names]
        if len({n.casefold() for n in names}) != len(names):
            raise ValueError("Member names must be unique")
        if Household.query.filter_by(owner_token=token).count() >= 100:
            raise ValueError("Household limit reached")
        group = Household(name=clean_name(data.get("name"),"Household name"), owner_token=token)
        group.members = [HouseholdMember(name=n,name_key=n.casefold()) for n in names]
        db.session.add(group)
        db.session.commit()
        return jsonify(serialize(group)), 201

    @bp.get("/api/households/<int:group_id>")
    def detail(group_id):
        return jsonify(serialize(owned(group_id)))

    @bp.post("/api/households/<int:group_id>/expenses")
    def add_expense(group_id):
        group = owned(group_id)
        if len(group.entries) >= 2000:
            raise ValueError("Expense limit reached")
        data = request.get_json(silent=True)
        total,payer,mode,shares,details = prepare_entry(data,{m.id for m in group.members})
        raw_date = data.get("date")
        if not isinstance(raw_date,str):
            raise ValueError("Provide a valid expense date")
        when = date.fromisoformat(raw_date)
        entry=LedgerEntry(payer_id=payer,label=clean_name(data.get("label"),"Expense label"),
            category=clean_name(data.get("category"),"Category"),expense_date=when,amount_minor=total,split_mode=mode,shares=shares)
        if details:
            entry.detail=LedgerDetail(inputs=details)
        group.entries.append(entry)
        db.session.flush()
        group.activity.append(ExpenseActivity(action='created',after=snapshot(entry)))
        db.session.commit()
        return jsonify(serialize(group)), 201
    @bp.route("/api/households/<int:group_id>/expenses/<int:entry_id>",methods=["PATCH","DELETE"])
    def change_expense(group_id,entry_id):
        group=owned(group_id)
        entry=LedgerEntry.query.filter_by(id=entry_id,household_id=group.id).first_or_404()
        before=snapshot(entry)
        if request.method=="DELETE":
            group.entries.remove(entry)
            group.activity.append(ExpenseActivity(action="deleted",before=before))
        else:
            data=request.get_json(silent=True)
            if not isinstance(data,dict):
                raise ValueError("Expected expense data")
            # Metadata-only changes retain original financial terms and audit inputs.
            if set(data)<= {"label","category","date"}:
                if "label" in data: entry.label=clean_name(data["label"],"Expense label")
                if "category" in data:
                    category=clean_name(data["category"],"Category")
                    if before["details"].get("meter") and category!="Electricity":
                        raise ValueError("Meter billing requires the Electricity category")
                    entry.category=category
                if "date" in data:
                    if not isinstance(data["date"],str): raise ValueError("Invalid date")
                    entry.expense_date=date.fromisoformat(data["date"])
            else:
                total,payer,mode,shares,details=prepare_entry(data,{m.id for m in group.members})
                entry.label=clean_name(data.get("label"),"Expense label")
                entry.category=clean_name(data.get("category"),"Category")
                if not isinstance(data.get("date"),str): raise ValueError("Invalid date")
                entry.expense_date=date.fromisoformat(data["date"])
                entry.amount_minor,entry.payer_id,entry.split_mode,entry.shares=total,payer,mode,shares
                if details:
                    if entry.detail: entry.detail.inputs=details
                    else: entry.detail=LedgerDetail(inputs=details)
                else: entry.detail=None
            group.activity.append(ExpenseActivity(action="updated",before=before,after=snapshot(entry)))
        db.session.commit()
        return jsonify(serialize(group))

    @bp.post("/api/households/<int:group_id>/repayments")
    def record_repayment(group_id):
        group=owned(group_id)
        if len(group.repayments)>=2000:
            raise ValueError("Repayment limit reached")
        data=request.get_json(silent=True)
        if not isinstance(data,dict):
            raise ValueError("Expected repayment data")
        members={m.id for m in group.members}
        sender,receiver=data.get("sender_id"),data.get("receiver_id")
        if type(sender) is not int or type(receiver) is not int or sender not in members or receiver not in members or sender==receiver:
            raise ValueError("Choose two different household members")
        amount=money(data.get("amount"))
        if amount<=0:
            raise ValueError("Payment must be positive")
        raw_date=data.get("date")
        if not isinstance(raw_date,str):
            raise ValueError("Provide a valid payment date")
        when=date.fromisoformat(raw_date)
        group.repayments.append(Repayment(sender_id=sender,receiver_id=receiver,amount_minor=amount,payment_date=when))
        db.session.commit()
        return jsonify(serialize(group)),201
    try:
        from api.finance import register_finance
    except ImportError:
        from finance import register_finance
    register_finance(bp,owned,snapshot,serialize)
    return bp
