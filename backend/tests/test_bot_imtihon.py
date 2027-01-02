"""Saytdagi ishlar botning o‘zida: imtihon, natija, xatolar, hamyon, profil va ustoz ishlari."""
import json
import os
import re
import sys
from datetime import timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, answer_key, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
import telegram  # noqa: E402

USTOZ = 7001


@pytest.fixture
def tg(bot, main, monkeypatch):
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    bot.sent.clear()

    def last():
        return next(p for m, p in reversed(bot.sent) if m == "sendMessage")

    def press(data, who=ME):
        bot.update(callback_query={"id": "q", "from": {"id": who}, "data": data, "message": {"chat": {"type": "private", "id": who}, "text": "x"}})
        return last()

    def reply(text, who=ME, **kw):
        bot.update(message={"chat": {"type": "private", "id": who}, "from": {"id": who}, "reply_to_message": {"text": last()["text"]},
                            **({"caption": text} if kw else {"text": text}), **kw})
        return last()

    def say(text, who=ME):
        bot.say(text, who)
        return last()
    bot.press, bot.say_, bot.reply, bot.last = press, say, reply, last
    return bot


def datas(p):
    return [b["callback_data"] for b in buttons(p) if "callback_data" in b]


def attempt(main, aid=None):
    with main.db() as c:
        return dict(c.execute("SELECT * FROM attempts" + (" WHERE id=?" if aid else " ORDER BY id DESC LIMIT 1"), (aid,) if aid else ()).fetchone())


def test_menus_lead_to_start(tg):
    """Menyudagi har bir tugma ishlaydi va imtihon tasdig‘iga olib boradi."""
    todo, seen, starts = ["/im"], set(), set()
    while todo:
        p = tg.press(todo.pop())
        assert "⚠️" not in p["text"] and "eskirgan" not in p["text"], p["text"]
        assert len(p["text"]) <= 4096 and all(len(d.encode()) <= 64 for d in datas(p))
        starts |= {d for d in datas(p) if d.startswith("/im s ")}
        new = {d for d in datas(p) if d.startswith("/im") and not d.startswith("/im s ")} - seen
        # bir xil savolli uzun ro‘yxatlardan (DTM 2-fani) faqat bittasi yetadi
        kinds = {}
        for d in sorted(new):
            kinds.setdefault(re.sub(r"[^ |]+(\|.*)?$", "", d) if "dtm ikki" in d or "dtm full" in d else d, d)
        seen |= new
        todo += kinds.values()
    got = {d.split()[2] for d in starts}
    assert got >= {"dtm", "subject", "cefr", "ielts", "daraja", "sat", "olimp", "maktab", "dastur", "prava"}


def test_exam_in_bot(client, main, S, tg):
    p = tg.press("/im b dtm fan Kimyo")
    assert "Bepul" in p["text"] and "/im s dtm fan Kimyo" in datas(p)
    p = tg.press("/im s dtm fan Kimyo")
    a = attempt(main)
    aid, ids = a["id"], [q for b in json.loads(a["blocks"]) for q in b["question_ids"]]
    site = client.get(f"/api/attempts/{aid}", headers=S).json()
    key = answer_key(main, site)
    assert f"1/{len(ids)}" in p["text"] and f"/im j {aid} 0 A" in datas(p)
    p = tg.press(f"/im j {aid} 0 {key[str(ids[0])]}")
    assert f"2/{len(ids)}" in p["text"]                                   # javobdan keyin o‘zi keyingisiga o‘tadi
    p = tg.say_(key[str(ids[1])].lower())                                 # harfni yozsa ham bo‘ladi
    assert f"3/{len(ids)}" in p["text"]
    wrong = next(x for x in "ABCD" if x != key[str(ids[2])])
    tg.press(f"/im j {aid} 2 {wrong}")
    assert client.get(f"/api/attempts/{aid}", headers=S).json()["answers"] == {str(ids[0]): key[str(ids[0])], str(ids[1]): key[str(ids[1])], str(ids[2]): wrong}
    assert f"/im q {aid} 3" in datas(tg.press(f"/im r {aid}")) and f"/im q {aid} 0" not in datas(tg.last())
    tg.press(f"/im j {aid} 999 A")                                        # bo‘lmagan savol hech narsani buzmaydi
    assert f"{len(ids) - 3} ta savol javobsiz" in tg.press(f"/im tugat {aid}")["text"]
    p = tg.press(f"/im ok {aid}")
    assert f"2/{len(ids)}" in p["text"] and f"/natija {aid} 0" in datas(p)
    assert attempt(main, aid)["correct"] == 2
    tg.press(f"/im j {aid} 3 A")                                          # topshirilgandan keyin javob yozilmaydi
    assert len(json.loads(attempt(main, aid)["answers"])) == 3
    p = tg.press(f"/natija {aid} 0")
    assert "✅" in p["text"] and f"/natija {aid} 1" in datas(p)
    assert f"/natija {aid}" in datas(tg.press("/natijalar"))

    p = tg.press("/xatolarim")
    qid = next(d for d in datas(p) if d.endswith(" A")).split()[1]
    with main.db() as c:
        right = c.execute("SELECT answer FROM questions WHERE id=?", (qid,)).fetchone()[0]
    assert "✅" in tg.press(f"/xatolarim {qid} {right}")["text"]


