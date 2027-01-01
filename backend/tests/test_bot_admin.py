"""Botdagi admin paneli: huquq sayt akkauntidan, amallar saytdagi bilan bir xil, markaz admini faqat o‘z markazida."""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_ikki_fan import choose, staff  # noqa: E402
from test_mustaqil import fresh  # noqa: E402
import bot_admin  # noqa: E402
import telegram  # noqa: E402

ALFA, BETA = 8101, 8102
PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="


@pytest.fixture
def panel(client, main, T, bot, monkeypatch):
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    b, B = center(client, T, "Beta markaz", "beta_admin")
    for who, h in ((ALFA, A), (BETA, B)):
        bot.say("/start " + client.post("/api/me/telegram/link", headers=h).json()["url"].split("start=")[1], who)

    class P:
        ids, heads = (a, b), (A, B)

        def tap(self, act, who=ALFA):
            bot.update(callback_query={"id": "q", "from": {"id": who}, "data": f"/admin {act}".strip(), "message": {"chat": {"type": "private", "id": who}, "text": "x"}})
            return bot.sent[-1][1]

        def reply(self, text, who=ALFA):
            bot.update(message={"chat": {"type": "private", "id": who}, "from": {"id": who}, "text": text, "reply_to_message": {"text": bot.sent[-1][1]["text"]}})
            return bot.sent[-1][1]
    return P()


def acts(p):
    return [b.get("callback_data", "") for b in buttons(p)]


def test_only_linked_admins(client, main, bot, panel):
    assert "/admin tolov" in acts(panel.tap("")) and "/admin nusxa" not in acts(panel.tap(""))      # zaxira nusxa faqat dasturchida
    bot.say("/admin")
    assert "adminlar uchun" in bot.sent[-1][1]["text"]
    _, K = staff(client, panel.heads[0], "Kimyo", "alfa_kimyo")
    bot.say("/start " + client.post("/api/me/telegram/link", headers=K).json()["url"].split("start=")[1], 8103)
    assert "adminlar uchun" in panel.tap("ustoz", 8103)["text"]
    with main.db() as c:
        c.execute("UPDATE users SET tg_kirish=0 WHERE username='alfa_admin'")      # paroli almashgan: bot qayta ulanmaguncha
    assert "qayta ulang" in panel.tap("tolov")["text"]
    with main.db() as c:
        c.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('bot_admin','8104')")
    limited = panel.tap("tolov", 8104)      # bot admini, sayt akkaunti yo‘q
    assert "admin akkauntingizga kiring" in limited["text"] and "/hammaga" in acts(limited)
    with main.db() as c:
        c.execute("DELETE FROM meta WHERE key='bot_admin'")


def test_add_teacher_find_and_new_password(client, main, bot, panel):
    assert panel.tap("yangi")["reply_markup"]["force_reply"]
    assert "Mana bunday" in panel.reply("Aziza")["text"]
    panel.tap("yangi")
    out = panel.reply("Shahlo Choriyeva, kimyo")["text"]
    user, pw = re.search(r"Login: (\S+)\nParol: (\S+)", out).groups()
    who = client.post("/api/auth/login", json={"username": user, "password": pw}).json()["user"]
    assert (who["subject"], who["center_id"], who["name"]) == ("Kimyo", panel.ids[0], "Shahlo Choriyeva")
    panel.tap("top")
    found = panel.reply("shahlo")
    assert acts(found)[0] == f"/admin o{who['id']}"
    panel.tap("top", BETA)
    assert "Hech kim" in panel.reply("shahlo", BETA)["text"]      # boshqa markaz ko‘rmaydi
    assert "⚠️" in panel.tap(f"p{who['id']} ha", BETA)["text"] and "Login:" not in panel.tap(f"o{who['id']}", BETA)["text"]
    assert f"/admin p{who['id']}" in acts(panel.tap(f"o{who['id']}"))
    assert f"/admin p{who['id']} ha" in acts(panel.tap(f"p{who['id']}"))      # avval so‘raydi
    assert client.post("/api/auth/login", json={"username": user, "password": pw}).status_code == 200
    new = re.search(r"Yangi parol: (\S+)", panel.tap(f"p{who['id']} ha")["text"])[1]
    assert client.post("/api/auth/login", json={"username": user, "password": pw}).status_code == 401
    assert client.post("/api/auth/login", json={"username": user, "password": new}).json()["user"]["must_change_password"]


