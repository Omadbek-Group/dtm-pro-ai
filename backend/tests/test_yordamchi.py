"""Bot yordamchi sifatida: matndan savol tuzadi, quizni odamning o‘z kanaliga chiqaradi, platforma haqida gapirib beradi."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import bot, buttons  # noqa: F401,E402
from test_kod import docx_file  # noqa: E402
import importer  # noqa: E402
import loyiha  # noqa: E402
import qoralama  # noqa: E402
import speaking  # noqa: E402
import telegram  # noqa: E402

LOLA, VALI, KANAL, GURUH = 8901, 8902, -1009, -1010
MATN = "Fotosintez o‘simlik bargida kechadi. Xlorofill yorug‘likni yutadi, suv parchalanadi va kislorod ajraladi. " * 6


@pytest.fixture
def me(client, main, bot, monkeypatch):
    calls, state = [], {"role": "creator", "down": False, "n": 0}

    def ai(path, body, timeout):
        assert path == "/api/ask" and len(body["text"]) <= 500 and len(body["board"]) <= 6000      # Gapir chegaralari
        calls.append(body)
        if state["down"]:
            raise speaking.GapirError("AI hozir javob bera olmadi")
        if body["title"] != "Test tuzish":
            return json.dumps({"question": "", "say": "Saytda IELTS bor.", "board": [{"kind": "example", "text": "**/imtihon**", "uz": ""}]}).encode()
        rows = []
        for _ in range(5):
            state["n"] += 1
            rows.append({"kind": "example", "text": f"{state['n']}-savol nima? || a || b || togri || d || 3", "uz": "matnda bor"})
        rows += [{"kind": "example", "text": t, "uz": ""} for t in ("Chala || a || b || 1", "Takror || a || a || b || c || 1", "Raqamsiz || a || b || c || d || yo‘q")]
        return json.dumps({"question": "", "say": "Mana", "board": rows}).encode()
    monkeypatch.setattr(speaking, "SECRET", "test-secret")
    monkeypatch.setattr(speaking, "api", ai)
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)
    files = {"maruza": docx_file(MATN)}
    monkeypatch.setattr(telegram, "download", lambda fid: files[fid])
    fake = telegram.api
    monkeypatch.setattr(telegram, "api", lambda method, **p: {"status": state["role"]} if method == "getChatMember" and p["chat_id"] in (KANAL, GURUH) else fake(method, **p))

    class Me:
        def send(self, who=LOLA, **kw):
            bot.update(message={"chat": {"type": "private", "id": who}, "from": {"id": who, "first_name": "Lola"}, "message_id": 5, **kw})
            return self.last()

        def press(self, data, src=None, who=LOLA):
            bot.update(callback_query={"id": "q", "from": {"id": who, "first_name": "Lola"}, "data": data, "message": {
                "chat": {"type": "private", "id": who}, "message_id": 6, "text": "x", **({"reply_to_message": {"message_id": 5, **src}} if src else {})}})
            return self.last()

        def last(self):
            return next(p for m, p in reversed(bot.sent) if m == "sendMessage")

        def join(self, chat, kind, status, who=LOLA, old="left"):
            bot.update(my_chat_member={"chat": {"type": kind, "id": chat, "title": "Mening joyim"}, "from": {"id": who}, "old_chat_member": {"status": old}, "new_chat_member": {"status": status}})
    m = Me()
    m.calls, m.state = calls, state
    bot.sent.clear()
    yield m
    with main.db() as c:
        for (i,) in c.execute("SELECT id FROM users WHERE tg_id IN (?,?)", (LOLA, VALI)).fetchall():
            c.execute("DELETE FROM key_tests WHERE owner_id=?", (i,)), c.execute("DELETE FROM users WHERE id=?", (i,))


def data(p):
    return [b.get("callback_data") for b in buttons(p)]


def quiz(me):
    """Mavzudan tuzilib tasdiqlangan quiz kodi."""
    me.send(text="/yarat Fotosintez")
    draft = me.press("/tuz 5", {"text": "/yarat Fotosintez"})
    me.press(next(d for d in data(draft) if d.endswith(" ok")))
    return next(d for d in data(me.press("/quizlarim")) if d and d.startswith("/quizlarim ")).split()[1]


def test_material_becomes_a_quiz(main, bot, me):
    p = me.send(text=MATN)                                     # uzun matn: savol tuzish yoki javob
    assert data(p) == ["/tuz 5", "/tuz 10", "/tuz 20", "/javob"] and p["reply_parameters"]["message_id"] == 5 and not me.calls
    p = me.press("/tuz 10", {"text": MATN})
    assert "10 ta savol" in p["text"] and "AI topdi" in p["text"] and len(me.calls) == 2
    with main.db() as c:
        qs = json.loads(c.execute("SELECT questions FROM key_drafts ORDER BY id DESC LIMIT 1").fetchone()[0])
    assert all(q["options"][ord(q["answer"]) - 65] == "togri" and q["by"] == "ai" and len(q["options"]) == 4 for q in qs)
    # fayl: tayyor savoli yo‘q, matni bor
    doc = {"document": {"file_id": "maruza", "file_name": "Maruza.docx"}}
    assert data(me.send(**doc)) == ["/tuz 5", "/tuz 10", "/tuz 20"]
    assert "Maruza" in me.press("/tuz 5", doc)["text"]
    me.press("/javob", {"text": MATN})
    assert me.calls[-1]["title"] == "Erkin savol" and "Xlorofill" in me.calls[-1]["board"]
    me.state["down"] = True
    assert "⚠️" in me.press("/tuz 5", {"text": MATN})["text"]
    n = len(me.calls)
    me.send(text="/tuz 5")                                     # qo‘lda yozilsa AI chaqirilmaydi
    assert len(me.calls) == n


def test_quiz_goes_to_own_channel(main, bot, me):
    code = quiz(me)
    assert "ulang" in me.press(f"/yubor {code}")["text"]        # hali kanal ulanmagan
    me.join(KANAL, "channel", "administrator")
    assert "quizlaringizni shu kanalga" in me.last()["text"]
    assert f"/yubor {code} {KANAL}" in data(me.press(f"/yubor {code}")) and "Mening joyim" in me.press("/chatlarim")["text"]
    assert f"/yubor {code} {KANAL} savol" in data(me.press(f"/yubor {code} {KANAL}"))
    bot.sent.clear()
    me.press(f"/yubor {code} {KANAL} havola")
    post, = [p for m, p in bot.sent if p.get("chat_id") == KANAL]
    assert code in post["text"] and f"start=t_{code}" in buttons(post)[0]["url"]
    me.press(f"/yubor {code} {KANAL} havola")                   # ikkinchi bosish kanalga takror chiqarmaydi
    assert "bugun" in me.last()["text"] and len([1 for m, p in bot.sent if p.get("chat_id") == KANAL]) == 1
    bot.sent.clear()
    me.press(f"/yubor {code} {KANAL} savol")
    polls = [p for m, p in bot.sent if m == "sendPoll"]
    assert len(polls) == 5 and all(p["is_anonymous"] and p["type"] == "quiz" and "open_period" not in p and p["chat_id"] == KANAL for p in polls)
    # begona odam, adminlikdan olingan odam va botdan olingan kanal
    bot.sent.clear()
    me.press(f"/yubor {code} {KANAL} savol", who=VALI)
    me.join(GURUH, "channel", "administrator")
    me.state["role"] = "left"
    assert "admini emassiz" in me.press(f"/yubor {code} {GURUH} havola")["text"]
    me.join(KANAL, "channel", "left", old="administrator")
    me.press(f"/yubor {code} {KANAL} savol")
    assert not [1 for m, p in bot.sent if p.get("chat_id") in (KANAL, GURUH)]


def test_quiz_goes_to_own_group(main, bot, me):
    code = quiz(me)
    me.join(GURUH, "supergroup", "member")
    assert f"/yubor {code} {GURUH} bosh" in data(me.press(f"/yubor {code} {GURUH}"))
    bot.sent.clear()
    me.press(f"/yubor {code} {GURUH} bosh")
    assert [p["chat_id"] for m, p in bot.sent if m == "sendPoll"] == [GURUH]
    with main.db() as c:
        main.chatlar.moved(c, GURUH, -1011)
        assert [r["chat"] for r in main.chatlar.mine(c, LOLA)] == [-1011]


def test_bot_knows_the_platform(client, main, bot, me, monkeypatch):
    with main.db() as c:
        loyiha.save(c, [{"at": "2027-01-01", "text": "Yanvar mocki 15-sanada bo‘ladi"}])
        facts = main.platform_facts(c)
    assert len(facts) <= loyiha.MOST and all(x in facts for x in ("https://dtm.example", "/imtihon", "Yanvar mocki", "Narx", "Imtihon sanalari"))
    p = me.send(text="Saytda IELTS bormi va narxi qancha?")
    assert "IELTS bor" in p["text"] and {"/im", "/hamyon"} <= set(data(p)) and "https://dtm.example" in [b.get("url") for b in buttons(p)]
    board = me.calls[-1]["board"]
    with main.db() as c:
        assert c.execute("SELECT name FROM users WHERE tg_id=?", (LOLA,)).fetchone()[0] == "Lola"      # akkaunt ismsiz ochilmaydi
    assert "Yanvar mocki" in board and "o‘ylab topmang" in board      # ko‘rsatma kesilib qolmagan
    with main.db() as c:
        loyiha.save(c, [{"at": "2027-01-02", "text": "Mock 20-sanaga ko‘chdi"}])
    me.send(text="Saytda IELTS bormi va narxi qancha?")         # ma’lumot yangilansa eski tayyor javob berilmaydi
    assert "20-sanaga" in me.calls[-1]["board"]
    me.state["down"] = True
    p = me.send(text="Bu bot nimalarni qila oladi?")            # AI ishlamasa ham javobsiz qolmaydi
    assert "DTM PRO AI" in p["text"] and buttons(p)
    assert "DTM PRO AI" in me.press("/haqida")["text"]


def test_about_is_not_confused_with_subjects():
    assert all(map(loyiha.about, ("DTM PRO AI nima?", "Saytga qanday kiraman?", "Kanalda nima yangilik?", "DTM qachon bo‘ladi?", "Sen kimsan?", "Hamyonni qanday to‘ldiraman?")))
    assert not any(map(loyiha.about, ("Turon platformasi nima?", "Panama kanali qayerda?", "Kitob narxi 5000 so‘m, 3 tasi qancha?", "Mol nima degani?", "Ion kanali qanday ishlaydi?")))


def test_channel_page():
    wrap = '<div class="tgme_widget_message_wrap"><div class="js-message_text" dir="auto">{}</div><time datetime="2027-01-01T04:00:17+00:00" class="time"></time></div>'
    page = wrap.format("Channel created") + wrap.format("<b>🆕</b> DTM PRO AI yangilandi&#33;<br/>Turk tili qo‘shildi")
    assert loyiha.parse(page, "@x") == [{"at": "2027-01-01", "text": "🆕 DTM PRO AI yangilandi! Turk tili qo‘shildi"}]
    with pytest.raises(ValueError):
        loyiha.parse("<html></html>", "@x")


def test_photo_of_one_question_is_solved(main, bot, me, monkeypatch):
    monkeypatch.setattr(importer, "ocr", lambda name, raw: "1. 2x + 4 = 10 bo‘lsa x nechaga teng?\nA) 2\nB) 3\nC) 4\nD) 5")
    monkeypatch.setattr(telegram, "download", lambda fid: b"\xff\xd8\xff")
    me.send(photo=[{"file_id": "r"}])
    assert me.calls[-1]["title"] == "Erkin savol" and "2x + 4" in me.calls[-1]["text"] + me.calls[-1]["board"]


def test_prompts_fit_gapir():
    assert all(len(t.format(n=20)) <= 500 for t in (qoralama.TUZ, qoralama.MAVZU))
