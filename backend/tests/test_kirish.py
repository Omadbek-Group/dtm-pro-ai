"""Saytga bot orqali kirish: raqam bilan tasdiq, bir martalik, begona kira olmaydi."""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
from test_mustaqil import fresh  # noqa: E402
import kirish  # noqa: E402

BEGONA = 9911


@pytest.fixture
def flow(client, main, bot, monkeypatch):
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    main.BOT_LOGIN_IP.clear()
    main.BOT_LOGIN_TG.clear()
    yield lambda name="": client.post("/api/auth/bot", json={"name": name}, headers={"user-agent": "Mozilla/5.0 (Windows NT 10.0) Chrome/130"}).json()
    with main.db() as c:
        c.execute("DELETE FROM bot_kirish")
        c.execute("DELETE FROM users WHERE tg_login=?", (BEGONA,))
        c.execute("UPDATE users SET tg_id=NULL, tg_login=NULL, tg_kirish=NULL WHERE username='teacher'")


def check(client, r):
    return client.post("/api/auth/bot/check", json={"id": r["id"], "key": r["key"]}).json()


def tap(bot, data, who):
    bot.update(callback_query={"id": "q", "from": {"id": who, "first_name": "Ali", "username": "ali_v"}, "data": data,
                               "message": {"message_id": 5, "chat": {"type": "private", "id": who}, "text": "x"}})


def test_link_number_and_new_student(client, main, bot, flow):
    r = flow()
    assert r["url"].endswith("?start=k_" + r["id"]) and check(client, r)["status"] == "wait"
    bot.say("/start k_" + r["id"], BEGONA)
    msg = bot.sent[-1][1]
    nums = [b["text"] for b in buttons(msg)][:3]
    assert "Windows, Chrome" in msg["text"] and str(r["number"]) in nums and len(set(nums)) == 3 and str(r["number"]) not in msg["text"]
    bot.say("/start k_" + r["id"], ME)                       # so‘rov birinchi ochgan odamniki
    assert "eskirgan" in bot.sent[-1][1]["text"]
    tap(bot, f"/kirish {r['id']} {r['number']}", BEGONA)
    assert client.post("/api/auth/bot/check", json={"id": r["id"], "key": "x"}).json()["status"] == "old"      # kalitsiz token berilmaydi
    d = check(client, r)
    assert d["status"] == "ok" and d["user"]["role"] == "student" and d["user"]["name"] == "Ali"
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + d["token"]}).json()["id"] == d["user"]["id"]
    assert check(client, r)["status"] == "old"               # ikkinchi marta ishlamaydi
    r = flow("@ALI_V")                                        # endi nomini yozsa ham bo‘ladi: xabar botdan o‘zi keladi
    assert bot.sent[-1][1]["chat_id"] == BEGONA
    tap(bot, f"/kirish {r['id']} {r['number']}", BEGONA)
    assert check(client, r)["user"]["id"] == d["user"]["id"]


def test_wrong_number_refusal_and_unknown_name(client, main, bot, flow):
    r = flow()
    bot.say("/start k_" + r["id"], BEGONA)
    tap(bot, f"/kirish {r['id']} {r['number'] % 90 + 10 if r['number'] % 90 + 10 != r['number'] else 11}", BEGONA)
    assert check(client, r) == {"status": "no"}
    n = len(bot.sent)
    r = flow("@hech_kim_yoq")
    assert set(r) == {"id", "key", "number", "url", "minutes"} and len(bot.sent) == n      # nom bor-yo‘qligi bilinmaydi
    bot.say("salom", BEGONA)
    with main.db() as c:
        c.execute("INSERT OR REPLACE INTO bot_ism(tg_id,name) VALUES(?,?)", (BEGONA, "Ali (@ali_v)"))
    r = flow("ali_v")
    tap(bot, f"/kirish {r['id']} yoq", BEGONA)
    assert check(client, r) == {"status": "no"}
    n = len(bot.sent)
    flow("ali_v")
    assert len(bot.sent) == n                                 # «Men emas»dan keyin 10 daqiqa bezovta qilinmaydi