def test_topup_from_notice_to_balance(client, main, bot, panel):
    h, _ = fresh(client, "Tolov_1")
    choose(client, h, center_id=panel.ids[0])
    pay = lambda n: client.post("/api/wallet/topup", headers=h, json={"amount": n, "receipt": {"filename": "chek.png", "data": PNG}})      # noqa: E731
    bot.sent.clear()
    assert pay(20000).status_code == 200
    note, = [p for m, p in bot.sent if p.get("chat_id") == ALFA]
    assert "20 000" in note["text"] and not [p for m, p in bot.sent if p.get("chat_id") == BETA]
    tid = acts(note)[0].split()[1]
    show = panel.tap(tid)
    assert "sendPhoto" in [m for m, _ in bot.sent] and f"/admin {tid} ha" in acts(show)
    assert "⚠️" in panel.tap(tid + " ha", BETA)["text"]
    assert "20 000" in panel.tap(tid + " ha")["text"] and client.get("/api/wallet", headers=h).json()["balance"] == 20000
    assert "ko‘rib chiqilgan" in panel.tap(tid + " ha")["text"] and client.get("/api/wallet", headers=h).json()["balance"] == 20000
    pay(5000)
    tid = acts(panel.tap("tolov"))[0].split()[1]
    panel.tap(tid + " r1")
    assert client.get("/api/wallet", headers=h).json()["balance"] == 20000
    assert "To‘lov" not in panel.tap("tolov")["text"] or "yo‘q" in bot.sent[-1][1]["text"]


def test_student_password_and_developer_tools(client, main, bot, panel, T):
    h, _ = fresh(client, "Unutgan_1")
    uid = client.get("/api/auth/me", headers=h).json()["id"]
    choose(client, h, center_id=panel.ids[0])
    assert "Yangi parol" in panel.tap(f"p{uid} ha")["text"] and client.get("/api/auth/me", headers=h).status_code == 401
    bot.say("/start " + client.post("/api/me/telegram/link", headers=T).json()["url"].split("start=")[1], 8105)
    client.post("/api/feedback", headers=panel.heads[0], json={"kind": "taklif", "text": "Ko‘proq savol qo‘shing"})
    out = panel.tap("taklif", 8105)
    assert "Ko‘proq savol" in out["text"]
    assert "Ko‘proq savol" not in panel.tap(acts(out)[0].removeprefix("/admin "), 8105)["text"]
    assert "O‘quvchilar:" in panel.tap("zzz", 8105)["text"]
    with main.db() as c:
        c.execute("UPDATE users SET tg_id=NULL, tg_kirish=NULL WHERE username='teacher'")


def test_callbacks_fit_telegram():
    assert all(len(b["callback_data"].encode()) <= 64 for row in bot_admin.topup({"id": 10**11, "student_name": "x", "username": "x", "amount": 1, "created_at": "",
               "note": "", "balance": 0})[1]["inline_keyboard"] for b in row)


def test_main_admin_adds_and_removes_bot_admins(client, main, bot, panel, monkeypatch):
    """Bosh admin @nom bilan admin qo‘shadi; ismiga «(@nom)» deb yozib olgan begona o‘tmaydi; yangi admin boshqani qo‘sha olmaydi."""
    BOSS, NEW, FAKE = 9100, 9101, 9000
    old = telegram.api
    monkeypatch.setattr(telegram, "api", lambda m, **p: {"username": "Yordamchi1" if p["chat_id"] == NEW else ""} if m == "getChat" and p["chat_id"] in (NEW, FAKE) else old(m, **p))
    with main.db() as c:
        was = c.execute("SELECT value FROM meta WHERE key='bot_admin'").fetchone()
        c.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('bot_admin',?)", (str(BOSS),))
        c.executemany("INSERT OR REPLACE INTO bot_ism(tg_id,name) VALUES(?,?)", [(FAKE, "Soxta (@yordamchi1)"), (NEW, "Nodira (@Yordamchi1)")])
    try:
        last = lambda: next(p for m, p in reversed(bot.sent) if m == "sendMessage")      # noqa: E731
        bot.say("/admin adminlar", NEW)
        assert "adminlar uchun" in last()["text"]
        bot.say("/admin qosh @yordamchi1", BOSS)
        assert "Nodira" in last()["text"] and last()["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"/admin a{NEW} ha"
        bot.say("/admin qosh @yoq_odam", BOSS)
        assert "topilmadi" in last()["text"]
        bot.say(f"/admin a{NEW} ha", BOSS)
        assert "1. Nodira" in last()["text"]
        bot.say("/admin", NEW)
        assert "Bot admini" in last()["text"]
        bot.say(f"/admin a{FAKE} ha", NEW)
        with main.db() as c:
            assert main.bot_admin.extra(c) == [NEW] and main.is_dev_chat(c, NEW) and not main.is_dev_chat(c, FAKE) and NEW in main.dev_chats(c)
        bot.say(f"/admin a{NEW} yoq", BOSS)
        with main.db() as c:
            assert main.bot_admin.extra(c) == [] and not main.is_dev_chat(c, NEW)
    finally:
        with main.db() as c:
            c.execute("DELETE FROM meta WHERE key IN ('bot_admin','bot_admins')")
            c.execute("DELETE FROM bot_ism WHERE tg_id IN (?,?)", (NEW, FAKE))
            if was:
                c.execute("INSERT INTO meta(key,value) VALUES('bot_admin',?)", (was["value"],))
