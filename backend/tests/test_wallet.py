"""Hamyon: bepul sinov, bo‘lim narxi yechilishi, chek bilan to‘ldirish, admin tasdig‘i, mockni hamyondan to‘lash."""
import base64
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402

def png_b64():
    import pymupdf
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 30), False)
    pix.clear_with(200)
    return "data:image/png;base64," + base64.b64encode(pix.tobytes("png")).decode()


def turn_on(client, T, **kw):
    body = {"practice_paid": True, "free_trials": 1, "card": "8600 1234 5678 9012", "holder": "VALIYEV O.", "note": ""}
    body.update(kw)
    r = client.put("/api/teacher/pay_settings/platform", json=body, headers=T)
    assert r.status_code == 200, r.text


def test_free_trial_then_paid_from_wallet(client, main, S, T):
    turn_on(client, T)
    w = client.get("/api/wallet", headers=S).json()
    assert w["balance"] == 50000 and w["free_left"] == 1 and w["pay_to"]["card"].startswith("8600")
    # 1-urinish — bepul sinov
    a1 = client.post("/api/attempts/start", json={"kind": "ielts", "part": "listening"}, headers=S).json()
    assert a1["free_trial"] is True and a1["paid"] == 0
    # shu urinishni qayta ochish pul yechmaydi
    again = client.post("/api/attempts/start", json={"kind": "ielts", "part": "listening"}, headers=S).json()
    assert again["id"] == a1["id"]
    # 2-urinish — hamyondan Reading narxi (5 000)
    a2 = client.post("/api/attempts/start", json={"kind": "ielts", "part": "reading"}, headers=S).json()
    assert a2["paid"] == 5000
    w = client.get("/api/wallet", headers=S).json()
    assert w["balance"] == 45000 and w["free_left"] == 0
    assert [h["kind"] for h in w["history"][:2]] == ["exam", "free"]
    # mablag‘ yetmasa — 402
    client.post(f"/api/teacher/students/{me_id(client, S)}/balance", json={"amount": -45000, "note": "test"}, headers=T)
    r = client.post("/api/attempts/start", json={"kind": "ielts", "part": "writing"}, headers=S)
    assert r.status_code == 402 and "yetarli emas" in r.json()["detail"]


def me_id(client, S):
    r = client.get("/api/auth/me", headers=S).json()
    return (r.get("user") or r)["id"]


def test_topup_with_receipt_and_admin_decision(client, main, S, T):
    turn_on(client, T, free_trials=0)
    r = client.post("/api/wallet/topup", json={"amount": 20000, "receipt": {"filename": "chek.png", "data": png_b64()}},
                    headers=S)
    assert r.status_code == 200, r.text
    tid = r.json()["topup"]["id"]
    assert r.json()["topup"]["receipt_url"].startswith("/api/media/")
    for fn in ("a.txt", "fake.png"):   # rasm bo‘lmagan fayl (nomi .png bo‘lsa ham) qabul qilinmaydi
        bad = client.post("/api/wallet/topup", json={"amount": 20000, "receipt": {"filename": fn, "data": "aGVsbG8gd29ybGQ="}},
                          headers=S)
        assert bad.status_code == 422
    lst = client.get("/api/teacher/topups", headers=T).json()
    assert lst["summary"]["pending"] == 1 and lst["rows"][0]["student_name"]
    # rad etishda sabab shart
    assert client.post(f"/api/teacher/topups/{tid}/decide", json={"approve": False}, headers=T).status_code == 422
    # admin chekdagi haqiqiy summani (19 000) tasdiqlaydi
    ok = client.post(f"/api/teacher/topups/{tid}/decide", json={"approve": True, "amount": 19000}, headers=T)
    assert ok.status_code == 200
    assert client.post(f"/api/teacher/topups/{tid}/decide", json={"approve": True}, headers=T).status_code == 409
    w = client.get("/api/wallet", headers=S).json()
    assert w["balance"] == 69000 and w["topups"][0]["status"] == "approved"
    assert client.get("/api/teacher/topups?status=approved", headers=T).json()["summary"]["month_income"] == 19000
    # o‘quvchi admin bo‘limini ko‘ra olmaydi
    assert client.get("/api/teacher/topups", headers=S).status_code == 403


def test_mock_paid_from_wallet(client, main, S, T):
    mocks = client.get("/api/mocks", headers=S).json()
    m = next(x for x in mocks if x["state"] == "open" and x["price"] > 0)
    client.post(f"/api/mocks/{m['id']}/register", headers=S)
    assert client.post("/api/attempts/start", json={"mock_id": m["id"]}, headers=S).status_code == 402
    r = client.post(f"/api/mocks/{m['id']}/pay", headers=S).json()
    assert r["balance"] == 50000 - m["price"]
    assert client.post("/api/attempts/start", json={"mock_id": m["id"]}, headers=S).status_code == 200
    # ikkinchi marta to‘lov yechilmaydi
    assert client.post(f"/api/mocks/{m['id']}/pay", headers=S).json()["ok"] is True
    assert client.get("/api/wallet", headers=S).json()["balance"] == 50000 - m["price"]


def test_center_card_and_free_practice_switch(client, main, S, T):
    turn_on(client, T, practice_paid=False)
    a = client.post("/api/attempts/start", json={"kind": "cefr", "part": "reading"}, headers=S).json()
    assert a["paid"] == 0 and a["free_trial"] is False
    st = client.get("/api/teacher/pay_settings", headers=T).json()
    assert st["editable"] is True and st["platform"]["practice_paid"] is False
