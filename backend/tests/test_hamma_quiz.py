"""Quizni hamma yaratadi: ustoz bo‘lmagan odam matn, fayl yoki rasm yuboradi, tasdiqlaydi, o‘zi va do‘sti ishlaydi."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import bot, buttons  # noqa: F401,E402
from test_kod import docx_file  # noqa: E402
from test_qoralama import TEXT, ai, savol  # noqa: F401,E402
import importer  # noqa: E402
import kalit  # noqa: E402
import telegram  # noqa: E402

NEW, FRIEND = 8801, 8802      # botga endi kirgan odamlar


@pytest.fixture
def me(main, bot, ai, monkeypatch):
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    files = {"word": docx_file(TEXT), "rasm": b"\xff\xd8\xff", "bosh": docx_file("salom")}
    monkeypatch.setattr(telegram, "download", lambda fid: files[fid])
    monkeypatch.setattr(importer, "ocr", lambda name, raw: "".join(map(savol, range(1, 5))))
    bot.sent.clear()

    class Me:
        def send(self, who=NEW, **kw):
            bot.update(message={"chat": {"type": "private", "id": who}, "from": {"id": who, "first_name": "Lola"}, "message_id": 5, **kw})
            return self.last()

        def press(self, data, who=NEW):
            bot.update(callback_query={"id": "q", "from": {"id": who, "first_name": "Lola"}, "data": data,
                                       "message": {"chat": {"type": "private", "id": who}, "message_id": 6, "text": "x"}})
            return self.last()

        def last(self):
            return next(p for m, p in reversed(bot.sent) if m == "sendMessage")
    yield Me()
    with main.db() as c:
        ids = [r[0] for r in c.execute("SELECT id FROM users WHERE tg_id IN (?,?)", (NEW, FRIEND))]
        for i in ids:
            c.execute("DELETE FROM key_tests WHERE owner_id=?", (i,))
            c.execute("DELETE FROM users WHERE id=?", (i,))
        c.execute("DELETE FROM group_quiz WHERE chat IN (?,?)", (NEW, FRIEND))


def data(p):
    return [b.get("callback_data") for b in buttons(p)]


def confirm(me, p):
    return me.press(next(d for d in data(p) if d.endswith(" ok")))


def test_text_to_quiz_play_share_and_results(main, bot, me):
    assert "1. " in me.press("/yarat")["text"] and data(me.last()) == ["/quizlarim", "/yana"]
    draft = me.send(text="Poytaxtlar\n" + savol(1) + savol(2))
    assert "Poytaxtlar" in draft["text"] and "AI topdi" in draft["text"] and "bazadan" not in draft["text"] and "/yarat" in data(draft)
    did = draft["text"].split("№")[1].split(",")[0]
    draft = me.send(text="1a", reply_to_message={"text": draft["text"]})
    assert "1. 1-savol matni? → A ✍️" in draft["text"] and f"№{did}" in draft["text"]
    confirm(me, draft)
    ready = [p for m, p in bot.sent if "Quiz tayyor" in p.get("text", "")][-1]
    code = data(ready)[0].split()[1]
    with main.db() as c:
        t = kalit.find(c, code)
    assert t["key"] == "AB" and t["center_id"] is None
    assert any(b.get("url", "").startswith("https://t.me/share/url?url=https%3A%2F%2Ft.me%2Fdtm_test_bot%3Fstart%3Dt_" + code) for b in buttons(ready))

    me.press("/kod " + code)                                          # o‘zi ishlaydi: to‘g‘ri javob darhol ko‘rinadi
    assert bot.polls()[-1]["type"] == "quiz" and bot.polls()[-1]["correct_option_ids"] == [0]
    me.send(who=FRIEND, text="/start t_" + code)                      # do‘stiga ko‘rinmaydi
    assert bot.polls()[-1]["type"] == "regular"
    for _ in range(2):
        i = max(n for n, (m, _) in enumerate(bot.sent) if m == "sendPoll")
        bot.update(poll_answer={"poll_id": f"p{i + 1}", "user": {"id": FRIEND}, "option_ids": [1]})
    assert "1/2" in me.last()["text"]
    assert f"/quizlarim {code}" in data(me.press("/quizlarim"))
    assert "1. Lola: 1/2" in me.press("/quizlarim " + code)["text"] and "/quizlarim" in data(me.last())
    assert "Lola: 1/2" not in me.press("/quizlarim " + code, who=FRIEND)["text"]      # begonaga natija yo‘q
    with main.db() as c:
        seconds = kalit.find(c, code)["seconds"]
    me.press(f"/vaqt {code} 30", who=FRIEND)
    with main.db() as c:
        assert kalit.find(c, code)["seconds"] == seconds
    me.press(f"/vaqt {code} 30")
    with main.db() as c:
        assert kalit.find(c, code)["seconds"] == 30


def test_word_photo_and_errors(main, bot, me, monkeypatch):
    p = me.send(document={"file_id": "word", "file_name": "tarix.docx"})
    assert "12 ta savol o‘qildi" in p["text"]
    p = me.press(data(p)[0])
    assert "tarix" in p["text"] and "3" in p["text"].split("Javobi topilmadi:")[1]
    p = me.send(photo=[{"file_id": "rasm"}])
    assert "Rasmdan quiz" in p["text"] and "4 ta savol" in p["text"]
    assert "Savol topilmadi" in me.send(document={"file_id": "bosh", "file_name": "a.docx"})["text"] and data(me.last()) == ["/yarat"]
    assert "matn qilib yuboring" in me.send(photo=[{"file_id": "rasm"}], caption="12345")["text"]
    monkeypatch.setattr(main, "QUIZ_DAILY", 3)
    assert "Ertaga davom eting" in me.send(text=savol(1) + savol(2))["text"]


def test_subscription_first_and_menu_has_back(main, bot, me):
    bot.left.add(main.BOT_CHANNEL)
    assert "obuna" in me.send(text=savol(1) + savol(2))["text"].lower()
    bot.left.clear()
    assert all(x in me.press("/help")["text"] for x in ("/yarat", "/himoya"))
    assert "Assalomu alaykum" in me.press("/menyu")["text"]
    assert "/menyu" in data(me.press("/quiz")) and "AI" not in me.send(text=savol(1) + savol(2))["text"][:2]
    assert "admin=delete_messages" in buttons(me.press("/himoya"))[0]["url"]


def test_deleting_the_account_removes_own_quizzes(main, bot, me):
    confirm(me, me.send(text=savol(1) + savol(2)))
    with main.db() as c:
        uid = c.execute("SELECT id FROM users WHERE tg_id=?", (NEW,)).fetchone()[0]
        assert c.execute("SELECT COUNT(*) FROM key_tests WHERE owner_id=?", (uid,)).fetchone()[0] == 1
        main.purge_student(c, uid)
        assert not c.execute("SELECT 1 FROM key_tests WHERE title='Mening quizim'").fetchone()