def test_foreign_attempt_closed(client, main, tg):
    """Birovning imtihoni raqamini yozib bo‘lmaydi."""
    client.post("/api/auth/register", json={"name": "Begona", "username": "begona_1", "password": "Parol-2026x"})
    tg.press("/im s dtm fan Kimyo")
    aid = attempt(main)["id"]
    with main.db() as c:
        c.execute("UPDATE attempts SET user_id=(SELECT id FROM users WHERE username='begona_1') WHERE id=?", (aid,))
    for cmd in (f"/im q {aid} 0", f"/im j {aid} 0 A", f"/im ok {aid}", f"/natija {aid}"):
        assert "⚠️" in tg.press(cmd)["text"]
    assert attempt(main, aid)["status"] == "in_progress" and attempt(main, aid)["answers"] in (None, "", "{}")


def test_writing_and_time(client, main, S, T, tg):
    p = tg.press("/im s ielts writing academic")
    aid = attempt(main)["id"]
    assert "✍️" in p["text"]
    tg.say_("Birinchi bo‘lak matni.")
    tg.say_("Ikkinchi bo‘lak matni.")
    draft = lambda: [v for v in json.loads(attempt(main, aid)["draft"] or "{}").values() if v]      # noqa: E731
    assert draft() == ["Birinchi bo‘lak matni.\n\nIkkinchi bo‘lak matni."]
    tg.say_("/sanalar")                                                   # boshqa bo‘limga o‘tdi: endi yozgani insho emas
    tg.say_("salom")
    assert len(draft()) == 1 and "salom" not in draft()[0]
    tg.press(f"/im w {aid} 0")
    assert draft() == []
    tg.say_("The chart shows that the number of students increased every year. " * 8)
    with main.db() as c:                                                  # vaqti tugadi
        c.execute("UPDATE attempts SET deadline=? WHERE id=?", (main.ts(main.now() - timedelta(hours=1)), aid))
    main.bot_exam_over(ME, dict(id=attempt(main, aid)["user_id"], role="student", name="x", is_admin=0), aid)
    assert attempt(main, aid)["status"] == "submitted" and "tugadi" in " ".join(p.get("text", "") for _, p in tg.sent[-3:])
    with main.db() as c:
        wid = c.execute("SELECT id FROM writings WHERE attempt_id=?", (aid,)).fetchone()[0]
        c.execute("UPDATE users SET tg_id=?, tg_ok='1' WHERE username='teacher'", (USTOZ,))
    assert f"/yozma {wid}" in datas(tg.press("/yozma", USTOZ))
    assert "Ish №" in tg.press(f"/yozma {wid} baho", USTOZ)["text"]
    assert "raqam" in tg.reply("yaxshi", USTOZ)["text"]
    tg.press(f"/yozma {wid} baho", USTOZ)
    tg.reply("6.5 Fikrlar yaxshi", USTOZ)
    p = tg.press(f"/yozma {wid}")
    assert "6.5" in p["text"] and "Fikrlar yaxshi" in p["text"]


