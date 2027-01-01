"""Guruh faolligi: kunlik savol, kechki quiz, haftalik bellashuv, reyting, qoidalar, AI savol va reklamachini jim qilish."""
import json
import os
import sys
from datetime import datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import bot, buttons  # noqa: F401,E402
from test_qorovul import ALI, BOSS, CHAT, g, notes  # noqa: F401,E402
import guruh_faol  # noqa: E402
import speaking  # noqa: E402
import telegram  # noqa: E402


@pytest.fixture
def life(main, bot, g, monkeypatch):
    state = {"time": datetime(2027, 1, 5, 9, 0)}
    monkeypatch.setattr(main, "now", lambda: state["time"])
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)
    yield state
    with main.db() as c:
        for t in (*guruh_faol.TABLES, "group_savol_ovoz", "group_quiz", "bot_chat"):
            c.execute(f"DELETE FROM {t}")
        c.execute("DELETE FROM sent WHERE key LIKE 'guruh:%'")


def polls(bot):
    return [p for m, p in bot.sent if m == "sendPoll" and p["chat_id"] == CHAT]


def test_everything_is_off_until_admin_turns_it_on(main, bot, g, life):
    for h in range(24):
        life["time"] = datetime(2027, 1, 5, h, 0)
        main.run_groups()
    g.say("salom hammaga")
    with main.db() as c:
        assert not polls(bot) and not c.execute("SELECT COUNT(*) FROM group_day").fetchone()[0]      # yoqilmagan guruhda hisob yuritilmaydi
    assert "admini" in g.press("/faollik savol", who=ALI)["text"]
    with main.db() as c:
        assert not guruh_faol.on(guruh_faol.get(c, CHAT))


def test_daily_question_and_rating(main, bot, g, life):
    g.say("/faollik", who=BOSS)
    assert "/faollik savol" in [b["callback_data"] for b in buttons(bot.sent[-1][1])]
    for what in ("savol", "hisob", "fan Kimyo"):
        g.press("/faollik " + what)
    life["time"] = datetime(2027, 1, 5, 10, 0)
    main.run_groups(), main.run_groups()
    (p,) = polls(bot)
    assert not p["is_anonymous"] and "Kun savoli" in p["question"] and "Kimyo" in p["question"]
    with main.db() as c:
        poll, right = c.execute("SELECT poll_id, answer FROM group_savol").fetchone()
    vote = lambda who, opt: bot.update(poll_answer={"poll_id": poll, "user": {"id": who, "first_name": f"Odam{who}"}, "option_ids": [opt]})      # noqa: E731
    vote(61, right), vote(61, right), vote(62, (right + 1) % 4)
    for _ in range(3):
        g.say("gap", who=62)
    g.say("/reyting")
    text = bot.sent[-1][1]["text"]
    assert "🥇 Odam61: 1/1 to‘g‘ri" in text and "🥈" in text and "0/1 to‘g‘ri, 3 xabar" in text      # takror ovoz sanalmaydi
    g.press("/faollik stat")
    out = [p for m, p in bot.sent if p.get("chat_id") == BOSS]
    assert out[0]["_file"][:4] == b"\x89PNG" and "3 xabar, 2 faol odam, savollarga 2 javob (50% to‘g‘ri)" in out[1]["text"]      # raqamlar guruhga emas, adminga


def test_evening_quiz_and_sunday_battle(main, bot, g, life):
    g.press("/faollik quiz"), g.press("/faollik hafta")
    life["time"] = datetime(2027, 1, 5, 20, 0)
    main.run_groups()
    assert len(polls(bot)) == 1 and any("Kechki quiz" in t for t in notes(bot))
    with main.db() as c:
        gid = c.execute("SELECT id FROM group_quiz WHERE chat=? AND done=0", (CHAT,)).fetchone()[0]
    main.group_quiz_finish(gid)
    life["time"] = datetime(2027, 1, 10, 20, 0)                     # yakshanba: faqat bellashuv
    main.run_groups()
    assert sum("Haftalik bilim" in t for t in notes(bot)) == 1 and len(polls(bot)) == 2
    with main.db() as c:
        row = c.execute("SELECT id, poll_id FROM group_quiz WHERE chat=? AND done=0", (CHAT,)).fetchone()
    bot.update(poll_answer={"poll_id": row["poll_id"], "user": {"id": 61, "first_name": "Zuhra"}, "option_ids": [polls(bot)[-1]["correct_option_ids"][0]]})
    main.group_quiz_finish(row["id"])
    assert "Guruh reytingi" in bot.sent[-1][1]["text"] and "Zuhra: 1/1" in bot.sent[-1][1]["text"]


