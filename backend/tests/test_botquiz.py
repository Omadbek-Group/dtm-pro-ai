"""Botdagi quiz: savollar Telegram viktorinasi bo‘lib keladi, natija saytdagi urinish bo‘lib saqlanadi."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import botquiz  # noqa: E402
import telegram  # noqa: E402

ME = 4242


@pytest.fixture
def bot(client, main, S, monkeypatch):
    """Botga ulangan o‘quvchi. sent — Telegram’ga ketgan chaqiruvlar, left — odam a’zo bo‘lmagan kanallar."""
    sent, left = [], set()

    def fake_api(method, **p):
        if method == "getMe":
            return {"id": 999, "username": "dtm_test_bot"}
        if method == "getChatMember":
            return {"status": "administrator" if p["user_id"] == 999 else "left" if p["chat_id"] in left else "member"}
        if method == "getChat":
            return {"title": "Kanal"}
        sent.append((method, p))
        return {"poll": {"id": f"p{len(sent)}"}} if method == "sendPoll" else {}

    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", fake_api)
    monkeypatch.setenv("PUBLIC_URL", "https://dtm.example")
    monkeypatch.setattr(main, "later", lambda *a: None)      # haqiqiy taymer testdan keyin otilmasin
    telegram._me.clear()
    hook = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}

    class Bot:
        def update(self, **upd):
            assert client.post("/api/telegram/webhook", headers=hook, json=upd).status_code == 200

        def say(self, text, who=ME):
            self.update(message={"chat": {"type": "private", "id": who}, "from": {"id": who}, "text": text})

        def press(self, data, text="menyu"):
            self.update(callback_query={"id": "q", "from": {"id": ME}, "data": data,
                                        "message": {"chat": {"type": "private", "id": ME}, "text": text}})

        def answer(self, right=True, who=ME, poll=None):
            i = max(n for n, (m, _) in enumerate(sent) if m == "sendPoll")
            ok = sent[i][1]["correct_option_ids"][0]
            self.update(poll_answer={"poll_id": poll or f"p{i + 1}", "user": {"id": who}, "option_ids": [ok if right else (ok + 1) % 4]})

        def timeout(self):
            i = max(n for n, (m, _) in enumerate(sent) if m == "sendPoll")
            self.update(poll={"id": f"p{i + 1}", "is_closed": True})

    b = Bot()
    b.sent, b.left = sent, left
    b.polls = lambda: [p for m, p in sent if m == "sendPoll"]
    b.say("/start " + client.post("/api/me/telegram/link", headers=S).json()["url"].split("start=")[1])
    yield b
    with main.db() as c:
        c.execute("DELETE FROM attempts WHERE kind='quiz'")
        c.execute("UPDATE users SET tg_id=NULL, tg_ok='' WHERE tg_id=?", (ME,))
        assert c.execute("SELECT COUNT(*) FROM bot_quiz").fetchone()[0] == 0
    telegram._me.clear()


def buttons(p):
    return [b for row in p["reply_markup"]["inline_keyboard"] for b in row]


def test_quiz_from_menu_to_site_result(client, main, S, bot):
    bot.press("/yana")
    assert {"text": "🧩 Quiz", "callback_data": "/quiz"} in buttons(bot.sent[-1][1])
    bot.press("/quiz")
    menu = buttons(bot.sent[-1][1])
    assert "/quiz Kimyo" in [b.get("callback_data") for b in menu] and "https://t.me/dtm_test_bot?startgroup=quiz" in [b.get("url") for b in menu]
    bot.press("/quiz Kimyo")
    p = bot.polls()[-1]
    assert p["question"].startswith("1/10. ") and p["type"] == "quiz" and p["is_anonymous"] is False and p["open_period"] == botquiz.SECONDS
    for i in range(10):
        assert len(bot.polls()) == i + 1
        first = f"p{len(bot.sent)}"
        bot.answer(right=i < 7)
        bot.answer(poll=first)                       # Telegram bir xabarni ikki marta yuborsa ham savol sakramaydi
    end = bot.sent[-1][1]
    assert "7/10 to‘g‘ri (70%)" in end["text"] and len({p["question"] for p in bot.polls()}) == 10
    share = [b["url"] for b in buttons(end) if "url" in b][0]
    assert share.startswith("https://t.me/share/url?") and "duel_" in share

    row = client.get("/api/me/attempts", headers=S).json()[0]
    assert row["kind"] == "quiz" and row["correct"] == 7 and row["subjects"] == ["Kimyo"] and row["percent"] == 70
    full = client.get(f"/api/attempts/{row['id']}", headers=S).json()
    assert [q["is_correct"] for q in full["blocks"][0]["questions"]] == [True] * 7 + [False] * 3

    # do‘sti aynan shu savollarni saytda ishlaydi, ikki soat emas, 10 daqiqa ichida
    client.post("/api/auth/register", json={"name": "Quiz Dost", "username": "quiz_dost", "password": "quiz-parol-1"})
    D = login(client, "quiz_dost", "quiz-parol-1")
    with main.db() as c:
        c.execute("UPDATE users SET tg_id=4243 WHERE username='quiz_dost'")      # saytda ham botga ulanish shart
    a = client.post("/api/attempts/start", json={"duel": full["duel"]["url"].split("duel_")[1], "kind": "quiz", "part": "full"}, headers=D).json()      # ilova shunday yuboradi
    assert a["kind"] == "quiz" and len(a["blocks"][0]["questions"]) == 10
    assert client.post("/api/attempts/start", json={"kind": "quiz", "subject": "Kimyo"}, headers=D).status_code == 422
    assert (main.parse_ts(a["deadline"]) - main.parse_ts(a["started_at"])).total_seconds() == 600


def test_silence_pauses_and_resumes(client, S, bot):
    bot.say("/quiz Kimyo")
    bot.answer(who=777)                              # savol boshqaga uzatilgan: begona javob o‘tmaydi
    assert len(bot.polls()) == 1
    bot.timeout()
    assert len(bot.polls()) == 2
    bot.timeout()
    assert len(bot.polls()) == 2 and "to‘xtab" in bot.sent[-1][1]["text"]
    bot.press(buttons(bot.sent[-1][1])[0]["callback_data"])
    assert bot.polls()[-1]["question"].startswith("3/10. ")
    bot.press("/quiz Kimyo")                         # tugma qayta bosilsa yangi quiz ochilmaydi, savol o‘sha
    assert bot.polls()[-1]["question"] == bot.polls()[-2]["question"]
    for _ in range(8):
        bot.answer()
    assert "8/10" in bot.sent[-1][1]["text"]
    assert len([a for a in client.get("/api/me/attempts", headers=S).json() if a["kind"] == "quiz"]) == 1


def test_quiz_needs_every_required_channel(client, main, S, T, bot):
    cid = client.get("/api/auth/me", headers=S).json()["center_id"]
    client.put(f"/api/staff/telegram/center/{cid}", json={"channel": "@markaz_kanali"}, headers=T)
    bot.left.update({"@markaz_kanali", main.BOT_CHANNEL})
    bot.press("/quiz Kimyo")
    ask = bot.sent[-1][1]
    assert [b.get("url") for b in buttons(ask)] == [telegram.link(main.BOT_CHANNEL), "https://t.me/markaz_kanali", None]
    assert not bot.polls()
    bot.left.discard(main.BOT_CHANNEL)
    n = len(bot.sent)
    bot.press(buttons(ask)[-1]["callback_data"], ask["text"])          # bittasi qoldi: ogohlantirish, xabar takrorlanmaydi
    assert len(bot.sent) == n + 1 and bot.sent[-1][1]["show_alert"] is True and not bot.polls()
    bot.left.clear()
    bot.press(buttons(ask)[-1]["callback_data"], ask["text"])
    assert len(bot.polls()) == 1
    client.put(f"/api/staff/telegram/center/{cid}", json={"channel": ""}, headers=T)


def test_only_questions_telegram_accepts(main, bot):
    assert not botquiz.fits("a" * 291, ["1", "2"]) and not botquiz.fits("a", ["1", "b" * 101]) and not botquiz.fits("a", ["1"])
    assert not botquiz.fits("Rasm [[img:x.png]]", ["1", "2"]) and not botquiz.fits("x^{2}", ["1", "2"])
    with main.db() as c, main.exams.center_scope(None):
        pool = botquiz.pool(c)
        assert len(pool) >= 8 and all(len(ids) >= 10 for ids in pool.values())
        assert not c.execute(f"SELECT 1 FROM questions WHERE id IN ({','.join(str(i) for ids in pool.values() for i in ids)}) "
                             "AND (center_id IS NOT NULL OR pool IN ('sat','archive'))").fetchone()


NEW, FRIEND = 31337, 31338


@pytest.fixture
def newcomers(bot, main):
    yield
    with main.db() as c:
        c.execute("DELETE FROM users WHERE tg_id IN (?,?)", (NEW, FRIEND))


def test_newcomer_starts_quiz_without_the_app(main, bot, newcomers):
    for _ in range(2):
        bot.say("/start quiz", who=NEW)
    assert "Qaysi fandan" in bot.sent[-1][1]["text"]
    bot.say("KIMYO", who=NEW)                        # fan nomini yozishning o‘zi yetadi
    assert bot.polls()[-1]["chat_id"] == NEW
    with main.db() as c:
        rows = c.execute("SELECT study_subject, source FROM users WHERE tg_id=?", (NEW,)).fetchall()
        assert [tuple(r) for r in rows] == [("Kimyo", "tg")]
    bot.say("tarix", who=NEW)                        # keyingi quiz tanlangan fanni almashtirmaydi
    with main.db() as c:
        assert c.execute("SELECT study_subject FROM users WHERE tg_id=?", (NEW,)).fetchone()[0] == "Kimyo"


def test_quiz_duel_runs_inside_the_chat(client, main, S, bot, newcomers):
    main._MEDIA_SECRET.clear()                       # yangi server: imzo kaliti quiz tugaganda yaratiladi, baza qulflanib qolmasin
    with main.db() as c:
        c.execute("DELETE FROM meta WHERE key='media_secret'")
    bot.press("/quiz Kimyo")
    for i in range(10):
        bot.answer(right=i < 6)
    url = [b["url"] for b in buttons(bot.sent[-1][1]) if "url" in b][0]
    tok, mine = url.split("duel_")[1][:40].split("&")[0], [p["question"] for p in bot.polls()]
    n = len(mine)
    bot.say("/start duel_" + tok, who=FRIEND)
    go = buttons(bot.sent[-1][1])[0]["callback_data"]
    assert go == "/duel " + tok and len(go.encode()) <= 64
    bot.say(go, who=FRIEND)
    for i in range(10):
        bot.answer(right=i < 8, who=FRIEND)
    assert [p["question"] for p in bot.polls()[n:]] == mine          # aynan o‘sha savollar
    (_, end), (_, news) = bot.sent[-2:]
    assert end["chat_id"] == FRIEND and "8/10" in end["text"] and "Siz yutdingiz" in end["text"]
    assert news["chat_id"] == ME and "8/10" in news["text"] and "oldinda" in news["text"]
    bot.say(go, who=FRIEND)                                          # ikkinchi marta ishlab bo‘lmaydi
    assert "ishlab bo‘lgansiz" in bot.sent[-1][1]["text"] and len(bot.polls()) == n + 10
    bot.say(go)
    assert "sizning bellashuvingiz" in bot.sent[-1][1]["text"]
    bot.say("/duel 1_" + "0" * 16, who=FRIEND)
    assert "yangisini so‘rang" in bot.sent[-1][1]["text"]


@pytest.fixture
def group(bot, main, monkeypatch):
    """Guruh: savol vaqti taymeri kutilmaydi, testda qo‘lda chaqiriladi."""
    timers = []
    monkeypatch.setattr(main, "later", lambda sec, fn, *a: timers.append((sec, fn, a)))

    class Group:
        chat = -500

        def say(self, text, who=1, **extra):
            bot.update(message={"chat": {"type": "supergroup", "id": self.chat}, "from": {"id": who}, "text": text, **extra})

        def press(self, data, who=1):
            bot.update(callback_query={"id": "q", "from": {"id": who}, "data": data,
                                       "message": {"chat": {"type": "supergroup", "id": self.chat}, "text": "menyu"}})

        def vote(self, who, right=True, name="Ali"):
            i = max(n for n, (m, _) in enumerate(bot.sent) if m == "sendPoll")
            ok = bot.sent[i][1]["correct_option_ids"][0]
            bot.update(poll_answer={"poll_id": f"p{i + 1}", "user": {"id": who, "first_name": name}, "option_ids": [ok if right else (ok + 1) % 4]})

        def tick(self):
            _, fn, a = timers[-1]
            fn(*a)
            fn(*a)                                   # Telegram ham «yopildi» desa, savol ikki marta sakramaydi

    g = Group()
    g.timers = timers
    yield g
    with main.db() as c:
        assert c.execute("SELECT COUNT(*) FROM group_votes").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM group_quiz WHERE done=0").fetchone()[0] == 0
        c.execute("DELETE FROM group_quiz")


def test_group_plays_together_and_gets_a_board(client, main, S, bot, group):
    n = len(bot.sent)
    for text in ("salom", "/start", "/quiz@boshqa_bot", "12345 1a2b"):
        group.say(text)
    assert len(bot.sent) == n                        # guruh yozishmasiga aralashmaydi
    group.say("/start@dtm_test_bot quiz")
    assert bot.sent[-1][1]["chat_id"] == -500 and "/quiz Tarix" in [b["callback_data"] for b in buttons(bot.sent[-1][1])]
    group.press("/quiz Tarix")
    assert bot.polls()[-1]["chat_id"] == -500 and bot.polls()[-1]["open_period"] == 30 and group.timers[-1][0] == 32
    group.say("/quiz Kimyo")
    assert "Quiz ketyapti" in bot.sent[-1][1]["text"]
    for i in range(10):
        assert len(bot.polls()) == i + 1
        group.vote(1, right=i < 9, name="Ali")
        group.vote(1, right=True, name="Ali")        # ikkinchi ovoz hisoblanmaydi
        group.vote(ME, right=i < 4, name="Sevara")
        group.tick()
    text = bot.sent[-1][1]["text"]
    assert "Qatnashdi: 2 kishi" in text and "🥇 Ali: 9/10" in text and "🥈 Sevara: 4/10" in text
    assert not any("web_app" in b for b in buttons(bot.sent[-1][1]))      # guruhda Telegram bunday tugmani rad etadi
    row = client.get("/api/me/attempts", headers=S).json()[0]             # akkaunti ulangan o‘quvchiga saytda ham saqlanadi
    assert row["title"] == "Guruh quizi · Tarix" and (row["correct"], row["total"]) == (4, 10)

    first = {p["question"].split(". ", 1)[1] for p in bot.polls()}
    group.press("/quiz Tarix")                       # «Yana» boshqa savollar beradi
    assert bot.polls()[-1]["question"].split(". ", 1)[1] not in first
    group.tick()
    group.tick()                                     # ikki savol javobsiz: quiz o‘zi tugaydi
    assert len(bot.polls()) == 12 and "hech kim javob bermadi" in bot.sent[-1][1]["text"]


def test_group_stop_permissions_and_channel(main, bot, group, monkeypatch):
    bot.left.add(main.BOT_CHANNEL)
    group.press("/quiz Kimyo")
    assert bot.sent[-1][1]["chat_id"] == -500 and buttons(bot.sent[-1][1])[-1]["callback_data"] == "/quiz Kimyo" and not bot.polls()
    bot.left.clear()
    group.press("/quiz Kimyo")
    assert bot.polls()[-1]["open_period"] == 60
    group.vote(3, name="Vali")
    group.say("/stop", who=2)
    assert "to‘xtata oladi" in bot.sent[-1][1]["text"]
    group.say("/stop@dtm_test_bot", who=1)
    assert "🥇 Vali: 1/1" in bot.sent[-1][1]["text"]
    group.say("/stop", who=1)
    assert "quiz yo‘q" in bot.sent[-1][1]["text"]
    # guruh nomidan yozgan admin ham boshlab, to‘xtata oladi
    group.say("/quiz Kimyo", who=1087968824, sender_chat={"id": -500})
    group.say("/stop", who=1087968824, sender_chat={"id": -500})
    assert "🏁" in bot.sent[-1][1]["text"]


def test_group_quiz_survives_restart_and_refused_poll(main, bot, group, monkeypatch):
    group.say("/quiz Kimyo")
    group.timers.clear()
    main.quiz_rearm()                                # server qayta yurdi
    assert len(group.timers) == 1
    group.tick()
    assert len(bot.polls()) == 2
    group.say("/stop")
    real = telegram.api

    def refuse(method, **p):
        if method == "sendPoll":
            raise telegram.TgError("not enough rights to send polls to the chat")
        return real(method, **p)
    monkeypatch.setattr(telegram, "api", refuse)
    group.say("/quiz Kimyo")
    assert any("ruxsat bering" in p.get("text", "") for _, p in bot.sent[-2:])


def test_center_questions_stay_out_of_foreign_groups(main, bot, group, monkeypatch):
    seen = []
    real = main.exams.center_scope
    monkeypatch.setattr(main.exams, "center_scope", lambda cid, *a: seen.append(cid) or real(cid, *a))
    group.say("/quiz", who=ME)                       # o‘quvchi: faqat umumiy baza
    assert seen == [None]


def test_olympiad_and_logic_in_bot(main, bot):
    bot.say("/quiz")
    menu = json.dumps(bot.sent[-1][1], ensure_ascii=False)
    assert all(x in menu for x in ("/quiz Mantiq", "/quiz IT va dasturlash", "/quiz Olimpiada: Kimyo"))
    bot.press("/quiz Olimpiada: Kimyo")
    assert bot.polls()[-1]["open_period"] == botquiz.OLIMP_SECONDS
    with main.db() as c:
        a = c.execute("SELECT * FROM attempts WHERE kind='quiz' ORDER BY id DESC LIMIT 1").fetchone()
        block, = json.loads(a["blocks"])
        assert a["subject"] == "Olimpiada: Kimyo" and block["subject"] == "Kimyo"
        assert {r[0] for r in c.execute(f"SELECT pool FROM questions WHERE id IN ({','.join(map(str, block['question_ids']))})")} == {"olimp"}
    for _ in range(botquiz.COUNT):
        bot.answer()
    assert "10/10" in bot.sent[-1][1]["text"]
    bot.press("/quiz Mantiq")
    assert bot.polls()[-1]["open_period"] == botquiz.SECONDS


def test_school_prep_and_dates_in_bot(main, bot):
    bot.say("/maktab")
    menu = json.dumps(bot.sent[-1][1], ensure_ascii=False)
    assert "30 savol, 90 daqiqa" in menu and "/quiz Maktabga tayyorlov: Mantiq" in menu
    bot.press("/quiz Maktabga tayyorlov: Mantiq")
    with main.db() as c:
        block, = json.loads(c.execute("SELECT blocks FROM attempts WHERE kind='quiz' ORDER BY id DESC LIMIT 1").fetchone()[0])
        assert block["subject"] == "Mantiq"
        assert {r[0] for r in c.execute(f"SELECT pool FROM questions WHERE id IN ({','.join(map(str, block['question_ids']))})")} == {"maktab"}
    bot.say("/sanalar")
    text = bot.sent[-1][1]["text"]
    assert "necha kun qoldi" in text and "Prezident maktablari 2027" in text and len(text) < 4096


def test_subscription_is_asked_mid_quiz_then_prompt_vanishes_and_quiz_goes_on(main, bot, monkeypatch):
    """Quiz o‘rtasida kanaldan chiqsa bot to‘xtaydi; obunadan keyin so‘rov xabari yo‘qoladi va quiz shu joydan davom etadi."""
    real, n = telegram.api, iter(range(100, 200))
    monkeypatch.setattr(telegram, "api", lambda m, **p: {**(real(m, **p) or {}), **({"message_id": next(n)} if m == "sendMessage" else {})})
    monkeypatch.setattr(main, "SUB_ASKS", {})
    kinds = lambda k: [p for m, p in bot.sent if m == k]

    def press(data, mid, text="Avval … «Obuna böldim» tugmasini bosing", reply=None):
        bot.update(callback_query={"id": "q", "from": {"id": ME}, "data": data, "message": {
            "chat": {"type": "private", "id": ME}, "message_id": mid, "text": text, **({"reply_to_message": {"text": reply}} if reply else {})}})

    bot.press("/quiz Kimyo")
    bot.answer()
    assert len(bot.polls()) == 2
    bot.left.add(main.BOT_CHANNEL)
    bot.answer()                                          # javob yozildi, lekin keyingi savol berilmaydi
    ask = main.SUB_ASKS[ME]
    assert len(bot.polls()) == 2 and buttons(bot.sent[-1][1])[-1]["callback_data"] == "/quiz Kimyo"
    press("/quiz Kimyo", ask)                             # hali obuna emas: faqat ogohlantirish
    assert bot.sent[-1][0] == "answerCallbackQuery" and main.BOT_CHANNEL in bot.sent[-1][1]["text"] and not kinds("deleteMessage")
    bot.left.clear()
    press("/quiz Kimyo", ask)
    assert [m for m, _ in bot.sent[-3:]] == ["answerCallbackQuery", "deleteMessage", "sendPoll"]
    assert kinds("deleteMessage")[-1]["message_id"] == ask and ME not in main.SUB_ASKS and bot.polls()[-1]["question"].startswith("3/")

    # boshqa menyudagi tugma: xabarida «obuna» so‘zi bo‘lsa ham so‘rov chiqadi; yangisi eskisining o‘rniga keladi
    bot.left.add(main.BOT_CHANNEL)
    press("/reyting", 50, "Kanalim: o‘quvchilaringiz kanalingizga obuna bo‘lgach ishlaydi")
    first = main.SUB_ASKS[ME]
    bot.update(message={"chat": {"type": "private", "id": ME}, "from": {"id": ME}, "message_id": 77, "text": "Mol nima degani?"})
    assert kinds("deleteMessage")[-1]["message_id"] == first
    assert kinds("sendMessage")[-1]["reply_parameters"]["message_id"] == 77      # tugmaga sig‘magan savol yo‘qolmaydi
    asked = []
    monkeypatch.setattr(main.speaking, "enabled", lambda: True)
    monkeypatch.setattr(main, "bot_ask", lambda frm, text, mid: asked.append(text))
    bot.left.clear()
    press("/start", main.SUB_ASKS[ME], reply="Mol nima degani?")
    assert asked == ["Mol nima degani?"] and not main.SUB_ASKS

    # tugmani bosmay, obunadan keyin shunchaki yozsa ham so‘rov yo‘qoladi
    bot.left.add(main.BOT_CHANNEL)
    bot.say("/sanalar")
    ask = main.SUB_ASKS[ME]
    bot.left.clear()
    bot.say("/sanalar")
    assert kinds("deleteMessage")[-1]["message_id"] == ask and "reply_parameters" not in kinds("sendMessage")[-2]
