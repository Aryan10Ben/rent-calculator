import unittest
from test_e2e import app,db

class AuthTests(unittest.TestCase):
    def test_accounts_and_invites(self):
        app.config.update(TESTING=True,SESSION_COOKIE_SECURE=False)
        with app.app_context():db.drop_all();db.create_all()
        a=app.test_client();b=app.test_client();c=app.test_client()
        g=a.post("/api/households",json={"name":"Home","members":["A","B"]}).json
        path=f"/api/households/{g['id']}"
        def headers(client):return {"X-CSRF-Token":client.get("/api/session").json["csrf"]}
        def register(client,u):
            return client.post("/api/account/register",json={"username":u,"password":"long-test-password"},headers=headers(client))
        self.assertEqual(register(a,"owner").status_code,201)
        self.assertEqual(register(b,"editor").status_code,201)
        self.assertEqual(a.get(path).status_code,200)
        self.assertEqual(b.get(path).status_code,404)
        self.assertEqual(a.post(path+"/invites",json={}).status_code,403)
        code=a.post(path+"/invites",json={},headers=headers(a)).json["code"]
        self.assertEqual(b.post("/api/account/join",json={"code":code},headers=headers(b)).status_code,200)
        self.assertEqual(b.get(path).status_code,200)
        self.assertEqual(b.post(path+"/invites",json={},headers=headers(b)).status_code,404)
        self.assertEqual(register(c,"third").status_code,201)
        self.assertEqual(c.post("/api/account/join",json={"code":code},headers=headers(c)).status_code,400)
        access=a.get(path+"/sharing").json["editors"][0]["id"]
        self.assertEqual(a.delete(path+f"/editors/{access}",headers=headers(a)).status_code,200)
        self.assertEqual(b.get(path).status_code,404)
        self.assertEqual(a.post("/api/account/logout",json={},headers=headers(a)).status_code,200)
        self.assertEqual(a.get(path).status_code,404)
        self.assertEqual(a.post("/api/account/login",json={"username":"owner","password":"long-test-password"},headers=headers(a)).status_code,200)
        self.assertEqual(a.get(path).status_code,200)
        self.assertEqual(a.post(path+"/budgets",json={"month":"2026-11","amount":100},headers={**headers(a),"Origin":"https://evil.example"}).status_code,403)
