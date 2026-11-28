import unittest
from api.rent_tools import occupancy_shares,electricity_charge
from test_e2e import app,db

class RentToolsTests(unittest.TestCase):
    def test_occupancy(self):
        data={"period_days":30,"members":{"1":{"days":30,"weight":"2"},"2":{"days":15,"weight":"1"},"3":{"days":0,"weight":"1"}}}
        self.assertEqual(occupancy_shares(10001,[1,2,3],data)[0],[8001,2000,0])
        data["members"]["2"]["days"]=31
        with self.assertRaises(ValueError): occupancy_shares(10001,[1,2,3],data)
    def test_meter(self):
        total,detail=electricity_charge({"previous":"120.1","current":"130.2","tariff":"8.50","fixed":"25"})
        self.assertEqual(total,11085)
        self.assertEqual(detail["units"],"10.1")
        self.assertEqual(electricity_charge({"previous":"0","current":"0.5","tariff":"0.01"})[0],1)
        with self.assertRaises(ValueError): electricity_charge({"previous":"20","current":"10","tariff":"5"})
    def test_saved_details(self):
        app.config.update(TESTING=True,SESSION_COOKIE_SECURE=False)
        with app.app_context():
            db.drop_all()
            db.create_all()
        c=app.test_client()
        g=c.post("/api/households",json={"name":"Flat","members":["A","B"]}).json
        a,b=[m["id"] for m in g["members"]]
        path=f"/api/households/{g['id']}"
        payload={"label":"Power","category":"Electricity","date":"2026-11-01","amount":"1","payer_id":a,"participants":[a,b],"split_mode":"occupancy","meter":{"previous":"100","current":"110","tariff":"8","fixed":"20"},"occupancy":{"period_days":30,"members":{str(a):{"days":30,"weight":"1"},str(b):{"days":15,"weight":"1"}}}}
        result=c.post(path+"/expenses",json=payload)
        self.assertEqual(result.status_code,201)
        saved=c.get(path).json["expenses"][0]
        self.assertEqual(saved["amount_minor"],10000)
        self.assertEqual(saved["shares"],{str(a):6667,str(b):3333})
        self.assertEqual(saved["details"]["meter"]["units"],"10")
        self.assertEqual(saved["details"]["occupancy"]["members"][str(b)]["days"],15)
        payload["category"]="Rent"
        self.assertEqual(c.post(path+"/expenses",json=payload).status_code,400)