def test_profile_and_wallet(client, main, S, T, tg, monkeypatch):
    p = tg.press("/profil fan")
    assert "/profil fan Biologiya" in datas(p)
    assert "Biologiya" in tg.press("/profil fan Biologiya")["text"]
    assert client.get("/api/auth/me", headers=S).json()["study_subject"] == "Biologiya"
    assert "⚠️" in tg.press("/profil fan Yo‘q fan")["text"]
    assert "mustaqil" in tg.press("/profil markaz 0")["text"]

    assert "/hamyon toldir" not in datas(tg.press("/hamyon"))             # karta kiritilmagan
    with main.db() as c:
        c.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('pay_settings',?)", (json.dumps({**main.PAY_DEFAULTS, "card": "0000 0000 0000 0000", "holder": "Sinov"}),))
    monkeypatch.setattr(telegram, "download", lambda fid: b"\xff\xd8\xff\xe0" + b"0" * 200)
    tg.press("/hamyon toldir")
    photo = {"photo": [{"file_id": "chek"}]}
    tg.reply("", **photo)                                                 # summasiz chek saqlanmaydi
    count = lambda: len(client.get("/api/wallet", headers=S).json()["topups"])      # noqa: E731
    assert count() == 0
    assert "✅" in tg.reply("50 000", **photo)["text"] and count() == 1


def test_staff_in_bot(client, main, S, T, tg):
    with main.db() as c:
        c.execute("UPDATE users SET tg_id=?, tg_ok='1' WHERE username='teacher'", (USTOZ,))
        c.execute("UPDATE users SET balance=0 WHERE username='student'")
    tg.press("/im s dtm fan Kimyo")
    aid = attempt(main)["id"]
    tg.press(f"/im ok {aid}")
    assert "📊" in tg.press("/natijalar", USTOZ)["text"]
    assert "👨‍🎓" in tg.press("/oquvchilar", USTOZ)["text"]
    tg.press("/oquvchilar fayl", USTOZ)
    assert tg.sent[-1][0] == "sendDocument" and tg.sent[-1][1]["_file"][:2] == b"PK"

    tg.press("/mock yangi", USTOZ)
    assert "⚠️" in tg.reply("Sinov\nDTM Kimyo\nertaga\n3", USTOZ)["text"]
    at = (main.now() + timedelta(days=2)).strftime("%d.%m.%Y %H:%M")
    tg.press("/mock yangi", USTOZ)
    p = tg.reply(f"Kimyo sinovi\nDTM Kimyo\n{at}\n3\n20 000", USTOZ)
    with main.db() as c:
        m = dict(c.execute("SELECT * FROM mocks ORDER BY id DESC LIMIT 1").fetchone())
    assert (m["title"], m["kind"], m["part"], m["subject"], m["price"]) == ("Kimyo sinovi", "dtm", "fan", "Kimyo", 20000) and "Kimyo sinovi" in p["text"]
    assert f"/im mock {m['id']} yoz" in datas(tg.press(f"/im mock {m['id']}"))
    assert f"/im mock {m['id']} tola" in datas(tg.press(f"/im mock {m['id']} yoz"))
    assert "⚠️" in tg.press(f"/im mock {m['id']} tola")["text"]            # hamyonda pul yo‘q
    assert "o‘chirilsinmi" in tg.press(f"/mock {m['id']} ochir", USTOZ)["text"]
    tg.press(f"/mock ochir {m['id']}", USTOZ)
    with main.db() as c:
        assert not c.execute("SELECT 1 FROM mocks WHERE id=?", (m["id"],)).fetchone()
    tg.press(f"/mock yangi Soxta\nDTM Kimyo\n{at}\n3")                     # o‘quvchi mock yarata olmaydi
    with main.db() as c:
        assert not c.execute("SELECT 1 FROM mocks WHERE title='Soxta'").fetchone()


