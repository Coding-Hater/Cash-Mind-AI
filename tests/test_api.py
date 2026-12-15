import os
import tempfile
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
from cashmind.api import app, attempts


class ApiTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, CASHMIND_DB=temp.name + "/test.db", CASHMIND_HTTPS="0")
        env.start()
        self.addCleanup(env.stop)
        attempts.clear()
        self.c = self.enterContext(TestClient(app))
        self.credentials = dict(email="demo@example.com", password="a test string!")
        self.new_user(self.credentials)
        self.tx = dict(kind="in", amount=2000, issued="2024-01-01", due="2024-01-05",
                       party="An", category="Đơn hàng")
        self.headers = {"If-Match": "1"}

    def new_user(self, credentials):
        r = self.c.post("/api/register", json=dict(**credentials, name="Test", balance=100))
        self.assertEqual(r.status_code, 200, r.text)

    def state(self):
        return self.c.get("/api/state").json()

    def test_session_and_auth(self):
        self.c.post("/api/logout", json={})
        self.assertEqual(self.c.get("/api/state").status_code, 401)
        self.assertEqual(self.c.post("/api/login", json=dict(self.credentials, password="wrong password")).status_code, 401)
        self.assertEqual(self.c.post("/api/login", json=self.credentials).status_code, 200)
        self.assertEqual(self.state()["account"]["name"], "Test")
        self.assertNotIn("password", self.state()["account"])

    def test_cross_origin_rejected(self):
        self.assertEqual(self.c.post("/api/logout", headers={"Origin":"https://other.example"}, json={}).status_code, 403)

    def test_pay_only_once_and_revision(self):
        self.c.post("/api/ledger", headers=self.headers, json=self.tx)
        self.assertEqual(self.c.post("/api/ledger", headers=self.headers, json=self.tx).status_code, 409)
        self.assertEqual(self.c.post("/api/ledger/1/pay", headers={"If-Match":"2"}, json={}).status_code, 200)
        self.assertEqual(self.c.post("/api/ledger/1/pay", headers={"If-Match":"3"}, json={}).status_code, 404)
        s = self.state()
        self.assertEqual(s["account"]["balance"], 2100)
        self.assertIsNotNone(s["rows"][0]["paid"])
        self.assertEqual(self.c.post("/api/forecast", json={}).json()["base"]["end"], 2100)

    def test_separate_accounts(self):
        self.c.post("/api/ledger", headers=self.headers, json=self.tx)
        self.new_user(dict(self.credentials, email="other@example.com"))
        self.assertEqual(self.state()["rows"], [])
        self.assertEqual(self.c.request("DELETE","/api/ledger/1", headers=self.headers, json={}).status_code,404)
        self.assertEqual(self.c.post("/api/ledger/1/pay", headers=self.headers, json={}).status_code,404)
        self.c.post("/api/login", json=self.credentials)
        self.assertEqual(len(self.state()["rows"]), 1)

    def test_csv_atomicity_and_safety(self):
        text = "kind,party,category,amount,issued,due,paid\nin,=1+1,B,120,2024-01-01,2024-01-03,\n"
        bad = self.c.post("/api/import",json={"content":text+"broken,data\n"},headers=self.headers)
        self.assertEqual(bad.status_code,422)
        self.assertEqual(self.state()["rows"],[])
        imported = self.c.post("/api/import",json={"content":text},headers=self.headers)
        self.assertEqual(imported.json(), {"added":1})
        self.assertIn("'=1+1", self.c.get("/api/export").text)
        self.assertEqual(self.state()["account"]["balance"], 100)

    def test_scenario_does_not_persist(self):
        s = self.c.post("/api/forecast", json={"days":7,"cost":300}).json()
        self.assertEqual(s["case"]["end"],-200)
        self.assertEqual(self.state()["account"]["balance"],100)
        self.assertEqual(self.c.post("/api/forecast", json={"days":5}).status_code,422)

    def test_demo_and_answer(self):
        self.c.post("/api/demo",json={})
        self.assertEqual(len(self.state()["rows"]),1651)
        for question, phrase in [("Nếu chi 50 triệu ngày mai thì sao?", "50.000.000"),
                                 ("Có đủ tiền trả lương không?", "25/12/2026"),
                                 ("Có nợ quá hạn?", "quá hạn")]:
            reply=self.c.post("/api/ask",json={"text":question}).json()["reply"]
            self.assertIn(phrase,reply)
