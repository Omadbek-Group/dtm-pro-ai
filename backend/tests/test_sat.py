"""SAT: savollar banki, ikki modulli tuzilish, 400–1600 ball, yoziladigan javoblar, DTM bilan aralashmasligi."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402

import bank_sat  # noqa: E402
import exams  # noqa: E402
import spets  # noqa: E402


def start(client, h, **body):
    r = client.post("/api/attempts/start", json={"kind": "sat", **body}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def right(main, a):
    """Shu urinishdagi hamma savolning to‘g‘ri javobi, o‘quvchi ko‘rgan harfda."""
    with main.db() as c:
        perm = json.loads(c.execute("SELECT variant FROM attempts WHERE id=?", (a["id"],)).fetchone()[0])["perm"]
        key = {r["id"]: r for r in c.execute("SELECT id, answer, qtype FROM questions WHERE pool='sat'")}
    ids = [q["id"] for b in a["blocks"] for q in b["questions"]]
    return {str(i): key[i]["answer"].split("|")[0] if key[i]["qtype"] == "text" else exams.to_display(key[i]["answer"], perm.get(str(i))) for i in ids}


def submit(client, h, a, answers):
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": answers}, headers=h)
    assert r.status_code == 200, r.text
    return client.get(f"/api/attempts/{a['id']}", headers=h).json()


def test_bank_holds_two_full_tests():
    for part, (_, subject, n, _) in exams.SAT.items():
        items = bank_sat.BY_SUBJECT[subject]
        assert len({p for _, p, _, _ in items}) == len(items)
        for topic, prompt, x, d in items:
            assert spets.section("sat", subject, topic), topic
            assert -3 <= d <= 3 and len(prompt) < 2000
            if isinstance(x, str):
                assert part == "math" and all(exams.number(v) is not None for v in x.split("|")), prompt
            else:
                assert len(x) == 4 == len(set(x)), prompt
        for name, share, _ in spets.PROFILES["sat", subject]:
            assert sum(spets.section("sat", subject, t) == name for t, *_ in items) >= 2 * share, name


@pytest.mark.parametrize("typed,ok", [("3/4", True), ("0.75", True), (".75", True), ("0,75", True), (" 6/8 ", True), ("75", False),
                                      ("−3/4", False), ("", False), (None, False), ("3/0", False), ("1e9", False), ("abc", False)])
def test_typed_number(typed, ok):
    assert exams.number_ok(typed, "3/4") is ok
    assert exams.number_ok("−4", "-4") and exams.number_ok("5.", "5") and not exams.number_ok(".5", "5")


def test_full_exam_structure_and_score(client, main, S):
    f = client.get("/api/formats", headers=S).json()["sat"]
    assert f["available"] and f["duration"] == 134 and [p["questions"] for p in f["parts"]] == [54, 44]
    a = start(client, S)
    assert [(b["section"], len(b["questions"])) for b in a["blocks"]] == [("verbal", 27), ("verbal", 27), ("math", 22), ("math", 22)]
    assert start(client, S)["id"] == a["id"]                               # tugallanmagan urinish davom etadi
    assert all("answer" not in q for b in a["blocks"] for q in b["questions"])
    first = {q["id"] for b in a["blocks"] for q in b["questions"]}
    r = submit(client, S, a, right(main, a))
    assert (r["score"], r["max_score"], r["percent"], r["correct"]) == (1600, 1600, 100, 98) and not r["level"]
    assert [(b["name"], b["score"], b["max"]) for b in r["breakdown"]] == [("Reading and Writing", 800, 800), ("Math", 800, 800)]
    assert r["sources"] == [spets.SOURCES["sat"]] and "College Board" in r["blocks"][0]["questions"][0]["origin"]
    # ikkinchi urinishda boshqa savollar, bo‘sh ish — eng past ball
    b = start(client, S)
    assert not first & {q["id"] for x in b["blocks"] for q in x["questions"]}
    r = submit(client, S, b, {})
    assert (r["score"], r["percent"]) == (400, 0)


@pytest.mark.parametrize("source", [None, "DTM PRO: SAT savollari"])
def test_domain_shares(client, main, source):
    with main.db() as c:
        blocks = exams.build_blocks(c, "sat", None, None, source=source)
        for part, (_, subject, _, _) in exams.SAT.items():
            topics = [c.execute("SELECT topic FROM questions WHERE id=?", (q,)).fetchone()[0]
                      for b in blocks if b["section"] == part for q in b["question_ids"]]
            for name, share, _ in spets.PROFILES["sat", subject]:
                assert sum(spets.section("sat", subject, t) == name for t in topics) == share, name


def test_one_section(client, main, S):
    a = start(client, S, part="math")
    assert a["title"] == "SAT · Math" and {b["subject"] for b in a["blocks"]} == {"Matematika"}
    r = submit(client, S, a, dict(list(right(main, a).items())[:22]))
    assert (r["score"], r["max_score"]) == (500, 800) and r["percent"] == 50
    assert client.post("/api/attempts/start", json={"kind": "sat", "part": "listening"}, headers=S).status_code == 422


def test_sat_questions_stay_out_of_other_exams(client, main):
    with main.db() as c:
        sat = {r[0] for r in c.execute("SELECT id FROM questions WHERE pool='sat'")}
        assert len(sat) == 196
        main.migrate_sat_bank(c)                                            # ikkinchi marta qo‘shilmaydi
        assert c.execute("SELECT COUNT(*) FROM questions WHERE pool='sat'").fetchone()[0] == 196
        for body in (("dtm", None, "Ingliz tili", None, "fan"), ("dtm", None, "Matematika", None, "fan"), ("subject", None, "Matematika")):
            assert not sat & {q for b in exams.build_blocks(c, *body) for q in b["question_ids"]}


def test_sat_mock_belongs_to_admin(client, main, S, T):
    body = {"title": "SAT sinov", "kind": "sat", "starts_at": "2020-01-01T09:00", "ends_at": "2099-01-01T09:00", "results_at": "2099-01-02T09:00"}
    m = client.post("/api/teacher/mocks", json=body, headers=T)
    assert m.status_code == 200, m.text
    assert m.json()["kind_label"] == "SAT" and m.json()["subjects"] == ["Ingliz tili", "Matematika"] and m.json()["duration"] == 134
    assert not main.can_manage_mock({"is_admin": False, "subject": "Matematika"}, "sat", None)
    client.post(f"/api/mocks/{m.json()['id']}/register", headers=S)
    a = start(client, S, mock_id=m.json()["id"])
    r = submit(client, S, a, right(main, a))
    assert r["hidden"] and r["estimate"] is None                            # e’longacha 75 ballik baho chiqmaydi
    live = client.get("/api/teacher/live", headers=T).json()["recent"]
    assert next(x for x in live if x["id"] == a["id"])["rasch"] is None
    row = client.get(f"/api/mocks/{m.json()['id']}/ranking", headers=T).json()["rows"][0]
    assert row["score"] == 1600


def test_teacher_adds_sat_question(client, T):
    q = {"subject": "Matematika", "topic": "Circles", "prompt": "SAT: 2 + 2 = ?", "options": ["4", "5", "6", "7"], "answer": "A", "pool": "sat"}
    qid = client.post("/api/teacher/questions", json=q, headers=T).json()["id"]
    rows = client.get("/api/teacher/questions?subject=Matematika&pool=sat", headers=T).json()["questions"]
    assert qid in {r["id"] for r in rows} and {r["pool"] for r in rows} == {"sat"}
