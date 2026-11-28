import unittest
from test_e2e import app, db
from api.ledger import split_entry

class LedgerTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, SESSION_COOKIE_SECURE=False)
        with app.app_context():
            db.drop_all()
            db.create_all()
        self.client=app.test_client()
        self.other=app.test_client()
    def test_ledger(self):
        group=self.client.post("/api/households",json={"name":"Flat","members":["A","B","C"]})
        self.assertEqual(group.status_code,201)
        g=group.json
        ids=[m["id"] for m in g["members"]]
        path=f"/api/households/{g['id']}"
        data={"label":"Rent","category":"Rent","date":"2026-11-01","amount":"100.01","payer_id":ids[0],"participants":ids[1:],"split_mode":"weighted","values":{str(ids[1]):"2",str(ids[2]):"1"}}
        self.assertEqual(self.other.get(path).status_code,404)
        self.assertEqual(self.other.post(path+"/expenses",json=data).status_code,404)
        result=self.client.post(path+"/expenses",json=data)
        self.assertEqual(result.status_code,201)
        self.assertEqual(sum(result.json["expenses"][0]["shares"].values()),10001)
        self.assertEqual(len(self.client.get(path).json["expenses"]),1)
        self.assertEqual(self.other.get("/api/households").json,[])
        data["participants"]=[99999]
        self.assertEqual(self.client.post(path+"/expenses",json=data).status_code,400)
    def test_methods(self):
        data={"amount":"10.01","payer_id":1,"participants":[1,2]}
        self.assertEqual(split_entry(data,{1,2})[3],{"1":501,"2":500})
        data.update(split_mode="exact",values={"1":"0","2":"10.01"})
        self.assertEqual(split_entry(data,{1,2})[3],{"1":0,"2":1001})
        data.update(split_mode="percentage",values={"1":"0","2":"100"})
        self.assertEqual(split_entry(data,{1,2})[3],{"1":0,"2":1001})
        data["values"]["2"]="99"
        with self.assertRaises(ValueError): split_entry(data,{1,2})
