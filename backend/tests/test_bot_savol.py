"""Botda erkin savol (AI ustoz), /help va buyruqning har xil yozilishi."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_bot_ustoz import text  # noqa: E402
from test_botquiz import ME, bot  # noqa: F401,E402
from test_lessons import gapir  # noqa: F401,E402
import lessons  # noqa: E402
import speaking  # noqa: E402


def test_question_goes_to_ai_teacher(client, main, S, bot, gapir, monkeypatch):
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a))
    with main.db() as c:
        c.execute("UPDATE users SET study_subject='Kimyo' WHERE tg_id=?", (ME,))
    bot.say("Mol nima degani?")
    assert "Çunki u birlikda" in text(bot) or "Chunki u birlikda" in text(bot)
    assert "**" not in text(bot) and len(gapir) == 1 and gapir[0][1]["text"] == "Mol nima degani?"
    bot.say("Mol nima degani")                                        # bir xil savolga token ketmaydi
    assert len(gapir) == 1
    for t in ("salom", "1234567 1a2b", "/yoq buyruq", "a " * 300):     # savol emas yoki juda uzun
        bot.say(t)
    assert len(gapir) == 1
    monkeypatch.setattr(lessons, "DAILY_ASKS", 1)
    bot.say("Atom nima?")
    assert "tugadi" in text(bot) and len(gapir) == 1
    bot.say("Mol nima degani?", 777)                                  # akkaunti yo‘q odam AI limitini yemaydi
    assert "ilovani" in text(bot) and len(gapir) == 1


def test_no_ai_no_promise(client, main, S, bot, monkeypatch):
    monkeypatch.setattr(speaking, "SECRET", "")
    bot.say("Mol nima degani?")
    assert "AI ustoz faningiz" not in text(bot)


def test_commands_any_spelling(client, main, S, bot):
    for t in ("/STATISTIKA", "/statistika@dtm_pro_ai_bot"):
        bot.say(t)
        assert "statistikasi" in text(bot)
    bot.say("/Help")
    assert "/quiz" in text(bot) and "/ota" in text(bot)
    bot.say("/start duel_9_0000000000000000")
    assert "eskirgan" in text(bot)
