"""Koreys tili: savollar, darslar, TOPIK imtihoni; Multilevel va gapirish imtihoni taklif qilinmaydi."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_lessons import _study, gapir  # noqa: F401,E402

import bank_dtm  # noqa: E402
import exams  # noqa: E402
import lessons  # noqa: E402
import spets  # noqa: E402

KO = "Koreys tili"
NEW = bank_dtm.rows(bank_dtm.KOREYS_BY_SUBJECT)


def test_questions_are_valid_and_enough():
    prompts = [r[2] for r in NEW]
    assert len(prompts) == len(set(prompts)) and {r[0] for r in NEW} == {KO}
    for s, t, p, o, a, d in NEW:
        assert len(o) == 4 == len(set(o)) and a in "ABCD" and -3 <= d <= 3, p
        assert spets.section("dtm", s, t), (t, p)
    for x in spets.layout(KO, 30):                       # ketma-ket 3 ta test takrorsiz chiqadi
        assert sum(spets.section("dtm", KO, r[1]) == x["name"] for r in NEW) >= 3 * x["count"], x


def test_existing_site_gets_the_questions_once(client, main):
    with main.db() as c:
        n = lambda s: c.execute("SELECT COUNT(*) FROM questions WHERE subject=? AND passage_id IS NULL", (s,)).fetchone()[0]
        assert n(KO) == len(NEW)
        assert {r[0] for r in c.execute("SELECT DISTINCT pool FROM questions WHERE subject=? AND passage_id IS NULL", (KO,))} == {"dtm"}
        c.execute("DELETE FROM questions WHERE subject IN (?, 'Rus tili')", (KO,))
        c.execute("DELETE FROM meta WHERE key='bank_koreys_v1'")          # yangilanishdan oldingi sayt
        main.migrate_spets_bank(c)
        main.migrate_spets_bank(c)
        assert n(KO) == len(NEW) and n("Rus tili") == 0                   # eski to‘plam qayta qo‘shilmaydi


def test_lessons_and_topik_levels(client, S, gapir):
    home = _study(client, S, KO)
    assert (home["code"], home["talk"], home["exam"]) == ("ko", True, False)
    assert len(home["lessons"]) == len(lessons.COURSES["ko"]) > 0 and home["purposes"]
    assert [v["name"] for v in home["levels"]] == [f"TOPIK {i}" for i in range(1, 7)]
    assert all(len(set(v["topics"])) == 8 for v in home["levels"])
    assert client.get("/api/lessons/ko/1", headers=S).status_code == 200
    client.post("/api/lessons/topic", json={"subject": KO, "topic": "Aeroportda", "level": "A1"}, headers=S)
    assert (gapir[-1][1]["lang"], gapir[-1][1]["level"]) == ("ko", "A1")
    assert "/?lang=ko&" in client.get("/api/speaking/live", headers=S).json()["url"]


def test_dtm_and_topik_are_offered(client, main, S):
    r = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": KO}, headers=S)
    assert r.status_code == 200, r.text
    assert ("Xorijiy til va adabiyoti, tarjimonlik", KO, "Ona tili") in exams.DIRECTIONS
    with main.db() as c:
        f = exams.formats(c)
        assert KO not in exams.subject_mock_subjects(c)
    assert KO in {x["value"] for x in f["dtm"]["single_subjects"]}
    ko = next(x for x in f["daraja"]["langs"] if x["value"] == KO)
    assert [(lv["name"], lv["minutes"], [m["questions"] for m in lv["modules"]]) for lv in ko["levels"]] == [("TOPIK I", 100, [30, 40]), ("TOPIK II", 180, [50, 50, 0])]
    assert KO not in {x["value"] for x in f["cefr"]["langs"]}
    assert KO not in {x["value"] for x in f["subject"]["subjects"]}
    for body in ({"kind": "daraja", "subject": KO, "pair": "A1"}, {"kind": "subject", "subject": KO}, {"kind": "cefr", "subject": KO}):
        assert client.post("/api/attempts/start", json=body, headers=S).status_code in (400, 404, 409, 422), body
    r = client.post("/api/attempts/start", json={"kind": "cefr", "subject": KO}, headers=S)
    assert "TOPIK" in r.json()["detail"]
    assert client.post("/api/speaking/start", json={"lang": "ko"}, headers=S).status_code == 422
