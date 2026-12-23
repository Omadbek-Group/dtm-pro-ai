"""Markaz savollari alohida; DTM test turlari; natijalar reytingi va PDF / Excel / Word yuklash."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402

import exams  # noqa: E402


def two_centers(main):
    with main.db() as c:
        a = c.execute("INSERT INTO centers(name, city, created_at) VALUES('Markaz A','Toshkent','2026-01-01')").lastrowid
        b = c.execute("INSERT INTO centers(name, city, created_at) VALUES('Markaz B','Samarqand','2026-01-01')").lastrowid
        main._new_staff(c, "Kimyo A", "kimyo_a", "Parol-A-12345", "Kimyo", "", a)
        main._new_staff(c, "Kimyo B", "kimyo_b", "Parol-B-12345", "Kimyo", "", b)
    return a, b


def test_center_questions_stay_in_center(client, main):
    a, b = two_centers(main)
    TA = login(client, "kimyo_a", "Parol-A-12345")
    TB = login(client, "kimyo_b", "Parol-B-12345")
    q = {"subject": "Kimyo", "prompt": "Markaz A ning maxsus savoli?", "options": ["1", "2", "3", "4"], "answer": "A",
         "pool": "cert"}
    qid = client.post("/api/teacher/questions", json=q, headers=TA).json()["id"]
    seen_a = [x["id"] for x in client.get("/api/teacher/questions?subject=Kimyo", headers=TA).json()["questions"]]
    seen_b = [x["id"] for x in client.get("/api/teacher/questions?subject=Kimyo", headers=TB).json()["questions"]]
    assert qid in seen_a and qid not in seen_b
    # B markaz o‘qituvchisi A ning savolini o‘zgartira olmaydi
    assert client.put(f"/api/teacher/questions/{qid}/pool", json={"pool": "dtm"}, headers=TB).status_code in (403, 404)
    with main.db() as c:
        with exams.center_scope(None):
            shared = exams.subject_counts(c, "cert")["Kimyo"]
        with exams.center_scope(a):
            in_a = exams.subject_counts(c, "cert")["Kimyo"]
            ids_a = set(exams._sample(c, "Kimyo", 500, set(), None, "cert"))
        with exams.center_scope(b):
            in_b = exams.subject_counts(c, "cert")["Kimyo"]
            ids_b = set(exams._sample(c, "Kimyo", 500, set(), None, "cert"))
    assert in_a == shared + 1 and in_b == shared
    assert qid in ids_a and qid not in ids_b


def test_dtm_modes(client, S):
    m = client.post("/api/attempts/start", json={"kind": "dtm", "part": "majburiy"}, headers=S).json()
    assert [len(b["questions"]) for b in m["blocks"]] == [10, 10, 10]
    assert m["title"] == "DTM · Majburiy fanlar"
    f = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": "Fizika"}, headers=S).json()
    assert [(b["name"], len(b["questions"])) for b in f["blocks"]] == [("Fizika", 30)]
    # shu turdagi tugallanmagan urinish qayta ochiladi
    again = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": "Fizika"}, headers=S).json()
    assert again["id"] == f["id"]
    bad = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": "Astronomiya"}, headers=S)
    assert bad.status_code == 400
    fm = client.get("/api/formats", headers=S).json()["dtm"]
    assert [p["value"] for p in fm["parts"]] == ["full", "majburiy", "fan", "ikki"]
    assert any(x["value"] == "Fizika" for x in fm["single_subjects"])


def test_ranking_and_exports(client, S, T):
    att = client.post("/api/attempts/start", json={"kind": "dtm", "part": "majburiy"}, headers=S).json()
    assert client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {}, "leaves": 0}, headers=S).status_code == 200
    rows = client.get("/api/teacher/results?sort=rank", headers=T).json()
    assert rows and [r["rank"] for r in rows] == list(range(1, len(rows) + 1))
    assert [r["percent"] for r in rows] == sorted((r["percent"] for r in rows), reverse=True)
    for fmt, magic in (("pdf", b"%PDF"), ("xlsx", b"PK"), ("docx", b"PK")):
        r = client.get(f"/api/teacher/results/export?fmt={fmt}", headers=T)
        assert r.status_code == 200 and r.content.startswith(magic), fmt
    assert client.get("/api/teacher/results/export?fmt=exe", headers=T).status_code == 422
    assert client.get("/api/teacher/results/export?fmt=pdf", headers=S).status_code == 403


def test_scheduled_dtm_mock_types(client, T):
    base = {"starts_at": "2030-01-01T09:00", "ends_at": "2030-01-01T12:00", "results_at": "2030-01-02T18:00", "price": 0}
    m1 = client.post("/api/teacher/mocks", json={**base, "title": "Majburiy fanlar mocki", "kind": "dtm", "part": "majburiy"},
                     headers=T)
    assert m1.status_code == 200, m1.text
    assert m1.json()["part"] == "majburiy" and m1.json()["duration"] == 60 and m1.json()["pair"] is None
    m2 = client.post("/api/teacher/mocks", json={**base, "title": "Fizika DTM mocki", "kind": "dtm", "part": "fan",
                                                 "subject": "Fizika"}, headers=T)
    assert m2.status_code == 200 and m2.json()["subject"] == "Fizika" and m2.json()["subjects"] == ["Fizika"]
    bad = client.post("/api/teacher/mocks", json={**base, "title": "Xato mock", "kind": "dtm", "part": "fan",
                                                  "subject": "Astronomiya"}, headers=T)
    assert bad.status_code == 422