def test_admin_enters_until_password_changes(client, main, bot, flow, T):
    link = client.post("/api/me/telegram/link", headers=T).json()["url"].split("start=")[1]
    bot.say("/start " + link, BEGONA)
    r = flow("teacher")                                       # saytdagi login ham bo‘ladi
    tap(bot, f"/kirish {r['id']} {r['number']}", BEGONA)
    pick = buttons(bot.sent[-1][1])
    assert "admin" in pick[0]["text"] and pick[-1]["callback_data"].endswith(" oq") and check(client, r)["status"] == "wait"
    tap(bot, f"/kirish {r['id']} {r['number']} 999999", BEGONA)      # o‘zganiki emas
    assert check(client, r)["status"] == "wait"
    tap(bot, pick[0]["callback_data"], BEGONA)
    d = check(client, r)
    assert d["user"]["is_admin"] and d["user"]["username"] == "teacher"
    with main.db() as c:
        c.execute("UPDATE users SET tg_kirish=0 WHERE username='teacher'")      # change_password shunday qiladi
        assert kirish.staff(c, BEGONA) == [] and kirish.person(c, "teacher") is None


def test_password_change_turns_bot_login_off():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"), encoding="utf-8").read()
    assert all("tg_kirish=0" in line for line in re.findall(r'"UPDATE users SET password_hash=.*', src) if "tg_login=NULL" in line or "issued_password='1'" in line)


def test_request_expires(client, main, bot, flow):
    r = flow()
    with main.db() as c:
        c.execute("UPDATE bot_kirish SET created_at='2020-01-01T00:00:00'")
    bot.say("/start k_" + r["id"], BEGONA)
    assert "eskirgan" in bot.sent[-1][1]["text"] and check(client, r) == {"status": "old"}


def test_one_account_three_ways(client, main, bot, flow, T, monkeypatch):
    """Bitta akkauntga parol, Google va Telegram bilan kiriladi; ustoz uchun ham."""
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "abc.apps.googleusercontent.com")
    monkeypatch.setattr(main, "verify_google_token", lambda cred: {"sub": cred[:8], "email": cred[:8] + "@gmail.com", "name": "Google odam"})
    google = lambda who, **kw: client.post("/api/auth/google", json={"credential": who * 30, **kw})      # noqa: E731
    assert google("ustoz---", teacher=True).status_code == 404      # ulanmagan: o‘quvchi akkaunti ochilib ketmaydi
    assert client.post("/api/me/google", json={"credential": "ustoz---" * 5}, headers=T).status_code == 200
    assert google("ustoz---", teacher=True).json()["user"]["username"] == "teacher"
    h, u = fresh(client, "Uch_yol")
    assert client.post("/api/me/google", json={"credential": "ustoz---" * 5}, headers=h).status_code == 409      # birovniki
    assert client.get("/api/me/logins", headers=h).json()["google"] == client.get("/api/me/logins", headers=h).json()["telegram"] == ""
    client.post("/api/me/google", json={"credential": "oquvchi-" * 5}, headers=h)
    assert google("oquvchi-").json()["user"]["id"] == u["id"] and google("oquvchi-", teacher=True).status_code == 404

    bot.say("/start " + client.post("/api/me/telegram/link", headers=h).json()["url"].split("start=")[1], BEGONA)
    ask = buttons(bot.sent[-1][1])[0]["callback_data"]
    assert client.get("/api/me/logins", headers=h).json()["telegram"] == ""      # rozilik bermaguncha Telegram bilan kirilmaydi
    bot.press(ask)                                            # boshqa odam bosdi
    assert "ulanmagan" in bot.sent[-1][1]["text"]
    tap(bot, ask, BEGONA)
    assert client.get("/api/me/logins", headers=h).json()["telegram"]
    r = flow()
    bot.say("/start k_" + r["id"], BEGONA)
    tap(bot, f"/kirish {r['id']} {r['number']}", BEGONA)
    assert check(client, r)["user"]["id"] == u["id"]
    with main.db() as c:
        c.execute("UPDATE users SET google_sub=NULL, email='' WHERE google_sub IN ('ustoz---','oquvchi-')")
