"""Test kodi: Word/PDF’dan savolma-savol test, kod yozilganda botda va guruhda boshlanadi."""
import io
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons, group  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_ikki_fan import staff  # noqa: E402
from test_features import make_pdf  # noqa: E402
import importer  # noqa: E402
import kalit  # noqa: E402
import telegram  # noqa: E402

UZTOZ = 501
FILE = "1. Suv formulasi?\nA) CO2\nB) H2O\nC) NaCl\n2. 2+2 nechaga teng?\nA) 4\nB) 5\nC) 6\n3. " + "Uzun savol " * 40 + "\nA) ha\nB) yo‘q\n"
KEY = "Javoblar: 1-B 2-A 3-B"


def docx_file(text):
    import docx
    d, out = docx.Document(), io.BytesIO()
    for line in text.split("\n"):
        d.add_paragraph(line)
    d.save(out)
    return out.getvalue()


@pytest.fixture
def test_code(client, main, T, bot, monkeypatch):
    """Ustoz botga Word fayl tashladi. Qaytaradi: (test kodi, ustoz sarlavhasi)."""
    monkeypatch.setattr(telegram, "download", lambda fid: docx_file({"toza": FILE, "kalitli": FILE + KEY, "faqat_kalit": KEY}[fid]))
    monkeypatch.setattr(main, "SUB_ASKS", {})
    _, A = center(client, T, "Alfa markaz", "alfa_admin")
    _, K = staff(client, A, "Kimyo", "alfa_kimyo")
    link = client.post("/api/me/telegram/link", headers=K).json()["url"].split("start=")[1]
    bot.say("/start " + link, UZTOZ)
    upload(bot, "kalitli", "Kimyo, 5-mavzu")
    return re.search(r"kodi: (\d{5})", bot.sent[-1][1]["text"])[1], K


def upload(bot, fid, caption=""):
    bot.sent.clear()
    bot.update(message={"chat": {"type": "private", "id": UZTOZ}, "from": {"id": UZTOZ}, "caption": caption,
                        "document": {"file_id": fid, "file_name": "test.docx"}})


def texts(bot):
    return [p.get("text", "") for m, p in bot.sent if m == "sendMessage"]


def pick(bot, letter, who=ME):
    i = max(n for n, (m, _) in enumerate(bot.sent) if m == "sendPoll")
    bot.update(poll_answer={"poll_id": f"p{i + 1}", "user": {"id": who, "first_name": "Ali"}, "option_ids": [ord(letter) - 65]})


def test_word_file_becomes_timed_test(client, main, bot, test_code):
    code, K = test_code
    rows = buttons(bot.sent[0][1])
    assert rows[0]["url"].endswith("?startgroup=t_" + code) and "✅ 60 s" in [b["text"] for b in rows]
    assert buttons(bot.sent[1][1])[0]["url"].endswith("?start=t_" + code) and "1B" not in bot.sent[1][1]["text"]
    bot.say(f"/vaqt {code} 90")                       # begona odam vaqtni o‘zgartira olmaydi
    bot.say(f"/vaqt {code} 7", UZTOZ)
    with main.db() as c:
        assert kalit.find(c, code)["seconds"] == 60
    bot.say(f"/vaqt {code} 90", UZTOZ)

    bot.sent.clear()
    bot.press("/kod")
    assert bot.sent[-1][1]["reply_markup"]["force_reply"] and "5 xonali" in bot.sent[-1][1]["text"]
    bot.say(code)
    p = bot.polls()[-1]
    assert p["question"] == "1/3. Suv formulasi?" and p["open_period"] == 90 and [o["text"] for o in p["options"]] == ["CO2", "H2O", "NaCl"]
    assert p["type"] == "regular" and "correct_option_ids" not in p      # kalit tarqalmasin
    bot.say(code)
    assert len(bot.polls()) == 1 and "Test ketyapti" in texts(bot)[-1]
    pick(bot, "A", who=777)                            # savol boshqaga uzatilgan
    assert len(bot.polls()) == 1
    pick(bot, "B")
    pick(bot, "C")
    assert texts(bot)[-1].startswith("3/3. Uzun savol") and "B) yo‘q" in texts(bot)[-1]      # sig‘magan savol alohida xabar
    assert [o["text"] for o in bot.polls()[-1]["options"]] == ["A", "B"]
    pick(bot, "B")
    assert "Test tugadi" in texts(bot)[-1] and "2/3 (67%)" in texts(bot)[-1] and "Xato: 2" in texts(bot)[-1]
    r, = client.get(f"/api/teacher/keytests/{code}", headers=K).json()
    assert (r["answers"], r["wrong"]) == ("BCB", [2])
    bot.say(code)
    assert "topshirgansiz" in texts(bot)[-1] and len(bot.polls()) == 3
    # kalit tuzatilsa savollar soniga va variantlarga mos bo‘lishi shart
    edit = lambda key: client.put(f"/api/teacher/keytests/{code}", headers=K, json={"title": "Kimyo", "key": key})      # noqa: E731
    assert edit("ba").status_code == edit("bad").status_code == 422 and edit("bcb").status_code == 200
    assert client.get(f"/api/teacher/keytests/{code}", headers=K).json()[0]["correct"] == 3


