import unittest
from test_e2e import app,db

class FinanceTests(unittest.TestCase):
    def test_budget_recurring_import(self):
        app.config.update(TESTING=True,SESSION_COOKIE_SECURE=False)
        with app.app_context():
            db.drop_all();db.create_all()
        c=app.test_client();other=app.test_client()
        g=c.post("/api/households",json={"name":"Flat","members":["A","B"]}).json
        path=f"/api/households/{g['id']}"
        self.assertEqual(c.post(path+"/budgets",json={"month":"2026-02","amount":"100"}).status_code,200)
        self.assertEqual(other.get(path+"/finance").status_code,404)
        self.assertEqual(c.post(path+"/bills",json={"label":"Rent","category":"Rent","payer_id":g["members"][0]["id"],"amount":"80","day":31}).status_code,201)
        a=c.post(path+"/bills/generate",json={"month":"2026-02"}).json
        self.assertEqual(a["created"],1)
        self.assertEqual(a["household"]["expenses"][0]["date"],"2026-02-28")
        self.assertEqual(c.post(path+"/bills/generate",json={"month":"2026-02"}).json["created"],0)
        raw="date,label,category,payer,amount\n2026-02-10,Water,Water,B,20"
        preview=c.post(path+"/imports",json={"csv":raw}).json
        self.assertEqual(len(c.get(path).json["expenses"]),1)
        payload={"csv":raw,"digest":preview["digest"],"confirm":True}
        self.assertEqual(c.post(path+"/imports",json=payload).status_code,200)
        self.assertEqual(c.post(path+"/imports",json=payload).status_code,400)
        self.assertEqual(c.get(path+"/finance").json["budgets"][0]["spent_minor"],10000)
        self.assertIn(b"Water",c.get(path+"/expenses.csv").data)
        self.assertEqual(other.get(path+"/expenses.csv").status_code,404)
