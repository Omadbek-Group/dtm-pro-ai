"""Bot asosiy kanalni o‘zi yuritadi: vaqtida bitta post, yangilanishlar bir martadan, xato bo‘lsa adminga xabar."""
import os
import re
import sys
from datetime import datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
import json  # noqa: E402

import kanal  # noqa: E402
import speaking  # noqa: E402
import telegram  # noqa: E402

ADMIN = 900


@pytest.fixture
def ch(client, main, bot, monkeypatch):
    """Bot kanalda admin va yoza oladi. rights=False — yozish huquqi yo‘q; fail — Telegram rad etadi."""
    old = telegram.api
    monkeypatch.setattr(kanal.telegram, "api", lambda method, **p: bot_api(old, method, p))
    state = {"rights": True, "fail": "", "time": datetime(2027, 1, 4, 9, 30)}      # dushanba

    def bot_api(old, method, p):
        if method == "getChatMember" and p["user_id"] == 999:
            return {"status": "administrator", "can_post_messages": state["rights"]}
        if method == "getChatMemberCount":
            return 120
        if state["fail"] and p.get("chat_id") == main.BOT_CHANNEL:
            raise telegram.TgError(state["fail"])
        return old(method, **p)

    monkeypatch.setattr(main, "now", lambda: state["time"])
    with main.db() as c:
        c.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('bot_admin',?)", (str(ADMIN),))
    bot.sent.clear()
    yield state
    with main.db() as c:
        c.execute("DELETE FROM meta WHERE key IN ('bot_admin','kanal')")
        c.execute("DELETE FROM sent WHERE key LIKE 'kanal:%' OR key LIKE 'post:%'")
        c.execute("DELETE FROM kanal_post")
        c.execute("DELETE FROM kanal_reja")
        c.execute("DELETE FROM chat_move")


def posts(bot, main):
    return [(m, p) for m, p in bot.sent if p.get("chat_id") == main.BOT_CHANNEL]


def test_one_post_a_day(main, bot, ch):
    """Ikki hafta: kuniga bitta post, juma kunlari 3 tadan yangilanish, gap tugasa maslahat."""
    for day in range(14):
        for hour in range(24):
            ch["time"] = datetime(2027, 1, 4 + day, hour, 5)
            main.run_channel()
    out = posts(bot, main)
    assert len(out) == 14 and [m == "sendPoll" for m, _ in out[:7]] == [False, True, False, True, False, True, False]
    method, p = out[1]
    assert p["type"] == "quiz" and p["is_anonymous"] and "open_period" not in p and len(p["question"]) <= 300 and p["question"].startswith("🧠 ")
    assert 0 <= p["correct_option_ids"][0] < len(p["options"])
    urls = [b["url"] for b in buttons(p)]
    assert urls[:2] == ["https://t.me/dtm_test_bot?start=quiz", "https://dtm.example/?src=kanal"] and urls[2].startswith("https://t.me/share/url?url=https%3A%2F%2Ft.me%2Fdtm_test_bot")
    for friday, part in ((4, kanal.YANGILANISH[:3]), (11, kanal.YANGILANISH[3:6])):
        assert all(text in out[friday][1]["text"] for _, text in part)
    assert [out[i][1]["text"] for i in (2, 6, 9, 13)] == [p for p in kanal.MASLAHAT if p in {out[i][1]["text"] for i in (2, 6, 9, 13)}]      # takrorlanmaydi


def test_news_post_is_not_repeated(main, bot, ch):
    with main.db() as c:
        kanal.save(c, {**kanal.load(c), "done": [s for s, _ in kanal.YANGILANISH]})
        c.execute("DELETE FROM yangilik")
        c.execute("INSERT INTO yangilik VALUES(50,'BaholashUz','Test sanasi e’lon qilindi','qisqa','2027-01-03T10:00:00')")
    ch["time"] = datetime(2027, 1, 4, 18, 5)                # dushanba — yangiliklar yoki sanalar
    main.run_channel()
    assert "Test sanasi" in posts(bot, main)[-1][1]["text"] and "https://t.me/BaholashUz/5" in posts(bot, main)[-1][1]["text"]
    main.run_channel(force=True)
    assert "Test sanasi" not in posts(bot, main)[-1][1]["text"]
    with main.db() as c:
        c.execute("DELETE FROM yangilik")


def test_failed_post_is_kept_and_admin_hears_once(main, bot, ch):
    ch.update(rights=False, time=datetime(2027, 1, 8, 18, 5))
    main.run_channel()
    ch["time"] = datetime(2027, 1, 10, 18, 5)
    main.run_channel()
    warn = [p["text"] for m, p in bot.sent if p["chat_id"] == ADMIN]
    assert not posts(bot, main) and len(warn) == 1 and "Xabar joylash" in warn[0]
    ch.update(rights=True, time=datetime(2027, 1, 15, 18, 5))
    main.run_channel()
    assert kanal.YANGILANISH[0][1] in posts(bot, main)[-1][1]["text"]      # chiqmagan yangilanish yo‘qolmadi


def test_only_admin_controls_the_channel(main, bot, ch):
    bot.say("/nazorat toxta")
    assert "faqat bosh admin" in bot.sent[-1][1]["text"]
    bot.say("/nazorat toxta", ADMIN)
    assert "To‘xtatilgan" in bot.sent[-1][1]["text"] and "Obunachilar: 120" in bot.sent[-1][1]["text"]
    ch["time"] = datetime(2027, 1, 4, 18, 5)
    main.run_channel()
    assert not posts(bot, main)
    bot.say("/nazorat post", ADMIN)                         # qo‘lda bosilsa to‘xtatilgan bo‘lsa ham chiqadi
    assert len(posts(bot, main)) == 1
    bot.say("/nazorat yoq", ADMIN)
    main.run_channel()
    assert len(posts(bot, main)) == 2