def test_pause_resume_stop_and_subscription(client, main, bot, test_code):
    code, K = test_code
    bot.left.add(main.BOT_CHANNEL)
    bot.say(code)
    assert buttons(bot.sent[-1][1])[-1]["callback_data"] == "/kod " + code and not bot.polls()
    bot.left.clear()
    bot.press("/kod " + code)
    pick(bot, "B")
    bot.timeout()
    bot.left.add(main.BOT_CHANNEL)
    pick(bot, "A")                                     # oxirgi savol: javob yozilib, test yakunlanadi
    assert "Javobsiz: 2" in texts(bot)[-1] and client.get(f"/api/teacher/keytests/{code}", headers=K).json()[0]["answers"] == "B-A"

    bot.left.clear()
    upload(bot, "kalitli", "Ikkinchi")
    second = re.search(r"kodi: (\d{5})", bot.sent[-1][1]["text"])[1]
    upload(bot, "kalitli", "Uchinchi")
    third = re.search(r"kodi: (\d{5})", bot.sent[-1][1]["text"])[1]
    bot.sent.clear()
    bot.say("/start t_" + second)
    bot.timeout()
    bot.timeout()
    assert "to‘xtab turibdi" in texts(bot)[-1] and [b["callback_data"] for b in buttons(bot.sent[-1][1])] == ["/kod " + second, "/stop"]
    bot.say(third)
    assert "tugamagan test bor" in texts(bot)[-1] and len(bot.polls()) == 2
    bot.press("/kod " + second)
    assert bot.polls()[-1]["question"].startswith("3/3")
    bot.press("/stop")
    assert "natija yozilmadi" in texts(bot)[-1]        # birorta javob yo‘q: urinish sarflanmaydi
    client.delete(f"/api/teacher/keytests/{third}", headers=K)
    bot.say(third)
    assert "topilmadi" in texts(bot)[-1]


def test_pdf_and_incomplete_files():
    lines = ["1. 2+2 nechaga teng?", "A) 3 B) 4 C) 5", "2. 3+3 nechaga teng?", "A) 6 B) 7 C) 8"]
    text = importer.extract_text("a.pdf", make_pdf(lines))
    assert [q["options"] for q in kalit.quiz(text, "BA")] == [["3", "4", "5"], ["6", "7", "8"]]
    assert kalit.quiz(text, "BAC") is None and kalit.quiz(text, "BD") is None and kalit.quiz("Savolsiz matn", "BA") is None


