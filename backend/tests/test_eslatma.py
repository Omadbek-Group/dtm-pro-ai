"""Botni unutganlarga eslatma: kimga, qachon va necha marta boradi, qanday o‘chiriladi."""
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_bot_ustoz import text  # noqa: E402
from test_botquiz import bot, buttons  # noqa: F401,E402
from test_odam import add  # noqa: E402
import eslatma  # noqa: E402
import odam  # noqa: E402

DAY = datetime(2031, 3, 1, 18, 0)
ALI, BEGONA, USTOZ, ONA = 9301, 9302, 9303, 9304


def test_reminders(client, main, bot):
    with main.db() as c:
        uid = add(c, "esla_ali", "Ali", ALI)
        c.execute("UPDATE users SET study_subject='Kimyo', seen='2031-03-01' WHERE id=?", (uid,))
        c.execute("INSERT INTO faol_kun(user_id,day) VALUES(?,'2031-02-28'),(?,'2031-03-01')", (uid, uid))
        c.execute("INSERT INTO users(username,password_hash,name,role,tg_id,created_at) VALUES('esla_ustoz','x','U','teacher',?,'2031-03-01T10:00:00')", (USTOZ,))
        c.execute("INSERT INTO parents(student_id,tg_id) VALUES(?,?)", (uid, ONA))
        for who in (ALI, BEGONA, USTOZ, ONA):
            odam.bot_seen(c, who, "2031-03-01")
        ours = lambda d, h=0: {x[0]: x for x in eslatma.claim(c, DAY + timedelta(days=d, hours=h)) if x[0] in (ALI, BEGONA, USTOZ, ONA)}  # noqa: E731
        assert not ours(0) and not ours(1, -1) and not ours(1, 3)                      # bugun kirgan; kunduzi va kechasi
        got = ours(1)
        assert set(got) == {ALI, BEGONA}                                               # ustoz va ota-onaga bormaydi
        assert "Salom, Ali!" in got[ALI][1] and "Kimyo" in got[ALI][1] and "2 kun ketma-ket" in got[ALI][1]
        assert got[BEGONA][1].startswith("👋 Salom!\n")                                # akkaunti yo‘q odam
        assert not ours(1, 1) and not ours(2)                                          # bir bosqich bir marta
        steps = [ours(d)[BEGONA][2] for d in (3, 7, 14, 30)]
        assert steps == [3, 7, 14, 30] and not ours(45)
        c.execute("DELETE FROM sent WHERE key LIKE 'esla:%'")                          # eski yozuvlar tozalangach ham qaytmaydi
        assert not ours(eslatma.FORGET) and not ours(200)
        odam.bot_seen(c, BEGONA, "2031-06-01")
        assert ours(93)[BEGONA][2] == 1                                                # qaytib kirsa, yangidan boshlanadi


def test_switch_off_without_subscription(client, main, bot, monkeypatch):
    monkeypatch.setattr(main, "bot_missing_channels", lambda tg_id: ["@kanal"])

    def off():
        with main.db() as c:
            return c.execute("SELECT COUNT(*) FROM eslatma_yoq WHERE tg_id=?", (BEGONA,)).fetchone()[0]
    bot.say("/eslatma uzish", BEGONA)
    assert "o‘chirildi" in text(bot) and off() == 1
    with main.db() as c:
        odam.bot_seen(c, BEGONA, "2032-01-01")
        assert BEGONA not in [x[0] for x in eslatma.claim(c, datetime(2032, 1, 2, 19, 0))]
    bot.say("/eslatma", BEGONA)
    assert "yoqildi" in text(bot) and off() == 0


def test_sent_with_buttons(client, main, bot, monkeypatch):
    monkeypatch.setattr(main, "public_url", lambda: "https://sayt.uz")
    monkeypatch.setattr(main, "now", lambda: datetime(2033, 1, 4, 19, 0))
    with main.db() as c:
        odam.bot_seen(c, BEGONA, "2033-01-01")
    main.send_due()
    kb = [m for m in bot.sent if m[1].get("chat_id") == BEGONA][-1][1]["reply_markup"]["inline_keyboard"]
    assert kb[0][0]["web_app"]["url"] == "https://sayt.uz/?page=speaking" and kb[1][0]["callback_data"] == "/eslatma uzish"
    assert eslatma.keyboard("", 3)["inline_keyboard"][0][0]["callback_data"] == "/quiz"


def test_no_reminder_to_those_who_left(client, main, bot):
    with main.db() as c:
        odam.bot_seen(c, BEGONA, "2034-01-01")
        odam.bot_left(c, BEGONA, "2034-01-01")
        assert BEGONA not in [x[0] for x in eslatma.claim(c, datetime(2034, 1, 2, 19, 0))]
        odam.bot_left(c, BEGONA, "")
        assert BEGONA in [x[0] for x in eslatma.claim(c, datetime(2034, 1, 2, 19, 0))]
