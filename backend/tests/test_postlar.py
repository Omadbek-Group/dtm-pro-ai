"""Kanal boshqaruvi: AI posti va test, rasm, tugma, vaqt, tahrir, o‘chirish, kunlik reja va statistika."""
import json
import os
import re
import sys
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
from test_kanal import ADMIN, ch, num, posts  # noqa: F401,E402
import kanal  # noqa: E402
import postlar  # noqa: E402
import speaking  # noqa: E402
import telegram  # noqa: E402


@pytest.fixture
def adm(main, bot, ch, monkeypatch):
    """AI: paket va testlar. ch["time"] — soat."""
    state = {"down": False, "n": 0}

    def ai(path, body, timeout):
        assert path == "/api/ask" and len(body["text"]) <= 500 and len(body["board"]) <= 6000
        if state["down"]:
            raise speaking.GapirError("AI hozir javob bera olmadi")
        if body["title"] == "Test tuzish":
            rows = []
            for _ in range(5):
                state["n"] += 1
                rows.append({"text": f"{state['n']}-savol? || a || b || togri || d || 3", "uz": "sababi bor"})
            return json.dumps({"board": rows}).encode()
        return json.dumps({"board": [{"text": "SARLAVHA || 🔢 Ajoyib sonlar & <sirlar>"}, {"text": "**MATN** || Birinchi abzas."}, {"text": "MATN || Ikkinchi abzas."},
                                     {"text": "RASM || Ko‘k fonda raqamlar"}, {"text": "MUHOKAMA || Siz qaysi sonni yoqtirasiz?"}]}).encode()
    monkeypatch.setattr(speaking, "SECRET", "x")
    monkeypatch.setattr(speaking, "api", ai)
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)
    ids = [500]
    old = telegram.api

    def api(method, **p):
        r = old(method, **p)
        if method.startswith("send") and isinstance(r, dict):
            ids[0] += 1
            r = {"message_id": ids[0], **r}
        return r
    monkeypatch.setattr(telegram, "api", api)

    class A:
        st = state

        def press(self, data, uid=ADMIN):
            bot.update(callback_query={"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"type": "private", "id": uid}, "message_id": 71}})
            return self.last(uid)

        def reply(self, asked, uid=ADMIN, **kw):
            bot.update(message={"chat": {"type": "private", "id": uid}, "from": {"id": uid}, "message_id": 70, "reply_to_message": {"text": asked}, **kw})
            return self.last(uid)

        def last(self, uid=ADMIN):
            return next(p for m, p in reversed(bot.sent) if m == "sendMessage" and p["chat_id"] == uid) if any(m == "sendMessage" and p["chat_id"] == uid for m, p in bot.sent) else None

        def row(self, rid):
            with main.db() as c:
                return postlar.get(c, rid)
    return A()


def test_topic_becomes_post_with_quizzes(main, bot, adm):
    ask = adm.press("/post ai")
    assert ask["reply_markup"] == {"force_reply": True}
    n = len(bot.sent)
    adm.reply(main.TOPIC_ASK, uid=ME, text="5 ta test")
    assert len(bot.sent) == n                                       # begona odam AI ni ishlata olmaydi
    adm.reply(main.TOPIC_ASK, text="Matematika fanidan 5 ta qiziqarli test tayyorla")
    rid = num(bot)
    card = adm.last()["text"]
    assert "5 ta test savoli" in card and "Ko‘k fonda raqamlar" in card and "tekshiring" in card and not posts(bot, main)
    adm.press(f"/post {rid} joyla")
    out = posts(bot, main)
    assert [m for m, _ in out] == ["sendMessage"] + ["sendPoll"] * 5
    text = out[0][1]["text"]
    assert text.startswith("<b>🔢 Ajoyib sonlar &amp; &lt;sirlar&gt;</b>") and "Ikkinchi abzas." in text and "💬 Siz qaysi" in text and "Ko‘k fonda" not in text
    for _, p in out[1:]:
        assert p["type"] == "quiz" and p["is_anonymous"] and p["options"][p["correct_option_ids"][0]]["text"] == "togri" and p["explanation"] and "reply_markup" not in p
    assert len(adm.row(rid)["ids"]) == 6
    adm.st["down"] = True
    assert "⚠️" in adm.reply(main.TOPIC_ASK, text="Kimyo haqida")["text"]


def test_photo_buttons_edit_and_delete(main, bot, adm, monkeypatch):
    adm.reply(kanal.POST_ASK, photo=[{"file_id": "kichik"}, {"file_id": "katta"}], caption="Yangi kurs")
    rid = num(bot)
    assert adm.row(rid)["posts"][0]["params"] == {"photo": "katta", "caption": "Yangi kurs"}
    for bad in ("shunchaki matn", "Nomi - http://xavfli.uz", "Nomi - javascript:alert(1)"):
        assert "⚠️" in adm.reply(postlar.ASK["tugma"].format(rid), text=bad)["text"]
    adm.reply(postlar.ASK["tugma"].format(rid), text="Yozilish - https://dtm.example/a\nKanal - @dtm_pro_ai")
    assert "1024" in adm.reply(postlar.ASK["matn"].format(rid), text="a" * 1025)["text"]
    adm.reply(postlar.ASK["matn"].format(rid), text="Yangi kurs ochildi")
    adm.reply(postlar.ASK["rasm"].format(rid), photo=[{"file_id": "boshqa"}])
    adm.press(f"/post {rid} joyla")
    (method, p), = posts(bot, main)
    assert method == "sendPhoto" and p["photo"] == "boshqa" and p["caption"] == "Yangi kurs ochildi"
    assert [b["url"] for b in buttons(p)[:2]] == ["https://dtm.example/a", "https://t.me/dtm_pro_ai"]
    mid = adm.row(rid)["ids"][0]
    # kanalda turgan post tahrirlanadi: shu xabarning o‘zi
    adm.reply(postlar.ASK["matn"].format(rid), text="Tuzatilgan matn")
    m, p = next((m, p) for m, p in reversed(bot.sent) if m.startswith("edit"))
    assert m == "editMessageCaption" and p["message_id"] == mid and p["chat_id"] == main.BOT_CHANNEL and p["caption"] == "Tuzatilgan matn"
    adm.reply(postlar.ASK["matn"].format(rid), uid=ME, text="begona")
    assert adm.row(rid)["posts"][0]["params"]["caption"] == "Tuzatilgan matn"
    # o‘chirish tasdiq so‘raydi
    assert f"/post {rid} ochir ha" in [b["callback_data"] for b in buttons(adm.press(f"/post {rid} ochir"))]
    assert not [1 for m, p in bot.sent if m == "deleteMessage" and p["chat_id"] == main.BOT_CHANNEL]
    adm.press(f"/post {rid} ochir ha")
    assert [p["message_id"] for m, p in bot.sent if m == "deleteMessage" and p["chat_id"] == main.BOT_CHANNEL] == [mid] and adm.row(rid)["status"] == "yoq"


def test_scheduled_posts_come_out_on_time(main, bot, ch, adm):
    ch["time"] = datetime(2027, 1, 4, 12, 0)
    rids = []
    for text in ("Birinchi", "Ikkinchi"):
        adm.st["down"] = True                                       # AI yo‘q: o‘z matni
        adm.reply(kanal.POST_ASK, text=text + " post matni")
        rids.append(num(bot))
    assert any("vaqt 2027" in (b.get("callback_data") or "") for b in buttons(adm.press(f"/post {rids[0]} qachon")))
    adm.reply(postlar.ASK["vaqt"].format(rids[0]), text="18:30")
    adm.press(f"/post {rids[1]} vaqt 202701051400")
    assert "⚠️" in adm.reply(postlar.ASK["vaqt"].format(rids[1]), text="kecha")["text"]
    assert "Navbatda: 2" in adm.press("/post royxat")["text"]
    main.run_posts()
    assert not posts(bot, main)
    ch["time"] = datetime(2027, 1, 4, 18, 30)
    main.run_posts(), main.run_posts()
    assert [p["text"] for _, p in posts(bot, main)] == ["Birinchi post matni"]
    ch["time"] = datetime(2027, 1, 5, 20, 0)                        # server 6 soat o‘chiq turgan: kech chiqmaydi, adminga aytiladi
    main.run_posts()
    assert len(posts(bot, main)) == 1 and adm.row(rids[1])["status"] == "xato" and "server to‘xtab" in adm.last()["text"]
    ch["fail"] = "chat not found"
    adm.press(f"/post {rids[1]} joyla")
    assert "chat not found" in adm.last()["text"] and adm.row(rids[1])["status"] == "xato"
    ch["fail"] = ""
    adm.press(f"/post {rids[1]} joyla")
    assert len(posts(bot, main)) == 2


def test_channel_is_not_spammed(main, bot, ch, adm):
    adm.st["down"] = True
    for i in range(postlar.KUNLIK + 1):
        adm.reply(kanal.POST_ASK, text=f"{i}-post matni")
        adm.press(f"/post {num(bot)} joyla")
    assert len(posts(bot, main)) == postlar.KUNLIK and "bezib" in adm.last()["text"]
    assert adm.row(num(bot))["status"] == "qoralama"
    ch["time"] += timedelta(days=1)                                 # kechagi postni tahrirlash bugungi chegaraga sanalmaydi
    with main.db() as c:
        for (rid,) in c.execute("SELECT id FROM kanal_reja WHERE status='chiqdi'").fetchall():
            postlar.put(c, rid, ch["time"], error="")
        assert not postlar.day_full(c, ch["time"].date().isoformat())
    ch["time"] -= timedelta(days=1)
    assert "bezib" in adm.reply(postlar.ASK["vaqt"].format(num(bot)), text="23:00")["text"]


def test_time_words():
    now = datetime(2026, 12, 20, 12, 0)
    for text, want in (("18:30", (2026, 12, 20, 18, 30)), ("9:05", (2026, 12, 21, 9, 5)), ("5.01 10:00", (2027, 1, 5, 10, 0)), ("31.01.2027 08:00", (2027, 1, 31, 8, 0))):
        assert postlar.parse_time(text, now) == datetime(*want)
    for bad in ("", "25:00", "31.02 10:00", "19.12 10:00", "1.06 10:00", "ertaga"):
        with pytest.raises(ValueError):
            postlar.parse_time(bad, now)


def test_daily_plan_needs_approval(main, bot, ch, adm):
    """Seshanba: reja ertalab keladi, tasdiqsiz chiqmaydi; tasdiqlangani vaqtida, qolgani chiqmaydi."""
    ch["time"] = datetime(2027, 1, 5, 7, 10)
    main.make_plan(), main.make_plan()
    plans = [p for _, p in bot.sent if "kontent rejasi" in p.get("text", "")]
    assert len(plans) == 1 and plans[0]["chat_id"] == ADMIN and all(x in plans[0]["text"] for x in ("09:00", "14:00", "19:00"))
    with main.db() as c:
        rows = postlar.plan(c, "2027-01-05")
    assert [r["status"] for r in rows] == ["taklif"] * 3
    for h in (9, 10, 14, 15):
        ch["time"] = datetime(2027, 1, 5, h, 0)
        main.run_posts(), main.run_channel()
    assert not posts(bot, main)
    adm.press(f"/post {rows[1]['id']} ha")                           # 15:00 da 14:00 lik test tasdiqlandi: birozdan keyin chiqadi
    ch["time"] = datetime(2027, 1, 5, 15, 3)
    main.run_posts()
    assert [m for m, _ in posts(bot, main)] == ["sendPoll"] * 2 and posts(bot, main)[0][1]["reply_markup"]
    ch["time"] = datetime(2027, 1, 5, 19, 0)
    main.run_posts(), main.run_channel()
    assert len(posts(bot, main)) == 2                                # reja qisman tasdiqlangan: tayyor post ham chiqmaydi
    # ertasi: hech narsa tasdiqlanmadi, kechqurun odatdagi bitta post
    ch["time"] = datetime(2027, 1, 6, 8, 0)
    main.make_plan()
    for h in range(9, 24):
        ch["time"] = datetime(2027, 1, 6, h, 0)
        main.run_posts(), main.run_channel()
    assert len(posts(bot, main)) == 3


def test_rejected_news_are_not_lost_and_evening_numbers_are_real(main, bot, ch, adm):
    ch["time"] = datetime(2027, 1, 8, 7, 0)                          # juma: yangilanish
    main.make_plan()
    with main.db() as c:
        rows = postlar.plan(c, "2027-01-08")
        assert kanal.YANGILANISH[0][1] in rows[0]["posts"][0]["params"]["text"] and not kanal.load(c)["done"]
    adm.press("/post reja ha")
    ch["time"] = datetime(2027, 1, 8, 9, 0)
    main.run_posts()
    with main.db() as c:
        assert kanal.load(c)["done"] == [s for s, _ in kanal.YANGILANISH[:3]]
    ch["time"] = datetime(2027, 1, 8, 14, 0)
    main.run_posts()
    with main.db() as c:
        c.execute("UPDATE kanal_post SET poll_id='pp9' WHERE message_id=(SELECT MIN(message_id) FROM kanal_post WHERE kind='savol')")
    bot.update(poll={"id": "pp9", "total_voter_count": 8, "is_closed": False, "correct_option_ids": [1], "options": [{"voter_count": 2}, {"voter_count": 6}]})
    ch["time"] = datetime(2027, 1, 8, 19, 0)
    main.run_posts()
    text = posts(bot, main)[-1][1]["text"]
    assert "8 ta javob keldi, 75% to‘g‘ri" in text and "💬" in text


def test_growth_views_and_chart(main, bot, ch, adm):
    name = main.BOT_CHANNEL.lstrip("@")
    move = lambda old, new, **kw: bot.update(chat_member={"chat": {"id": -5, "type": "channel", "username": name, **kw}, "from": {"id": 1},      # noqa: E731
                                                          "old_chat_member": {"status": old}, "new_chat_member": {"status": new}})
    for _ in range(3):
        move("left", "member")
    move("member", "left"), move("member", "administrator"), move("left", "member", username="begona_kanal")
    with main.db() as c:
        kanal.log(c, ch["time"], {"kind": "savol", "title": "Savol"}, {"message_id": 12})
        kanal.views(c, main.BOT_CHANNEL, f'x tgme_widget_message_wrap data-post="{name}/12" <span class="tgme_widget_message_views">1.2K</span>')
        kanal.save(c, {**kanal.load(c), "subs": [[(ch["time"] - timedelta(days=n)).date().isoformat(), 100 - n] for n in (3, 2, 1)]})
    text = adm.press("/nazorat tahlil")["text"]
    assert "Bugun qo‘shildi va chiqdi: +3, −1" in text and "o‘rtacha 1200 ko‘rish" in text
    assert next(p for m, p in bot.sent if m == "sendPhoto")["_file"][:4] == b"\x89PNG"


def test_bank_quiz_post_and_old_menu_still_work(main, bot, adm):
    key = next(b["callback_data"] for b in buttons(adm.press("/post test")) if b["callback_data"].startswith("/post test "))
    adm.press(key)
    assert "3 ta test savoli" in adm.last()["text"] and not posts(bot, main)
    assert "/post ai" in [b["callback_data"] for b in buttons(adm.press("/nazorat"))]
    assert "faqat bosh admin" in adm.press("/post royxat", ME)["text"]
    assert "topilmadi" in adm.press("/post 999999")["text"] and re.match("✍️", adm.press("/post joyla")["text"])      # eski xabardagi tugma