def test_group(client, main, bot, group, test_code):
    code, K = test_code
    bot.sent.clear()
    group.say("12", who=UZTOZ)
    group.say("10000" if code != "10000" else "10001", who=UZTOZ)
    assert not bot.sent                                # guruhdagi oddiy raqamlarga aralashmaydi
    group.say(code, who=ME)
    assert "faqat uni tuzgan ustoz" in texts(bot)[-1] and not bot.polls()
    group.say("/kod", who=UZTOZ)
    assert bot.sent[-1][1]["reply_markup"]["force_reply"]
    group.say(f"/start@dtm_test_bot t_{code}", who=UZTOZ)      # «Guruhda boshlash» tugmasi
    p = bot.polls()[-1]
    assert bot.sent[-1][1]["chat_id"] == group.chat and p["type"] == "quiz" and p["correct_option_ids"] == [1]
    group.say(code, who=UZTOZ)
    assert "Quiz ketyapti" in texts(bot)[-1]
    pick(bot, "B")
    pick(bot, "A", who=3)
    assert len(bot.polls()) == 1                       # guruhda hamma vaqt tugashini kutadi
    for _ in range(3):
        group.tick()
    assert "Kimyo, 5-mavzu quizi tugadi" in texts(bot)[-1] and "🥇 Ali: 1/3" in texts(bot)[-1]
    r, = client.get(f"/api/teacher/keytests/{code}", headers=K).json()
    assert r["answers"] == "B--"                       # akkaunti ulangan o‘quvchining natijasi ustozga tushadi


def test_pdf_goes_from_bot_to_group(client, main, bot, group, test_code, monkeypatch):
    lines = ["1. 2+2 nechaga teng?", "A) 3 B) 4 C) 5", "2. 3+3 nechaga teng?", "A) 6 B) 7 C) 8"]
    monkeypatch.setattr(telegram, "download", lambda fid: make_pdf(lines))
    bot.sent.clear()
    bot.update(message={"chat": {"type": "private", "id": UZTOZ}, "from": {"id": UZTOZ}, "caption": "Matematika\n1b2a",
                        "document": {"file_id": "pdf", "file_name": "test.pdf"}})
    code = re.search(r"kodi: (\d{5})", texts(bot)[-1])[1]
    bot.say(f"/vaqt {code} 30", UZTOZ)
    group.say(code, who=UZTOZ)
    p = bot.polls()[-1]
    assert (p["type"], p["open_period"], p["correct_option_ids"]) == ("quiz", 30, [1]) and [o["text"] for o in p["options"]] == ["3", "4", "5"]
    pick(bot, "B")
    group.tick()
    pick(bot, "A")
    group.tick()
    assert "Matematika quizi tugadi" in texts(bot)[-1] and "Ali: 2/2" in texts(bot)[-1]


def test_files_without_full_questions_stay_file_tests(client, main, bot, test_code):
    upload(bot, "faqat_kalit", "Varaqdagi test")
    assert "Botga shu kodni" not in "".join(texts(bot)) and "Kalit fayldan o‘qildi" in texts(bot)[-1]
    upload(bot, "toza", "Kimyo\n1b2a3b")               # kalit izohda, savollar faylda
    assert "Botga shu kodni" in texts(bot)[-1]
    code = re.search(r"kodi: (\d{5})", texts(bot)[-1])[1]
    with main.db() as c:
        t = kalit.find(c, code)
    assert len(t["files"]) == 1 and [q["answer"] for q in t["quiz"]] == ["B", "A", "B"]
    upload(bot, "toza", "Kimyo\n1b2a")                 # kalit savollar soniga mos emas
    assert "Botga shu kodni" not in "".join(texts(bot))


def test_newcomer_opens_teacher_link_without_the_app(main, bot, test_code):
    bot.say("/start t_" + test_code[0], who=31339)
    assert bot.polls()[-1]["chat_id"] == 31339
    bot.say("/stop", who=31339)
    with main.db() as c:
        c.execute("DELETE FROM group_quiz WHERE chat=31339")
        c.execute("DELETE FROM users WHERE tg_id=31339")