def test_texts_fit_telegram():
    assert len({s for s, _ in kanal.YANGILANISH}) == len(kanal.YANGILANISH) and len(set(kanal.MASLAHAT)) == len(kanal.MASLAHAT)
    assert all(200 < len(x) < 900 for x in kanal.MASLAHAT) and all(len(x) < 900 for _, x in kanal.YANGILANISH)
    assert len(kanal.YOZ + " Oldingisidan boshqacha yozing.") <= 500      # Gapir chegarasi


def test_report_counts_votes_reactions_and_growth(main, bot, ch):
    with main.db() as c:
        kanal.save(c, {**kanal.load(c), "subs": [["2027-01-04", 100], ["2027-01-10", 118]]})
        for mid, kind, title, poll in ((1, "savol", "Poytaxt qaysi?", "pp1"), (2, "maslahat", "Xato daftari", "")):
            kanal.log(c, datetime(2027, 1, 5, 9), {"kind": kind, "title": title}, {"message_id": mid, **({"poll": {"id": poll}} if poll else {})})
    bot.update(poll={"id": "pp1", "total_voter_count": 9, "is_closed": False})
    react = lambda name, n: bot.update(message_reaction_count={"chat": {"id": -5, "username": name}, "message_id": 2, "reactions": [{"total_count": n}]})      # noqa: E731
    react(main.BOT_CHANNEL.lstrip("@"), 4)
    react("boshqa_kanal", 99)
    ch["time"] = datetime(2027, 1, 10, 19, 0)               # yakshanba kechqurun
    main.channel_report()
    main.channel_report()
    (text,) = [p["text"] for m, p in bot.sent if p.get("chat_id") == ADMIN and m == "sendMessage"]
    assert "118, 7 kunda +18" in text and "1. Poytaxt qaysi?: 9" in text and "2. Xato daftari: 4" in text and "«Kun savoli»" in text
    bot.say("/nazorat tahlil")
    assert "faqat bosh admin" in bot.sent[-1][1]["text"]


@pytest.fixture
def writer(main, ch, monkeypatch):
    """Gapir kanal postini yozadi. down — ishlamaydi."""
    state = {"down": False}

    def api(path, body, timeout):
        assert path == "/api/ask" and len(body["text"]) <= 500
        if state["down"]:
            raise speaking.GapirError("AI hozir javob bera olmadi")
        return json.dumps({"board": [{"text": "🎉 **Yangi guruh ochildi**", "uz": ""}, {"text": "Ertaga soat 15 da boshlaymiz. Joy 20 ta.", "uz": ""}]}).encode()
    monkeypatch.setattr(speaking, "SECRET", "x")
    monkeypatch.setattr(speaking, "api", api)
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    return state


def test_admin_writes_a_post_and_publishes_it_once(main, bot, ch, writer):
    who = {"type": "private", "id": ADMIN}
    reply = lambda uid, **kw: bot.update(message={"chat": {"type": "private", "id": uid}, "from": {"id": uid}, "message_id": 70,      # noqa: E731
                                                  "reply_to_message": {"text": kanal.POST_ASK}, **kw})
    press = lambda data, uid=ADMIN: bot.update(callback_query={"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"type": "private", "id": uid}, "message_id": 71}})      # noqa: E731
    last = lambda: bot.sent[-1][1]["text"]      # noqa: E731
    reply(ME, text="begona odam posti")
    assert not [p for _, p in bot.sent if "Yangi guruh" in p.get("text", "")]
    reply(ADMIN, text="yangi guruh, ertaga soat 15 da")
    shown = next(p for _, p in bot.sent if "Yangi guruh ochildi</b>" in p.get("text", ""))
    assert "**" not in shown["text"] and shown["parse_mode"] == "HTML" and shown["chat_id"] == ADMIN
    assert last().endswith("tekshiring: 20") and not posts(bot, main)      # AI qo‘shgan raqam aytiladi, post o‘zi chiqmaydi
    rid = num(bot)
    press(f"/post {rid} joyla", ME)
    assert not posts(bot, main)
    press(f"/post {rid} joyla")
    press(f"/post {rid} joyla")
    (method, p), = posts(bot, main)
    assert method == "sendMessage" and p["text"] == shown["text"] and len(buttons(p)) == 3
    writer["down"] = True
    reply(ADMIN, text="Boshqa gap <b>", entities=[{"type": "bold", "offset": 0, "length": 6}])
    assert "O‘z matningizni" in "".join(p.get("text", "") for _, p in bot.sent[-3:])
    press(f"/post {num(bot)} joyla")                      # AI ishlamasa ham o‘z matni, qalin joylari bilan chiqadi
    p = posts(bot, main)[-1][1]
    assert p["text"] == "Boshqa gap <b>" and p["entities"][0]["type"] == "bold" and "parse_mode" not in p and p["_asis"]


def num(bot):
    """Oxirgi boshqaruv xabaridagi post raqami."""
    return next(int(re.search(r"Post №(\d+)", p["text"])[1]) for _, p in reversed(bot.sent) if "📌 Post №" in p.get("text", ""))
