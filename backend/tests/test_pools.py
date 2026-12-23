"""DTM va Milliy sertifikat savollari alohida: har bir imtihon faqat o‘z savollaridan tuziladi."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402

import bank_dtm  # noqa: E402
import exams  # noqa: E402
import sertifikat  # noqa: E402


def pools_of(main, ids):
    with main.db() as c:
        return {r[0] for r in c.execute(
            f"SELECT IFNULL(pool,'') FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids)}


def test_bank_is_valid():
    rows = bank_dtm.rows()
    assert len(rows) >= 280
    seen = set()
    for s, _t, p, o, a, _d in rows:
        assert len(o) == 4 and len(set(o)) == 4, p
        assert a in "ABCD" and (s, p) not in seen
        seen.add((s, p))


def test_every_direction_builds_full_dtm_from_dtm_pool(client, main):
    with main.db() as c:
        for _, a, b in exams.DIRECTIONS:
            blocks = exams.build_blocks(c, "dtm", f"{a}|{b}", None)
            assert [len(x["question_ids"]) for x in blocks] == [10, 10, 10, 30, 30], (a, b)
            ids = [i for x in blocks for i in x["question_ids"]]
            assert len(set(ids)) == 90
            assert pools_of(main, ids) <= {"dtm", ""}


def test_cert_bank_is_valid_and_separate():
    cert = bank_dtm.cert_rows()
    assert len(cert) >= 220
    keys = [(s, p) for s, _t, p, *_ in cert]
    assert len(keys) == len(set(keys))
    assert not set(keys) & {(s, p) for s, _t, p, *_ in bank_dtm.rows()}
    for s, _t, p, o, a, _d in cert:
        assert len(o) == 4 and len(set(o)) == 4 and a in "ABCD", p


def test_subject_mock_uses_certificate_pool(client, main):
    with main.db() as c:
        subjects = exams.subject_mock_subjects(c)
        assert {"Kimyo", "Biologiya", "Matematika", "Fizika", "Tarix", "Ona tili"} <= set(subjects)
        for s in subjects:
            blocks = exams.build_blocks(c, "subject", None, s)
            ids = [q for b in blocks for q in b["question_ids"]]
            assert len(blocks[0]["question_ids"]) == (sertifikat.FANLAR[s][1][0][2] if s in sertifikat.FANLAR else exams.SUBJECT_MOCK_COUNT)
            assert pools_of(main, ids) <= {"cert", ""}


def test_old_easy_questions_archived_and_hidden(client, main, T):
    with main.db() as c:
        n = c.execute("SELECT COUNT(*) FROM questions WHERE pool='archive' AND prompt='12 × 8 nechaga teng?'").fetchone()[0]
    assert n == 1
    r = client.get("/api/teacher/questions?subject=Matematika", headers=T).json()
    assert all(q["pool"] != "archive" for q in r["questions"])
    assert r["pools"]["Matematika"]["archive"] >= 10 and r["pools"]["Matematika"]["dtm"] >= 40
    arch = client.get("/api/teacher/questions?subject=Matematika&pool=archive", headers=T).json()["questions"]
    assert arch and all(q["pool"] == "archive" for q in arch)


def test_teacher_sets_pool_on_add_import_and_change(client, main, T):
    q = {"subject": "Fizika", "topic": "Optika", "prompt": "Sinov savoli: linza?", "options": ["a", "b", "c", "d"],
         "answer": "B", "pool": "cert"}
    qid = client.post("/api/teacher/questions", json=q, headers=T).json()["id"]
    got = client.get("/api/teacher/questions?subject=Fizika&pool=cert", headers=T).json()["questions"]
    assert qid in [x["id"] for x in got] and all(x["pool"] == "cert" for x in got)
    r = client.put(f"/api/teacher/questions/{qid}/pool", json={"pool": "dtm"}, headers=T)
    assert r.status_code == 200 and r.json()["pool"] == "dtm"
    assert client.put(f"/api/teacher/questions/{qid}/pool", json={"pool": "xyz"}, headers=T).status_code == 422
    b = client.post("/api/teacher/questions/bulk", json={
        "subject": "Fizika", "source": "Sertifikat to‘plami", "pool": "cert",
        "questions": [{"prompt": f"Bulk {i}?", "options": ["1", "2", "3", "4"], "answer": "A"} for i in range(3)]},
        headers=T)
    assert b.status_code == 200
    with main.db() as c:
        pools = [r[0] for r in c.execute("SELECT pool FROM questions WHERE source='Sertifikat to‘plami'")]
    assert pools == ["cert"] * 3


def test_migration_runs_once_on_existing_db(client, main):
    with main.db() as c:
        before = c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        main.migrate_bank(c)
        assert c.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == before
        opts = json.loads(c.execute("SELECT options FROM questions WHERE source=? LIMIT 1", (bank_dtm.SOURCE,)).fetchone()[0])
        assert len(opts) == 4
