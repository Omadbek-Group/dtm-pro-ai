"""Dasturlash tillari: savol kodi haqiqatan shu javobni beradi, saytdagi test, bot menyusi, IT ustoz darslari."""
import contextlib
import io
import json
import os
import re
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, client, login, main  # noqa: F401,E402
from test_olimp import submit  # noqa: E402
import alifbo  # noqa: E402
import bank_it  # noqa: E402
import botquiz  # noqa: E402
import exams  # noqa: E402
import lessons  # noqa: E402
import telegram  # noqa: E402


def test_bank_is_sound():
    rows = bank_it.rows()
    assert len({r[2] for r in rows}) == len(rows)
    for _, lang, prompt, options, *_ in rows:
        assert len({o.lower() for o in options}) == 4 and botquiz.fits(prompt, options), prompt
    assert all(len(v) == sum(exams.DASTUR) and len(lang) >= 3 for lang, v in bank_it.BY_LANG.items())
    assert len({lessons.topic_key(lang) for lang in bank_it.BY_LANG}) == len(bank_it.BY_LANG)      # C, C++ va C# darslari alohida


def test_python_and_sql_answers_are_real():
    n = 0
    for prompt, options in bank_it.BY_LANG["Python"]:
        if m := re.fullmatch(r"Python: (.+) nima chiqaradi\?", prompt):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                exec(m[1], {})
            assert out.getvalue().strip() == options[0], prompt
            n += 1
    assert n >= 8
    sql, = [(re.search(r"SELECT.+ t\.", p)[0][:-1], o[0]) for p, o in bank_it.BY_LANG["SQL"] if p.startswith("SQL: ")]
    assert sqlite3.connect(":memory:").execute(sql[0]).fetchone()[0] == float(sql[1])


def test_new_letters_keep_code_words():
    assert alifbo.to_new("echo $a; [1].each, Scratch va necha, chiqaradi") == "echo $a; [1].each, Scratch va neça, çiqaradi"
    assert alifbo.convertible(botquiz.base("Dasturlash: C tili"), "C tilida nima chiqaradi?")


@pytest.mark.parametrize("lang", ["Python", "C++"])
def test_exam_runs_to_result(client, main, S, lang):
    r = client.post("/api/attempts/start", json={"kind": "dastur", "subject": lang}, headers=S)
    assert r.status_code == 200, r.text
    a = r.json()
    qs = [q for b in a["blocks"] for q in b["questions"]]
    assert len(qs) == 12 and {q["topic"] for q in qs} == {lang} and a["title"] == f"Dasturlash · {lang}"
    res = submit(client, main, S, a)
    assert (res["score"], res["max_score"], res["sources"]) == (12, 12, [])
    assert client.post("/api/attempts/start", json={"kind": "dastur", "subject": "Pascal"}, headers=S).status_code == 400


def test_other_exams_stay_clean(client, main, S):
    with main.db() as c, exams.center_scope(None):
        for pool in ("dtm", "cert", "sat", "olimp", "maktab", None):
            assert not c.execute(f"SELECT 1 FROM questions WHERE pool='dastur' AND {exams.pool_sql(pool)}").fetchone(), pool
        quiz = botquiz.pool(c)
    assert client.get("/api/formats", headers=S).json()["dastur"]["langs"] == list(bank_it.BY_LANG)
    top = [b["text"] for row in botquiz.menu(list(quiz))["inline_keyboard"] for b in row]
    inside = [b["callback_data"] for row in botquiz.menu(list(quiz), True)["inline_keyboard"] for b in row]
    assert "💻 Dasturlash tillari" in top and "Python" not in top and "IT va dasturlash" in top
    assert sorted(inside) == sorted("/quiz Dasturlash: " + lang for lang in bank_it.BY_LANG)
    assert botquiz.group_seconds("Dasturlash: Python") == 60


def test_bot_language_menu_and_quiz(client, main, S, monkeypatch):
    sent = []
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", lambda method, **p: sent.append((method, p)) or {"poll": {"id": "p1"}, "message_id": 1})
    monkeypatch.setattr(main, "bot_missing_channels", lambda tg_id: [])
    monkeypatch.setattr(main, "later", lambda *a: None)
    with main.db() as c:
        c.execute("UPDATE users SET tg_id=NULL"), c.execute("UPDATE users SET tg_id=700 WHERE username='student'")

    def write(text, chat=700, kind="private"):
        sent.clear()
        main.telegram_update({"message": {"message_id": 5, "text": text, "chat": {"type": kind, "id": chat}, "from": {"id": 700}}})
        return sent[-1]
    for method, p in (write("/dasturlash"), write("/quiz Dasturlash tillari", -100, "supergroup")):
        assert method == "sendMessage" and "/quiz Dasturlash: Rust" in json.dumps(p["reply_markup"])
    method, p = write("/quiz Dasturlash: C tili")
    assert method == "sendPoll" and p["question"].startswith("1/10. ") and p["type"] == "quiz"


def test_it_teacher_topics(client, main, S, monkeypatch):
    assert client.put("/api/me/subject", json={"subject": bank_it.SUBJECT}, headers=S).status_code == 200
    d = client.get("/api/lessons", headers=S).json()
    assert d["code"] == "das" and [x["title"] for x in d["lessons"]][0] == "Python: birinchi dastur"
    assert set(bank_it.BY_LANG) <= set(d["topics"])
