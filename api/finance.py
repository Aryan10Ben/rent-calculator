"""Budget, recurring template and CSV tools; all writes scoped to household."""
import calendar
import csv
import hashlib
import io
import json
import re
from datetime import date
from flask import jsonify,request,Response
from sqlalchemy.exc import IntegrityError
try:
    from api.models import db,MonthlyBudget,RecurringBill,BillOccurrence,ImportBatch,LedgerEntry,ExpenseActivity
    from api.calc import clean_name,money,allocate
    from api.export import safe_cell
except ImportError:
    from models import db,MonthlyBudget,RecurringBill,BillOccurrence,ImportBatch,LedgerEntry,ExpenseActivity
    from calc import clean_name,money,allocate
    from export import safe_cell

def month_key(value):
    if not isinstance(value,str) or not re.fullmatch(r"\d{4}-\d{2}",value):
        raise ValueError("Use YYYY-MM for month")
    date.fromisoformat(value+"-01")
    return value

def positive(value):
    n=money(value)
    if n<=0: raise ValueError("Amount must be positive")
    return n

def register_finance(bp,owned,snapshot,serialize):
    def obj():
        data=request.get_json(silent=True)
        if not isinstance(data,dict): raise ValueError("Expected JSON object")
        return data
    def bills(g):
        return RecurringBill.query.filter_by(household_id=g.id).order_by(RecurringBill.id).all()
    def append(g,label,category,payer,amount,when):
        ids=[m.id for m in g.members]
        entry=LedgerEntry(label=label,category=category,payer_id=payer,amount_minor=amount,expense_date=when,split_mode="equal",shares={str(i):n for i,n in zip(ids,allocate(amount,[1]*len(ids)))})
        g.entries.append(entry)
        db.session.flush()
        g.activity.append(ExpenseActivity(action="created",after=snapshot(entry)))
    def cap(g,n):
        if len(g.entries)+n>2000: raise ValueError("Expense limit reached")
    def commit():
        try: db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValueError("Duplicate operation or concurrent update; refresh and retry")
    @bp.get("/api/households/<int:group_id>/finance")
    def finance(group_id):
        g=owned(group_id)
        return jsonify(budgets=[{"month":b.month,"amount_minor":b.amount_minor,"spent_minor":sum(e.amount_minor for e in g.entries if e.expense_date.isoformat()[:7]==b.month)} for b in MonthlyBudget.query.filter_by(household_id=g.id).order_by(MonthlyBudget.month.desc()).limit(120)],
            bills=[{"id":b.id,"label":b.label,"category":b.category,"payer_id":b.payer_id,"amount_minor":b.amount_minor,"day":b.day,"active":b.active} for b in bills(g)])
    @bp.post("/api/households/<int:group_id>/budgets")
    def budget(group_id):
        g=owned(group_id);d=obj();month=month_key(d.get("month"));amount=positive(d.get("amount"))
        b=MonthlyBudget.query.filter_by(household_id=g.id,month=month).first()
        if b: b.amount_minor=amount
        else: db.session.add(MonthlyBudget(household_id=g.id,month=month,amount_minor=amount))
        commit()
        return jsonify(ok=True)
    @bp.post("/api/households/<int:group_id>/bills")
    def bill(group_id):
        g=owned(group_id);d=obj()
        if len(bills(g))>=100: raise ValueError("Bill limit reached")
        payer=d.get("payer_id");day=d.get("day")
        if type(payer) is not int or payer not in {m.id for m in g.members}: raise ValueError("Invalid payer")
        if type(day) is not int or not 1<=day<=31: raise ValueError("Day must be 1–31")
        db.session.add(RecurringBill(household_id=g.id,label=clean_name(d.get("label"),"Label"),category=clean_name(d.get("category"),"Category"),payer_id=payer,amount_minor=positive(d.get("amount")),day=day))
        commit();return jsonify(ok=True),201
    @bp.post("/api/households/<int:group_id>/bills/<int:bill_id>/toggle")
    def toggle_bill(group_id,bill_id):
        g=owned(group_id);b=RecurringBill.query.filter_by(id=bill_id,household_id=g.id).first_or_404()
        active=obj().get("active")
        if type(active) is not bool: raise ValueError("Invalid active state")
        b.active=active;commit();return jsonify(ok=True)
    @bp.post("/api/households/<int:group_id>/bills/generate")
    def generate(group_id):
        g=owned(group_id);month=month_key(obj().get("month"));year,mon=map(int,month.split("-"))
        ready=[b for b in bills(g) if b.active and not BillOccurrence.query.filter_by(bill_id=b.id,month=month).first()]
        cap(g,len(ready))
        for b in ready:
            append(g,b.label,b.category,b.payer_id,b.amount_minor,date(year,mon,min(b.day,calendar.monthrange(year,mon)[1])))
            db.session.add(BillOccurrence(bill_id=b.id,month=month))
        commit();return jsonify(created=len(ready),household=serialize(g))
    def parse(g,raw):
        if not isinstance(raw,str) or not raw or len(raw)>100000: raise ValueError("CSV must be 1–100000 characters")
        names={m.name.casefold():m.id for m in g.members}
        rows=csv.DictReader(io.StringIO(raw.lstrip("\ufeff")))
        if rows.fieldnames!=["date","label","category","payer","amount"]: raise ValueError("CSV header must be date,label,category,payer,amount")
        output=[]
        for row in rows:
            if len(output)>=100 or None in row or any(v is None for v in row.values()): raise ValueError("Invalid CSV row or more than 100 rows")
            payer=names.get(row["payer"].strip().casefold())
            if payer is None: raise ValueError("Unknown payer: "+row["payer"][:100])
            output.append({"date":date.fromisoformat(row["date"]).isoformat(),"label":clean_name(row["label"],"Label"),"category":clean_name(row["category"],"Category"),"payer_id":payer,"amount_minor":positive(row["amount"])})
        if not output: raise ValueError("CSV contains no expenses")
        return output
    @bp.post("/api/households/<int:group_id>/imports")
    def imports(group_id):
        g=owned(group_id);d=obj();rows=parse(g,d.get("csv"));cap(g,len(rows))
        digest=hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
        if d.get("confirm") is not True: return jsonify(rows=rows,digest=digest)
        if d.get("digest")!=digest: raise ValueError("Preview the current CSV before importing")
        if ImportBatch.query.filter_by(household_id=g.id,digest=digest).first(): raise ValueError("This batch was already imported")
        for row in rows: append(g,row["label"],row["category"],row["payer_id"],row["amount_minor"],date.fromisoformat(row["date"]))
        db.session.add(ImportBatch(household_id=g.id,digest=digest));commit()
        return jsonify(imported=len(rows),household=serialize(g))
    @bp.get("/api/households/<int:group_id>/expenses.csv")
    def export_csv(group_id):
        g=owned(group_id);out=io.StringIO();writer=csv.writer(out)
        names={m.id:m.name for m in g.members}
        writer.writerow(["date","label","category","payer","amount"])
        for e in g.entries:
            writer.writerow([e.expense_date.isoformat(),safe_cell(e.label),safe_cell(e.category),safe_cell(names[e.payer_id]),f"{e.amount_minor//100}.{e.amount_minor%100:02d}"])
        return Response(out.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=expenses.csv"})
