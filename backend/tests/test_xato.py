"""Xatolar ustida ishlash va ketma-ket mashq kunlari."""
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import xato  # noqa: E402


def exam(c, uid, at, detail, mock_id=None, kind="subject"):
    return c.execute("INSERT INTO attempts(user_id,kind,subject,title,blocks,answers,started_at,deadline,submitted_at,status,percent,mock_id,detail) "
                     "VALUES(?,?,'Kimyo','t','[]','{\"1\":\"A\"}',?,?,?,'submitted',10,?,?)", (uid, kind, at, at, at, mock_id, json.dumps(detail))).lastrowid


def test_mistakes(client, main):
    r = client.post("/api/auth/register", json={"name": "Xato Sinov", "username": "xato_sinov", "password": "Sinov-2026x"})
    assert r.status_code == 200, r.text
    H = {"Authorization": "Bearer " + r.json()["token"]}
    uid = client.get("/api/auth/me", headers=H).json()["id"]
    assert client.get("/api/me/mistakes", headers=H).json() == {"kinds": [], "subjects": [], "left": 0, "question": None}
    assert client.get("/api/me/mistakes").status_code == 401
    with main.db() as c:
        ids = [c.execute("INSERT INTO questions(subject,prompt,options,answer,topic) VALUES(?,?,'[\"bir\",\"ikki\"]','B','Mavzu')", (s, f"Xato savol {n}")).lastrowid
               for n, s in enumerate(["Kimyo", "Kimyo", "Tarix", "Kimyo", "Kimyo", "Kimyo"])]
        a, b, t, blank, fixed, secret = ids
        begona = c.execute("INSERT INTO questions(subject,prompt,options,answer,center_id) VALUES('Kimyo','begona','[\"1\",\"2\"]','B',1)").lastrowid
        bad = {"chosen": "A", "correct": "B", "is_correct": False}
        mock = c.execute("INSERT INTO mocks(title,kind,starts_at,ends_at,results_at) VALUES('m','subject','2026-01-01T00:00:00','2026-01-01T01:00:00','2099-01-01T00:00:00')").lastrowid
        exam(c, uid, "2026-01-01T10:00:00", {a: bad, t: bad, fixed: bad, begona: bad, blank: {**bad, "chosen": None}}, kind="dtm")
        exam(c, uid, "2026-01-02T10:00:00", {b: bad, fixed: {**bad, "is_correct": True}})     # keyingi imtihonda to‘g‘ri topgan
        exam(c, uid, "2026-01-03T10:00:00", {secret: bad}, mock)                               # natijasi hali e’lon qilinmagan

    d = client.get("/api/me/mistakes", headers=H).json()
    assert d["left"] == 3 and {s["subject"]: s["count"] for s in d["subjects"]} == {"Kimyo": 2, "Tarix": 1}
    assert d["question"]["id"] == b and "answer" not in d["question"]                          # yangi xato oldin, javobsiz
    assert d["kinds"] == [{"kind": "subject", "count": 1}, {"kind": "dtm", "count": 2}]          # har bir imtihon xatosi alohida
    one = client.get("/api/me/mistakes?kind=dtm", headers=H).json()
    assert one["left"] == 2 and {s["subject"] for s in one["subjects"]} == {"Kimyo", "Tarix"} and one["question"]["id"] in (a, t) and one["kinds"] == d["kinds"]
    assert client.get("/api/me/mistakes?kind=sat", headers=H).json()["question"] is None
    seen = [b]
    for _ in range(3):                                                                         # «Boshqa savol» hammasini aylanib chiqadi
        seen.append(client.get(f"/api/me/mistakes?skip={seen[-1]}", headers=H).json()["question"]["id"])
    assert set(seen[:3]) == {a, b, t} and seen[3] == b
    for q in (blank, fixed, secret, begona):
        assert client.post(f"/api/me/mistakes/{q}", json={"answer": "B"}, headers=H).status_code == 404

    before = client.get("/api/me/summary", headers=H).json()
    assert client.post(f"/api/me/mistakes/{b}", json={"answer": "A"}, headers=H).json() == {"ok": False, "answer": "B"}
    assert client.get("/api/me/mistakes?subject=Kimyo", headers=H).json()["question"]["id"] == a   # yana xato: navbat oxiriga
    assert client.post(f"/api/me/mistakes/{b}", json={"answer": "B"}, headers=H).json()["ok"] is True
    assert client.post(f"/api/me/mistakes/{b}", json={"answer": "B"}, headers=H).status_code == 404
    after = client.get("/api/me/summary", headers=H).json()
    assert (after["attempts"], after["average"]) == (before["attempts"], before["average"]) and after["streak"] == {"days": 1, "today": True}
    with main.db() as c:                                                                       # yangi imtihonda yana xato qilsa, qaytib chiqadi
        exam(c, uid, "2099-01-01T10:00:00", {b: bad})
    assert client.get("/api/me/mistakes", headers=H).json()["left"] == 3

    with main.db() as c:
        assert xato.streak(c, uid, date(2026, 1, 3)) == {"days": 3, "today": True}
        assert xato.streak(c, uid, date(2026, 1, 4)) == {"days": 3, "today": False}            # bugun hali tugamagan
        assert xato.streak(c, uid, date(2026, 1, 5)) == {"days": 0, "today": False}
        c.execute("DELETE FROM users WHERE id=?", (uid,))
        c.execute("DELETE FROM mocks WHERE id=?", (mock,))
        c.execute(f"DELETE FROM questions WHERE id IN ({','.join('?' * 7)})", [*ids, begona])


def test_text_answers():
    q = {"qtype": "text", "subject": "Kimyo", "answer": "suv|H2O"}
    assert xato.check(q, "Suv") and not xato.check(q, "tuz")
    assert xato.check({**q, "subject": "Matematika", "answer": "0.5"}, "1/2") and xato.check({"qtype": None, "subject": "Kimyo", "answer": "B"}, "B")
