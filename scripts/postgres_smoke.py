"""Exercise the application on a disposable CI PostgreSQL database."""
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
assert os.environ.get("DATABASE_URL","").startswith("postgresql"),"PostgreSQL CI URL required"
os.environ["AUTO_CREATE_SCHEMA"]="0"
from api.index import app
c=app.test_client()
assert c.get("/api/health").status_code==200
g=c.post("/api/households",json={"name":"Postgres household","members":["A","B"]})
assert g.status_code==201,g.data
g=g.json;path=f"/api/households/{g['id']}"
payload={"label":"Rent","category":"Rent","date":"2026-11-01","amount":"100.01","payer_id":g["members"][0]["id"],"participants":[m["id"] for m in g["members"]]}
e=c.post(path+"/expenses",json=payload)
assert e.status_code==201,e.data
assert sum(e.json["expenses"][0]["shares"].values())==10001
assert c.post(path+"/budgets",json={"month":"2026-11","amount":"200"}).status_code==200
assert c.get(path+"/finance").json["budgets"][0]["spent_minor"]==10001
assert app.test_client().get(path).status_code==404
token=c.get("/api/session").json["csrf"]
a=c.post("/api/account/register",json={"username":"pgowner","password":"postgres-ci-password"},headers={"X-CSRF-Token":token})
assert a.status_code==201,a.data
assert c.get(path).status_code==200
print("PostgreSQL: schema, exact allocations, budget, isolation and account claim passed")