def test_manage_key_test(client, main, T, tg):
    with main.db() as c:
        c.execute("UPDATE users SET tg_id=?, tg_ok='1' WHERE username='teacher'", (USTOZ,))
    tg.say_("Kimyo, 1-mavzu\n1a2b3c", USTOZ)
    with main.db() as c:
        code = c.execute("SELECT code FROM key_tests ORDER BY rowid DESC LIMIT 1").fetchone()[0]
    row = lambda: client.get("/api/teacher/keytests", headers=T).json()["tests"]      # noqa: E731
    assert f"/quizlarim {code} yop" in datas(tg.press(f"/quizlarim {code}", USTOZ))
    assert f"/quizlarim {code} och" in datas(tg.press(f"/quizlarim {code} yop", USTOZ))
    tg.press(f"/quizlarim {code} kalit", USTOZ)
    tg.reply("1a2b3d", USTOZ)
    with main.db() as c:
        assert "d" in c.execute("SELECT key FROM key_tests WHERE code=?", (code,)).fetchone()[0].lower()
    tg.press(f"/quizlarim {code} varaqa", USTOZ)
    assert tg.sent[-1][0] == "sendDocument" and tg.sent[-1][1]["_file"][:4] == b"%PDF"
    tg.press(f"/quizlarim {code} ochir ha")                               # begona odam o‘chira olmaydi
    assert len(row()) == 1
    tg.press(f"/quizlarim {code} ochir", USTOZ)
    assert len(row()) == 1                                                # avval tasdiq so‘raladi
    tg.press(f"/quizlarim {code} ochir ha", USTOZ)
    assert row() == []


def test_one_message_is_edited(client, main, tg, monkeypatch, tmp_path):
    """Haqiqiy Telegramdagidek xabar raqami bilan: savol bitta xabarda almashadi, matn va audio bir marta yuboriladi."""
    fake, n = telegram.api, [100]

    def api(method, **p):
        out = fake(method, **p)
        n[0] += 1
        return {"message_id": n[0]} if method in ("sendMessage", "sendAudio", "sendPhoto", "sendDocument") else out
    monkeypatch.setattr(telegram, "api", api)

    def press(data, mid):
        tg.sent.clear()
        tg.update(callback_query={"id": "q", "from": {"id": ME}, "data": data, "message": {"chat": {"type": "private", "id": ME}, "message_id": mid, "text": "x"}})
        return [(m, p) for m, p in tg.sent if m != "answerCallbackQuery"]
    press("/im s dtm fan Kimyo", 50)
    aid = attempt(main)["id"]
    with main.db() as c:
        mid = c.execute("SELECT mid FROM bot_exam WHERE attempt_id=?", (aid,)).fetchone()[0]
    calls = press(f"/im j {aid} 0 A", mid)
    assert [m for m, _ in calls] == ["editMessageText"] and calls[0][1]["message_id"] == mid
    tg.sent.clear()
    tg.say("b")                                                            # yozib javob berdi: eski savol o‘chadi, yangisi pastda
    assert [m for m, _ in tg.sent] == ["deleteMessage", "sendMessage"] and tg.sent[0][1]["message_id"] == mid

    calls = press("/im s cefr listening Turk tili", 60)
    aid = attempt(main)["id"]
    kinds = [m for m, _ in calls]
    assert any(m == "sendAudio" for m in kinds) and kinds[-1] in ("sendMessage", "deleteMessage"), kinds
    with main.db() as c:
        mid = c.execute("SELECT mid FROM bot_exam WHERE attempt_id=?", (aid,)).fetchone()[0]
    assert [m for m, _ in press(f"/im q {aid} 1", mid)] == ["editMessageText"]
    assert "sendAudio" in [m for m, _ in press(f"/im m {aid} 1", mid)]       # so‘rasa, qayta yuboriladi

    # tayyor yozuvi yo‘q matn: AI ovozi fayl bo‘lib boradi
    monkeypatch.setattr(main.speaking, "enabled", lambda: True)
    monkeypatch.setattr(main, "media_dir", lambda: str(tmp_path))
    (tmp_path / "ai.wav").write_bytes(b"RIFF")
    monkeypatch.setattr(main, "ai_voice", lambda lang, text: {"name": "ai.wav"})
    monkeypatch.setattr(main.sertifikat, "voice_file", lambda code, text: "")
    calls = press("/im s cefr listening Arab tili", 70)
    assert any(m == "sendDocument" and p["_file"] == b"RIFF" for m, p in calls)
