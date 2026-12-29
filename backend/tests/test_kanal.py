"""Bot asosiy kanalni o‘zi yuritadi: vaqtida bitta post, yangilanishlar bir martadan, xato bo‘lsa adminga xabar."""
import os
import sys
from datetime import datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
import kanal  # noqa: E402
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
        c.execute("DELETE FROM sent WHERE key LIKE 'kanal:%'")


def posts(bot, main):
    return [(m, p) for m, p in bot.sent if p.get("chat_id") == main.BOT_CHANNEL]


def test_morning_question_then_one_update_every_evening(main, bot, ch):
    main.run_channel()
    main.run_channel()                                      # daqiqada bir chaqiriladi, post esa bitta
    (method, p), = posts(bot, main)
    assert method == "sendPoll" and p["type"] == "quiz" and p["is_anonymous"] and "open_period" not in p and len(p["question"]) <= 300
    assert p["question"].startswith("🧠 ") and 0 <= p["correct_option_ids"][0] < len(p["options"])
    urls = [b["url"] for b in buttons(p)]
    assert urls == ["https://t.me/dtm_test_bot?start=quiz", "https://dtm.example/?src=kanal"]

    ch["time"] = ch["time"].replace(hour=15)
    main.run_channel()
    assert len(posts(bot, main)) == 1                       # kunduzi jim
    for day, (_, text) in enumerate(kanal.YANGILANISH):
        ch["time"] = datetime(2027, 1, 4 + day, 18, 5)
        main.run_channel()
        assert posts(bot, main)[-1][1]["text"].endswith(text) and "🆕" in posts(bot, main)[-1][1]["text"]
    ch["time"] = datetime(2027, 1, 18, 18, 5)               # yangilanish tugadi: dushanba — sanalar
    main.run_channel()
    assert "Necha kun qoldi" in posts(bot, main)[-1][1]["text"]
    ch["time"] = datetime(2027, 1, 19, 18, 5)
    main.run_channel()
    assert posts(bot, main)[-1][1]["text"] == kanal.SAYT[0]


def test_news_post_is_not_repeated(main, bot, ch):
    with main.db() as c:
        kanal.save(c, {**kanal.load(c), "done": [s for s, _ in kanal.YANGILANISH]})
        c.execute("DELETE FROM yangilik")
        c.execute("INSERT INTO yangilik VALUES(50,'BaholashUz','Test sanasi e’lon qilindi','qisqa','2027-01-05T10:00:00')")
    ch["time"] = datetime(2027, 1, 6, 18, 5)                # chorshanba — yangiliklar
    main.run_channel()
    assert "Test sanasi" in posts(bot, main)[-1][1]["text"] and "https://t.me/BaholashUz/5" in posts(bot, main)[-1][1]["text"]
    main.run_channel(force=True)
    assert "Test sanasi" not in posts(bot, main)[-1][1]["text"]
    with main.db() as c:
        c.execute("DELETE FROM yangilik")


def test_failed_post_is_kept_and_admin_hears_once(main, bot, ch):
    ch.update(rights=False, time=datetime(2027, 1, 4, 18, 5))
    main.run_channel()
    ch["time"] = datetime(2027, 1, 5, 18, 5)
    main.run_channel()
    warn = [p["text"] for m, p in bot.sent if p["chat_id"] == ADMIN]
    assert not posts(bot, main) and len(warn) == 1 and "Xabar joylash" in warn[0]
    ch.update(rights=True, time=datetime(2027, 1, 6, 18, 5))
    main.run_channel()
    assert posts(bot, main)[-1][1]["text"].endswith(kanal.YANGILANISH[0][1])      # chiqmagan yangilanish yo‘qolmadi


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
    assert len({s for s, _ in kanal.YANGILANISH}) == len(kanal.YANGILANISH)
    assert all(len(x) < 900 for x in [*kanal.SAYT, *(t for _, t in kanal.YANGILANISH)])
