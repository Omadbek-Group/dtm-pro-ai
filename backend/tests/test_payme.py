"""Payme: kalit tekshiruvi, to‘lov bir marta tushishi, takror so‘rov, 12 soat, bekor qilish va pulni qaytarish, sinov rejimi, sayt va bot."""
import base64
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
import payme  # noqa: E402

KEY = "sinov-kalit"


@pytest.fixture
def pay(client, main, S, monkeypatch):
    monkeypatch.setenv("PAYME_MERCHANT", "kassa1")
    monkeypatch.setenv("PAYME_KEY", KEY)
    monkeypatch.delenv("PAYME_TEST", raising=False)
    clock = {"ms": 1_800_000_000_000}
    real = main.time.time
    monkeypatch.setattr(main.time, "time", lambda: clock["ms"] / 1000 if clock["ms"] else real())

    class P:
        time = clock

        def rpc(self, method, key=KEY, **params):
            auth = {"Authorization": "Basic " + base64.b64encode(f"Paycom:{key}".encode()).decode()}
            r = client.post("/api/payme", json={"jsonrpc": "2.0", "id": 7, "method": method, "params": params}, headers=auth)
            assert r.status_code == 200 and r.json()["id"] == 7
            return r.json().get("result") or r.json()["error"]["code"]

        def order(self, amount=20000):
            r = client.post("/api/wallet/payme", json={"amount": amount}, headers=S)
            assert r.status_code == 200, r.text
            host, _, token = r.json()["url"].rpartition("/")
            assert host == "https://checkout.paycom.uz"
            p = dict(x.split("=", 1) for x in base64.b64decode(token).decode().split(";"))
            assert p["m"] == "kassa1" and p["a"] == str(amount * 100) and KEY not in r.text
            return p["ac.order_id"]

        def create(self, tx, oid, amount=2_000_000):
            return self.rpc("CreateTransaction", id=tx, time=clock["ms"], amount=amount, account={"order_id": oid})

        def wallet(self):
            return client.get("/api/wallet", headers=S).json()
    yield P()
    with main.db() as c:
        c.execute("DELETE FROM payme_tx")
        c.execute("DELETE FROM payme_order")


def test_only_payme_can_call(client, main, pay):
    for key in ("", "xato", KEY + " "):
        assert pay.rpc("CheckPerformTransaction", key=key, amount=1, account={}) == -32504
    for h in ({}, {"Authorization": "Bearer " + KEY}, {"Authorization": "Basic ???"}):
        assert client.post("/api/payme", content=b"{", headers=h).json()["error"]["code"] == -32504
    ok = {"Authorization": "Basic " + base64.b64encode(f"Paycom:{KEY}".encode()).decode()}
    assert [client.post("/api/payme", content=b, headers=ok).json()["error"]["code"] for b in (b"{", b"[]", b'{"id":1,"method":"X"}', b'{"id":1,"method":"X","params":{}}')] == [-32700, -32600, -32600, -32601]
    e = client.post("/api/payme", json={"id": 1, "method": "CheckTransaction", "params": {"id": "yoq"}}, headers=ok).json()["error"]
    assert e["code"] == -31003 and set(e["message"]) == {"uz", "ru", "en"}


def test_paid_once_even_if_asked_twice(client, main, pay, S, T):
    before, oid = pay.wallet()["balance"], pay.order()
    assert pay.rpc("CheckPerformTransaction", amount=2_000_000, account={"order_id": oid}) == {"allow": True}
    assert pay.rpc("CheckPerformTransaction", amount=20_000, account={"order_id": oid}) == -31001
    for bad in ("999999", "", "x", None, "²"):
        assert pay.rpc("CheckPerformTransaction", amount=2_000_000, account={"order_id": bad}) == -31050
    assert pay.create("t1", oid, 100) == -31001
    a = pay.create("t1", oid)
    assert a["state"] == 1 and pay.wallet()["balance"] == before       # yaratilgani hali to‘langani emas
    pay.time["ms"] += 5000
    assert pay.create("t1", oid) == a and pay.create("t2", oid) == -31008
    with ThreadPoolExecutor(6) as ex:
        out = list(ex.map(lambda _: pay.rpc("PerformTransaction", id="t1"), range(6)))
    assert all(o == out[0] and o["state"] == 2 for o in out)
    w = pay.wallet()
    assert w["balance"] == before + 20000 and w["topups"][0]["status"] == "approved" and "Payme" in w["topups"][0]["note"]
    assert pay.rpc("CheckPerformTransaction", amount=2_000_000, account={"order_id": oid}) == -31051
    rows = client.get("/api/teacher/topups?status=approved", headers=T).json()
    assert rows["rows"][0]["amount"] == 20000 and rows["summary"]["month_income"] >= 20000
    s = pay.rpc("CheckTransaction", id="t1")
    assert (s["state"], s["cancel_time"], s["reason"]) == (2, 0, None) and s["perform_time"] == pay.time["ms"]


