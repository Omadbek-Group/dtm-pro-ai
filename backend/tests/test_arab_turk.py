"""Arab va Turk tili (hamda nemis tilining 2-to‘plami): savollar, darslar, A1–C2 mavzulari, bot quizi; sertifikat imtihoni taklif qilinmaydi."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_lessons import _study, gapir  # noqa: F401,E402

import bank_dtm  # noqa: E402
import botquiz  # noqa: E402
import exams  # noqa: E402
import lessons  # noqa: E402
import sanalar  # noqa: E402
import spets  # noqa: E402

TILLAR = [("Arab tili", "ar"), ("Turk tili", "tr")]
NEW = bank_dtm.rows(bank_dtm.ARAB_BY_SUBJECT) + bank_dtm.rows(bank_dtm.TURK_BY_SUBJECT)
OLD_DE = [r for r in bank_dtm.rows(bank_dtm.YANGI_BY_SUBJECT) if r[0] == "Nemis tili"]


def test_questions_are_valid_and_enough():
    keys = [(r[0], r[2]) for r in NEW + OLD_DE]
    assert len(keys) == len(set(keys)) and {r[0] for r in NEW} == {"Arab tili", "Turk tili", "Nemis tili"}
    for s, t, p, o, a, d in NEW:
        assert len(o) == 4 == len(set(o)) and a in "ABCD" and -3 <= d <= 3, p
        assert spets.section("dtm", s, t), (t, p)
        assert botquiz.fits(p, o), p
    for s in ("Arab tili", "Turk tili", "Nemis tili"):
        for x in spets.layout(s, 30):                       # ketma-ket 3 ta test takrorsiz chiqadi
            assert sum(r[0] == s and spets.section("dtm", s, r[1]) == x["name"] for r in NEW + OLD_DE) >= 3 * x["count"], (s, x)


def test_existing_site_gets_the_questions_once(client, main):
    with main.db() as c:
        n = lambda: {s: k for s, k in c.execute("SELECT subject, COUNT(*) FROM questions WHERE subject IN ('Arab tili','Turk tili','Nemis tili') "
                                                "AND pool='dtm' GROUP BY subject")}
        full = n()
        assert (full["Arab tili"], full["Turk tili"]) == tuple(sum(r[0] == s for r in NEW) for s, _ in TILLAR)
        c.executemany("DELETE FROM questions WHERE subject=? AND prompt=?", [(r[0], r[2]) for r in NEW])
        old = n()
        assert set(old) == {"Nemis tili"} and old["Nemis tili"] < full["Nemis tili"]
        c.execute("DELETE FROM meta WHERE key IN ('bank_arab_v1','bank_turk_v1')")            # yangilanishdan oldingi sayt
        main.migrate_spets_bank(c)
        main.migrate_spets_bank(c)
        assert n() == full


@pytest.mark.parametrize("subject,code", TILLAR)
def test_lessons_and_levels(client, S, gapir, subject, code):
    home = _study(client, S, subject)
    assert (home["code"], home["exam"], len(home["lessons"])) == (code, True, 6) and home["purposes"]
    assert [v["name"] for v in home["levels"]] == ["A1", "A2", "B1", "B2", "C1", "C2"]
    assert all(len(set(v["topics"])) == 8 for v in home["levels"])
    assert client.get(f"/api/lessons/{code}/1", headers=S).status_code == 200
    # Gapir bu til kodini bilmaydi: fan nomi ketadi, daraja mavzu nomida; o‘quvchiga dars nomi o‘zgarmaydi
    r = client.post("/api/lessons/topic", json={"subject": subject, "topic": "Aeroportda", "level": "A1"}, headers=S)
    body = gapir[-1][1]
    assert (body["subject"], body["title"]) == (subject, "Aeroportda (A1 daraja)") and not {"lang", "level"} & set(body)
    assert client.get(f"/api/lessons/t/{r.json()['id']}", headers=S).json()["title"] == "Aeroportda"
    assert "/?lang=&" in client.get("/api/speaking/live", headers=S).json()["url"]


def test_german_course_grew():
    assert len(lessons.COURSES["de"]) == 8


@pytest.mark.parametrize("subject,code", TILLAR)
def test_dtm_dates_and_multilevel_are_offered(client, main, S, subject, code):
    r = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": subject}, headers=S)
    assert r.status_code == 200, r.text
    with main.db() as c:
        f = exams.formats(c)
        assert subject not in exams.subject_mock_subjects(c)
    assert subject not in {x["value"] for x in f["daraja"]["langs"]}
    assert next(x["available"] for x in f["cefr"]["langs"] if x["value"] == subject)      # o‘z sertifikat imtihoni: Multilevel
    assert sum(subject in row[1] for row in sanalar.JADVAL) == 3
    for body in ({"kind": "daraja", "subject": subject, "pair": "A1"}, {"kind": "subject", "subject": subject}):
        assert client.post("/api/attempts/start", json=body, headers=S).status_code in (400, 404, 409, 422), body
