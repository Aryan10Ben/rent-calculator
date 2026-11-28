import os
import unittest
from unittest.mock import patch

# Configure isolated database before app initialization.
with patch.dict(os.environ, {"DATABASE_URL":"sqlite:///:memory:", "SECRET_KEY":"test-only-key"}):
    from api.index import app, db

class ApiTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, SESSION_COOKIE_SECURE=False)
        with app.app_context():
            db.drop_all()
            db.create_all()
        self.client = app.test_client()
        self.other = app.test_client()
        self.payload={"roommates":[{"name":"Alice","percentage":1},{"name":"Bob","percentage":2}],"expenses":[{"label":"Rent","amount":"100.00"}],"split_mode":"weighted"}
    def test_flow_and_isolation(self):
        self.assertEqual(self.client.get("/").status_code,200)
        response=self.client.post("/api/calculate",json=self.payload)
        self.assertEqual(response.status_code,200)
        cid=response.json["data"]["calculation_id"]
        self.assertEqual(len(self.client.get("/api/history").json["data"]),1)
        self.assertEqual(self.other.get("/api/history").json["data"],[])
        for kind in ("pdf","excel"):
            self.assertEqual(self.client.get(f"/export/{kind}/{cid}").status_code,200)
            self.assertEqual(self.other.get(f"/export/{kind}/{cid}").status_code,404)
        self.assertNotIn(b"Alice",self.other.get("/export/tableau").data)
    def test_invalid(self):
        self.assertEqual(self.client.post("/api/calculate",json=[]).status_code,400)
        self.payload["expenses"][0]["amount"]="-2"
        self.assertEqual(self.client.post("/api/calculate",json=self.payload).status_code,400)
    def test_formula_injection(self):
        from api.export import safe_cell
        self.assertEqual(safe_cell("=1+1"),"'=1+1")
