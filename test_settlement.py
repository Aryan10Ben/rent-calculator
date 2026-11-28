import unittest
from api.settlement import net_balances,suggest_transfers
from test_e2e import app,db

class SettlementTests(unittest.TestCase):
    def test_balances_and_conservation(self):
        expenses=[{"payer_id":1,"amount_minor":10001,"shares":{"1":3334,"2":3334,"3":3333}}]
        b=net_balances([1,2,3],expenses,[])
        self.assertEqual(sum(x["net"] for x in b.values()),0)
        self.assertEqual(b[1]["net"],6667)
        transfers=suggest_transfers(b)
        self.assertLessEqual(len(transfers),2)
        self.assertEqual(suggest_transfers(net_balances([1,2,3],expenses,transfers)),[])
    def test_repayment_api(self):
        app.config.update(TESTING=True,SESSION_COOKIE_SECURE=False)
        with app.app_context():
            db.drop_all()
            db.create_all()
        c=app.test_client()
        other=app.test_client()
        g=c.post("/api/households",json={"name":"Flat","members":["A","B"]}).json
        a,b=[m["id"] for m in g["members"]]
        path=f"/api/households/{g['id']}"
        e=c.post(path+"/expenses",json={"label":"Rent","category":"Rent","date":"2026-11-01","amount":"100","payer_id":a,"participants":[a,b]}).json
        self.assertEqual(e["suggested_transfers"],[{"sender_id":b,"receiver_id":a,"amount_minor":5000}])
        payment={"sender_id":b,"receiver_id":a,"amount":"50","date":"2026-11-02"}
        self.assertEqual(other.post(path+"/repayments",json=payment).status_code,404)
        p=c.post(path+"/repayments",json=payment)
        self.assertEqual(p.status_code,201)
        self.assertEqual(p.json["suggested_transfers"],[])
        self.assertEqual(len(p.json["repayments"]),1)
        payment["receiver_id"]=b
        self.assertEqual(c.post(path+"/repayments",json=payment).status_code,400)