def test_removed_bot_stops_and_forgets(main, bot, g, life):
    g.press("/faollik savol"), g.press("/faollik hisob")
    g.say("gap")
    bot.update(my_chat_member={"chat": {"type": "supergroup", "id": CHAT, "title": "11-A"}, "from": {"id": BOSS}, "old_chat_member": {"status": "member"}, "new_chat_member": {"status": "left"}})
    with main.db() as c:
        assert not guruh_faol.on(guruh_faol.get(c, CHAT)) and not c.execute("SELECT COUNT(*) FROM group_day").fetchone()[0]
    with main.db() as c:
        guruh_faol.add(c, CHAT, "2026-11-01", 5, "Eski", msgs=1)
        guruh_faol.clean(c, datetime(2027, 1, 5))
        assert not c.execute("SELECT COUNT(*) FROM group_day").fetchone()[0]


def test_rules_and_ai_answer(main, bot, g, life, monkeypatch):
    g.say("/qoidalar Reklama mumkin", who=ALI)
    assert "faqat guruh admini" in notes(bot)[-1]
    g.say("/qoidalar 1. Hurmat.\n2. Reklama yo‘q.", who=BOSS)
    g.say("/qoidalar", who=ALI)
    assert "2. Reklama yo‘q." in notes(bot)[-1]
    asked = []
    monkeypatch.setattr(speaking, "SECRET", "x")
    monkeypatch.setattr(speaking, "api", lambda path, body, timeout: asked.append(body) or json.dumps({"question": "", "say": "Yorug‘likdan oziq olish.", "board": []}).encode())
    g.say("/savol Fotosintez nima?")
    assert not asked and "start=s_guruh" in buttons(bot.sent[-1][1])[0]["url"]      # botga kirmagan odam AI limitini yemaydi
    main.bot_student({"id": ALI, "first_name": "Ali"})
    g.say("/savol Fotosintez nima?")
    g.say("@dtm_test_bot Osmos nima?")
    assert [b["text"] for b in asked] == ["Fotosintez nima?", "Osmos nima?"] and bot.sent[-1][1]["chat_id"] == CHAT and bot.sent[-1][1]["reply_parameters"]
    n = len(bot.sent)
    g.say("Osmos nima ekan?")                                       # oddiy gapga aralashmaydi
    assert len(bot.sent) == n
    with main.db() as c:
        c.execute("DELETE FROM users WHERE tg_id=?", (ALI,))


def test_spammer_is_muted_after_three_ads(main, bot, g, life, monkeypatch):
    old = telegram.api
    rights = {"can_restrict_members": False}
    monkeypatch.setattr(telegram, "api", lambda method, **p: {**old(method, **p), **(rights if method == "getChatMember" and p["user_id"] == 999 else {})})
    g.press("/himoya havola")
    assert "Foydalanuvchilarni bloklash" in g.press("/himoya jim")["text"]
    rights["can_restrict_members"] = True
    g.press("/himoya jim")
    for i in range(3):
        assert not any(m == "restrictChatMember" for m, _ in bot.sent)
        g.say("kiring reklama.uz")
    (p,) = [p for m, p in bot.sent if m == "restrictChatMember"]
    assert p["user_id"] == ALI and p["permissions"] == {"can_send_messages": False} and p["until_date"] > 0
    g.say("reklama.uz", who=BOSS)
    assert len([1 for m, _ in bot.sent if m == "restrictChatMember"]) == 1
    main.ADS.clear()
