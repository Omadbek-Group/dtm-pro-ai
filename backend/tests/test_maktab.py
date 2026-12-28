"""Maktabga tayyorlov (Prezident, al-Xorazmiy) va imtihon sanalari: tuzilish, boshqa imtihonga aralashmaslik, kun sanog‘i, bot."""
import os
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_olimp import submit  # noqa: E402
import bank_maktab  # noqa: E402
import botquiz  # noqa: E402
import exams  # noqa: E402
import sanalar  # noqa: E402


def test_bank_is_sound():
    rows = bank_maktab.rows()
    assert len({p for _, _, p, *_ in rows}) == len(rows)
    for _, _, prompt, options, *_ in rows:
        assert len(options) == len({o.lower() for o in options}) == 4 and botquiz.fits(prompt, options), prompt


@pytest.mark.parametrize("key,total,minutes", [("prezident1", 30, 90), ("prezident2", 80, 130), ("xorazmiy", 45, 105)])
def test_exam_runs_to_result(client, main, S, key, total, minutes):
    r = client.post("/api/attempts/start", json={"kind": "maktab", "subject": key}, headers=S)
    assert r.status_code == 200, r.text
    a = r.json()
    qs = [q for b in a["blocks"] for q in b["questions"]]
    assert len(qs) == len({q["id"] for q in qs}) == total and a["title"] == exams.MAKTAB[key][0]
    assert main.parse_ts(a["deadline"]) - main.parse_ts(a["started_at"]) == timedelta(minutes=minutes)
    first = len(a["blocks"][0]["questions"])
    res = submit(client, main, S, a)      # yordamchi faqat birinchi blokka javob beradi
    assert (res["correct"], res["score"], res["max_score"]) == (first, first, total)
    assert res["sources"] == [] and "Dastur" not in str(res["blocks"])      # DTM yoki sertifikat dasturi manba qilib ko‘rsatilmaydi


def test_levels_and_no_leak(client, main, S):
    with main.db() as c, exams.center_scope(None):
        b, = exams.build_blocks(c, "maktab", None, "prezident1")
        level = dict(c.execute(f"SELECT id, difficulty FROM questions WHERE id IN ({','.join(map(str, b['question_ids']))})").fetchall())
        assert [level[q] for q in b["question_ids"]] == [0.0] * 10 + [1.0] * 10 + [2.0] * 10
        for pool in ("dtm", "cert", "sat", "olimp", None):
            assert not c.execute(f"SELECT 1 FROM questions WHERE pool='maktab' AND {exams.pool_sql(pool)}").fetchone(), pool
        quiz = botquiz.pool(c)
    assert {botquiz.MAKTAB + s for s in bank_maktab.BY_SUBJECT} <= set(quiz)
    assert botquiz.base("Maktabga tayyorlov: Ingliz tili") == "Ingliz tili" and botquiz.group_seconds("Maktabga tayyorlov: Mantiq") == 60
    fanlar = [s for s in quiz if not s.startswith(botquiz.DASTUR)]
    assert len(botquiz.menu(list(quiz))["inline_keyboard"]) * 2 >= len(fanlar) + 1      # hamma tugma 64 baytga sig‘adi, dasturlash tillari bitta tugmada
    assert client.post("/api/attempts/start", json={"kind": "maktab", "subject": "Matematika"}, headers=S).status_code == 400
    assert [x["questions"] for x in client.get("/api/formats", headers=S).json()["maktab"]] == [30, 80, 45]


def row(day: str, title: str, *subjects):
    return next((r for r in sanalar.royxat(date.fromisoformat(day), subjects)["rows"] if title in r["title"]), None)


def test_countdown_and_registration():
    r = row("2026-12-27", "yanvar")
    assert (r["days"], r["reg"], r["when"]) == (13, "open", "9–22-yanvar") and "1 kun qoldi" in r["reg_text"]
    assert "bugun oxirgi kun" in row("2026-12-28", "yanvar")["reg_text"]
    assert row("2026-12-29", "yanvar")["reg"] == "pay" and row("2026-12-30", "yanvar")["reg"] == "closed"
    assert (row("2027-01-09", "yanvar")["days"], row("2027-01-09", "yanvar")["until"]) == (0, "imtihonlar ketmoqda")
    assert row("2027-01-22", "yanvar") and not row("2027-01-23", "yanvar")
    assert row("2026-12-27", "Matematika")["reg"] == "soon" and row("2026-12-27", "Matematika")["when"] == "24-aprel – 8-may"
    dtm = row("2027-06-04", "DTM")
    assert (dtm["days"], dtm["until"], dtm["when"]) == (1, "ro‘yxat ochilguncha", "") and row("2027-06-05", "DTM")["reg"] == "open"


def test_table_is_consistent():
    for nom, _, *sana, _, url in sanalar.JADVAL:
        given = [date.fromisoformat(s) for s in sana if s]
        assert given == sorted(given) and url.startswith("https://t.me/BaholashUz/"), nom


def test_own_subject_first():
    rows = sanalar.royxat(date(2026, 12, 27), ["Matematika"])["rows"]
    assert [r["title"] for r in rows if r["mine"]] == ["Milliy sertifikat: Matematika, Tarix", "DTM: bakalavriatga qabul 2027"] and rows[0]["mine"]
    assert all("_tartib" not in r for r in rows)
    assert all(r["mine"] for r in sanalar.royxat(date(2026, 12, 27), [None, ""])["rows"])      # bosh admin
    rows = sanalar.royxat(date(2026, 12, 30), ["Ingliz tili"])["rows"]      # yanvarga endi yozilib bo‘lmaydi: fevral tepada
    assert "fevral" in rows[0]["title"]


def test_api_for_both_roles(client, S, T):
    assert client.get("/api/dates").status_code == 401
    for h in (S, T):
        d = client.get("/api/dates", headers=h).json()
        assert {"rows", "waiting"} == set(d) and len(d["waiting"]) == 2