def test_refund_takes_money_back_or_is_refused(client, main, pay, S, T):
    before, oid = pay.wallet()["balance"], pay.order()
    pay.create("r1", oid), pay.rpc("PerformTransaction", id="r1")
    me = client.get("/api/auth/me", headers=S).json()
    spend = lambda n: client.post(f"/api/teacher/students/{(me.get('user') or me)['id']}/balance", json={"amount": n, "note": "x"}, headers=T)      # noqa: E731
    have = pay.wallet()["balance"]
    spend(-have)                                                       # pul sarflangan: qaytarib bo‘lmaydi, minusga tushmaydi
    assert pay.rpc("CancelTransaction", id="r1", reason=5) == -31007 and pay.wallet()["balance"] == 0
    assert pay.rpc("CheckTransaction", id="r1")["state"] == 2
    spend(have)
    a = pay.rpc("CancelTransaction", id="r1", reason=5)
    pay.time["ms"] += 9000
    assert a["state"] == -2 and pay.rpc("CancelTransaction", id="r1", reason=5) == a
    w = pay.wallet()
    assert w["balance"] == before and w["topups"][0]["status"] == "rejected" and w["history"][0]["kind"] == "qaytim"
    assert pay.rpc("PerformTransaction", id="r1") == -31008 and pay.create("r2", oid) == -31051


def test_unfinished_payment_expires(client, main, pay):
    before, oid = pay.wallet()["balance"], pay.order()
    start = pay.time["ms"]
    pay.create("e1", oid)
    pay.time["ms"] += payme.TIMEOUT + 1
    assert pay.rpc("PerformTransaction", id="e1") == -31008
    s = pay.rpc("CheckTransaction", id="e1")
    assert (s["state"], s["reason"]) == (-1, 4) and pay.wallet()["balance"] == before
    assert pay.create("e2", oid)["state"] == 1                         # o‘sha buyurtmani qayta to‘lasa bo‘ladi
    a = pay.rpc("CancelTransaction", id="e2", reason=3)
    assert a["state"] == -1 and pay.rpc("PerformTransaction", id="e2") == -31008 and pay.wallet()["balance"] == before
    rows = pay.rpc("GetStatement", **{"from": start, "to": pay.time["ms"]})["transactions"]
    assert [r["id"] for r in rows] == ["e1", "e2"] and rows[0]["transaction"] != rows[1]["transaction"] and rows[0]["account"] == {"order_id": oid}
    assert pay.rpc("GetStatement", **{"from": 0, "to": 1}) == {"transactions": []}


def test_sandbox_never_gives_money(client, main, pay, S, T, monkeypatch):
    real = pay.order()
    monkeypatch.setenv("PAYME_TEST", "1")
    before = pay.wallet()
    assert not before["payme"] and client.post("/api/wallet/payme", json={"amount": 5000}, headers=S).status_code == 409
    assert pay.create("s0", real) == -31050                            # test kartasi bilan haqiqiy buyurtma to‘lanmaydi
    assert client.post("/api/teacher/payme/sinov", headers=S).status_code == 403
    oid = str(client.post("/api/teacher/payme/sinov", headers=T).json()["order_id"])
    pay.create("s1", oid, 100_000)
    assert pay.rpc("PerformTransaction", id="s1")["state"] == 2 and pay.wallet()["balance"] == before["balance"]
    assert pay.rpc("CancelTransaction", id="s1", reason=5)["state"] == -2
    s = client.get("/api/teacher/pay_settings", headers=T)
    assert s.json()["payme"]["state"] == "sinov" and KEY not in s.text
    monkeypatch.delenv("PAYME_TEST")
    assert pay.rpc("CheckPerformTransaction", amount=100_000, account={"order_id": oid}) == -31050


def test_center_students_pay_too_and_hidden_when_not_connected(client, main, pay, S, monkeypatch):
    assert pay.wallet()["payme"]
    for bad in (999, 5_000_001):
        assert client.post("/api/wallet/payme", json={"amount": bad}, headers=S).status_code == 422
    monkeypatch.setattr(main, "card_for", lambda c, cid: {"card": "8600", "holder": "", "note": "", "owner": "Markaz", "center": True})
    assert pay.wallet()["payme"] and client.post("/api/wallet/payme", json={"amount": 5000}, headers=S).status_code == 200      # markaz kartasi bo‘lsa ham
    monkeypatch.delenv("PAYME_KEY")
    assert not pay.wallet()["payme"] and client.post("/api/wallet/payme", json={"amount": 5000}, headers=S).status_code == 409
    assert pay.rpc("CheckTransaction", key="", id="x") == -32504       # kalit qo‘yilmagan serverga bo‘sh kalit bilan kirib bo‘lmaydi


def test_bot_gives_payment_link_and_says_when_paid(client, main, bot, pay, monkeypatch):
    bot.press("/hamyon toldir")
    assert "/hamyon 20000" in [b["callback_data"] for b in buttons(bot.sent[-1][1])]
    bot.say("/hamyon 35000")
    url = buttons(bot.sent[-1][1])[0]["url"]
    oid = base64.b64decode(url.rpartition("/")[2]).decode().split("ac.order_id=")[1].split(";")[0]
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a))
    n = len(bot.sent)
    pay.create("b1", oid, 3_500_000), pay.rpc("PerformTransaction", id="b1"), pay.rpc("PerformTransaction", id="b1")
    assert len(bot.sent) == n + 1 and "35 000" in bot.sent[-1][1]["text"].replace("\xa0", " ") and bot.sent[-1][1]["chat_id"] == ME
    bot.say("/hamyon 9999999")
    assert "⚠️" in bot.sent[-1][1]["text"]
