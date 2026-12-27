"""Olimpiada: uch bosqich, medal, oylik reyting; mantiq va IT savollari DTM va sertifikatga tushmaydi, botdagi quizda bor."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import bank_olimp  # noqa: E402
import botquiz  # noqa: E402
import exams  # noqa: E402


def start(client, h, subject="Fizika"):
    r = client.post("/api/attempts/start", json={"kind": "olimp", "subject": subject}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def submit(client, main, h, a, wrong=0):
    """Hamma savolga to‘g‘ri javob beradi, oxirgi wrong tasidan tashqari."""
    with main.db() as c:
        row = c.execute("SELECT blocks, variant FROM attempts WHERE id=?", (a["id"],)).fetchone()
        ids, perm = json.loads(row["blocks"])[0]["question_ids"], json.loads(row["variant"])["perm"]
        key = dict(c.execute(f"SELECT id, answer FROM questions WHERE id IN ({','.join(map(str, ids))})").fetchall())
    good = ids[:len(ids) - wrong]
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {str(q): exams.to_display(key[q], perm.get(str(q))) for q in good}}, headers=h)
    assert r.status_code == 200, r.text
    return client.get(f"/api/attempts/{a['id']}", headers=h).json()


def test_bank_is_sound():
    rows = bank_olimp.rows()
    assert len({(s, p) for s, _, p, *_ in rows}) == len(rows)
    for _, _, prompt, options, *_ in rows:
        assert len(options) == len({o.lower() for o in options}) == 4, prompt
        assert botquiz.fits(prompt, options), prompt
    assert set(bank_olimp.BY_SUBJECT) == set(exams.OLIMP)
    for stages in bank_olimp.BY_SUBJECT.values():
        assert all(len(bank) >= n for bank, (_, n, _) in zip(stages, exams.OLIMP_STAGES))


@pytest.mark.parametrize("subject", exams.OLIMP)
def test_three_stages_hundred_points(client, main, subject):
    with main.db() as c, exams.center_scope(None):
        b, = exams.build_blocks(c, "olimp", None, subject)
        balls = [b["balls"][str(q)] for q in b["question_ids"]]
        assert balls == [3] * 6 + [5] * 8 + [7] * 6 and sum(balls) == 100
        level = dict(c.execute(f"SELECT id, difficulty FROM questions WHERE id IN ({','.join(map(str, b['question_ids']))})").fetchall())
        assert [level[q] for q in b["question_ids"]] == [0.0] * 6 + [1.0] * 8 + [2.0] * 6


def test_not_in_other_exams(client, main, S):
    with main.db() as c, exams.center_scope(None):
        assert not c.execute(f"SELECT 1 FROM questions WHERE pool IN ('olimp','mashq') AND ({exams.pool_sql('dtm')} OR {exams.pool_sql('cert')})").fetchone()
        assert not c.execute(f"SELECT 1 FROM questions WHERE pool='olimp' AND {exams.pool_sql(None)}").fetchone()
        quiz = botquiz.pool(c)
    f = client.get("/api/formats", headers=S).json()
    named = {x["value"] for x in f["dtm"]["single_subjects"] + f["subject"]["subjects"]}
    assert not named & set(bank_olimp.GENERAL) and f["olimp"]["max_score"] == 100
    assert {*bank_olimp.GENERAL, "Olimpiada: Matematika", "Olimpiada: Biologiya"} <= set(quiz)
    assert botquiz.seconds("Olimpiada: Kimyo") == 120 and botquiz.seconds("Kimyo") == 60
    assert client.post("/api/attempts/start", json={"kind": "olimp", "subject": "Tarix"}, headers=S).status_code == 400
    assert client.post("/api/attempts/start", json={"kind": "olimp"}, headers=S).status_code == 400


def test_medal_and_month_ranking(client, main, S):
    a = start(client, S)
    assert a["title"] == "Olimpiada · Fizika" and a["blocks"][0]["questions"][-1]["ball"] == 7
    r = submit(client, main, S, a, wrong=2)
    assert (r["score"], r["max_score"], r["level"]) == (86, 100, "Oltin")
    submit(client, main, S, start(client, S))            # ikkinchi urinish 100 ball, lekin reytingga birinchisi kiradi
    board = client.get("/api/olimp/ranking", params={"subject": "Fizika"}, headers=S).json()
    me, = [x for x in board["rows"] if x["me"]]
    assert me["score"] == 86 and me["level"] == "Oltin"
    client.post("/api/auth/register", json={"username": "olimp_begona", "password": "Sinov-2026x", "name": "Begona Bola"})
    other = client.get("/api/olimp/ranking", params={"subject": "Fizika"}, headers=login(client, "olimp_begona", "Sinov-2026x")).json()
    assert [x["name"] for x in other["rows"]] == ["Boshqa ishtirokchi"]
    assert client.get("/api/olimp/ranking", params={"subject": "Fizika"}).status_code == 401
    assert [exams.olimp_medal(p) for p in (49.9, 50, 70, 85)] == ["Ishtirokchi", "Bronza", "Kumush", "Oltin"]
