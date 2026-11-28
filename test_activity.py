import unittest
from test_e2e import app,db

class ActivityTests(unittest.TestCase):
    def test_edit_delete_and_isolation(self):
        app.config.update(TESTING=True,SESSION_COOKIE_SECURE=False)
        with app.app_context():
            db.drop_all()
            db.create_all()
        c=app.test_client()
        other=app.test_client()
        g=c.post("/api/households",json={"name":"Flat","members":["A","B"]}).json
        a,b=[m["id"] for m in g["members"]]
        path=f"/api/households/{g['id']}/expenses"
        data={"label":"Rent","category":"Rent","date":"2026-11-01","amount":"100","payer_id":a,"participants":[a,b]}
        result=c.post(path,json=data)
        self.assertEqual(result.status_code,201)
        eid=result.json["expenses"][0]["id"]
        url=f"{path}/{eid}"
        self.assertEqual(other.patch(url,json={"label":"No"}).status_code,404)
        self.assertEqual(other.delete(url).status_code,404)
        data["amount"]="120"
        edited=c.patch(url,json=data)
        self.assertEqual(edited.status_code,200)
        self.assertEqual(edited.json["suggested_transfers"][0]["amount_minor"],6000)
        self.assertEqual(edited.json["activity"][-1]["before"]["amount_minor"],10000)
        self.assertEqual(c.patch(url,json={"label":"November rent"}).status_code,200)
        deleted=c.delete(url)
        self.assertEqual(deleted.status_code,200)
        self.assertEqual(deleted.json["expenses"],[])
        self.assertEqual(deleted.json["suggested_transfers"],[])
        self.assertEqual([a["action"] for a in deleted.json["activity"]],["created","updated","updated","deleted"])
