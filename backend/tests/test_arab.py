"""Arab tili: savollar, darslar, A1–C2 mavzulari, bot quizi; sertifikat va gapirish imtihoni taklif qilinmaydi."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_lessons import _study, gapir  # noqa: F401,E402

import bank_dtm  # noqa: E402
import botquiz  # noqa: E402
import exams  # noqa: E402
import lessons  # noqa: E402
import sanalar  # noqa: E402
import spets  # noqa: E402

AR = "Arab tili"
NEW = bank_dtm.rows(bank_dtm.ARAB_BY_SUBJECT)


def test_questions_are_valid_and_enough():
    prompts = [r[2] for r in NEW]
    assert len(prompts) == len(set(prompts)) and {r[0] for r in NEW} == {AR}
    for s, t, p, o, a, d in NEW:
        assert len(o) == 4 == len(set(o)) and a in "ABCD" and -3 <= d <= 3, p
        assert spets.section("dtm", s, t), (t, p)
        assert botquiz.fits(p, o), p
    for x in spets.layout(AR, 30):                       # ketma-ket 3 ta test takrorsiz chiqadi
        assert sum(spets.section("dtm", AR, r[1]) == x["name"] for r in NEW) >= 3 * x["count"], x


def test_existing_site_gets_the_questions_once(client, main):
    with main.db() as c:
        n = lambda: c.execute("SELECT COUNT(*) FROM questions WHERE subject=?", (AR,)).fetchone()[0]
        assert n() == len(NEW)
        c.execute("DELETE FROM questions WHERE subject=?", (AR,))
        c.execute("DELETE FROM meta WHERE key='bank_arab_v1'")            # yangilanishdan oldingi sayt
        main.migrate_spets_bank(c)
        main.migrate_spets_bank(c)
        assert n() == len(NEW)


def test_lessons_and_levels(client, S, gapir):
    home = _study(client, S, AR)
    assert (home["code"], home["exam"], len(home["lessons"])) == ("ar", False, len(lessons.COURSES["ar"])) and home["purposes"]
    assert [v["name"] for v in home["levels"]] == ["A1", "A2", "B1", "B2", "C1", "C2"]
    assert all(len(set(v["topics"])) == 8 for v in home["levels"])
    assert client.get("/api/lessons/ar/1", headers=S).status_code == 200
    # Gapir «ar» kodini bilmaydi: fan nomi ketadi, daraja mavzu nomida; o‘quvchiga dars nomi o‘zgarmaydi
    r = client.post("/api/lessons/topic", json={"subject": AR, "topic": "Aeroportda", "level": "A1"}, headers=S)
    body = gapir[-1][1]
    assert (body["subject"], body["title"]) == (AR, "Aeroportda (A1 daraja)") and not {"lang", "level"} & set(body)
    assert client.get(f"/api/lessons/t/{r.json()['id']}", headers=S).json()["title"] == "Aeroportda"
    assert "/?lang=&" in client.get("/api/speaking/live", headers=S).json()["url"]


def test_dtm_and_dates_work_but_no_certificate_exam_is_offered(client, main, S):
    r = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": AR}, headers=S)
    assert r.status_code == 200, r.text
    with main.db() as c:
        f = exams.formats(c)
        assert AR not in exams.subject_mock_subjects(c)
    assert AR not in {x["value"] for k in ("daraja", "cefr") for x in f[k]["langs"]}
    assert sum(AR in row[1] for row in sanalar.JADVAL) == 3
    for body in ({"kind": "daraja", "subject": AR, "pair": "A1"}, {"kind": "subject", "subject": AR}):
        assert client.post("/api/attempts/start", json=body, headers=S).status_code in (400, 404, 409, 422), body
