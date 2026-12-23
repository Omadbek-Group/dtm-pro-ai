import importlib
import os
import sqlite3
import sys
from datetime import timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def main(tmp_path, monkeypatch):
    m = importlib.import_module("main")
    monkeypatch.setattr(m, "DB", str(tmp_path / "t.db"))
    monkeypatch.setitem(m.PAY_DEFAULTS, "practice_paid", False)   # to‘lov oqimi test_wallet.py’da alohida
    return m


@pytest.fixture()
def client(main):
    with TestClient(main.app) as c:
        yield c


def login(c, username, password):
    r = c.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture()
def S(client):
    return login(client, "student", "student123")


@pytest.fixture()
def T(client):
    return login(client, "teacher", "teacher123")


def answer_key(main, att=None):
    """To‘g‘ri javoblar. att berilsa — o‘quvchi ko‘rgan (aralashtirilgan) variant harflarida."""
    import json as _json
    with sqlite3.connect(main.DB) as c:
        rows = {str(k): (_json.loads(o), a, t) for k, o, a, t in
                c.execute("SELECT id, options, answer, IFNULL(qtype,'mcq') FROM questions")}
    if att is None:
        return {k: a for k, (_, a, _t) in rows.items()}
    out = {}
    for b in att["blocks"]:
        for q in b["questions"]:
            opts, a, t = rows[str(q["id"])]
            out[str(q["id"])] = a.split("|")[0] if t == "text" else chr(65 + q["options"].index(opts[ord(a) - 65]))
    return out


def all_qids(att):
    return [q["id"] for b in att["blocks"] for q in b["questions"]]


# ─── auth ───
def test_login_and_bad_password(client):
    assert client.post("/api/auth/login", json={"username": "student", "password": "x"}).status_code == 401
    h = login(client, "Student", "student123")  # login katta-kichik harfga sezgir emas
    assert client.get("/api/auth/me", headers=h).json()["role"] == "student"


def test_passwords_are_hashed(client, main):
    with sqlite3.connect(main.DB) as c:
        pw = c.execute("SELECT password_hash FROM users WHERE username='student'").fetchone()[0]
    assert "student123" not in pw and pw.startswith("pbkdf2$")


def test_register_and_duplicate(client):
    body = {"name": "Ali Valiyev", "username": "ali_01", "password": "secret123", "group_name": "11-B"}
    r = client.post("/api/auth/register", json=body)
    assert r.status_code == 200 and r.json()["user"]["role"] == "student"
    assert client.post("/api/auth/register", json=body).status_code == 409
    assert client.post("/api/auth/register", json={**body, "username": "ali boy"}).status_code == 422


def test_requires_token(client):
    assert client.get("/api/me/attempts").status_code == 401
    assert client.get("/api/me/attempts", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_roles(client, S, T):
    assert client.get("/api/teacher/results", headers=S).status_code == 403
    assert client.post("/api/attempts/start", json={"kind": "cefr"}, headers=T).status_code == 403


# ─── public ───
def test_public_overview(client):
    d = client.get("/api/public/overview").json()
    assert len(d["plans"]) == 4 and d["mocks"] == []      # namuna mocklar markazniki, mehmonga ko‘rinmaydi
    pairs = {p["value"]: p["available"] for p in d["formats"]["dtm"]["pairs"]}
    assert pairs["Kimyo|Biologiya"] is True and pairs["Matematika|Fizika"] is True  # DTM bankida Fizika ham bor


# ─── DTM mock ───
def test_dtm_practice_full_score(client, main, S):
    att = client.post("/api/attempts/start", json={"kind": "dtm", "pair": "Kimyo|Biologiya"}, headers=S).json()
    assert att["status"] == "in_progress"
    names = [b["name"] for b in att["blocks"]]
    assert names[0] == "Ona tili" and "Kimyo" in names[3] and "Biologiya" in names[4]
    counts = [len(b["questions"]) for b in att["blocks"]]
    assert counts == [10, 10, 10, 30, 30]
    ids = all_qids(att)
    assert len(ids) == len(set(ids)) == 90
    assert all("answer" not in q for b in att["blocks"] for q in b["questions"])
    key = answer_key(main, att)
    r = client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {str(i): key[str(i)] for i in ids}}, headers=S).json()
    assert r["score"] == 189.0 and r["max_score"] == 189.0 and r["percent"] == 100.0
    assert [b["score"] for b in r["breakdown"]] == [11.0, 11.0, 11.0, 93.0, 63.0]


def test_dtm_resume_and_autosave(client, S):
    a1 = client.post("/api/attempts/start", json={"kind": "dtm", "pair": "Biologiya|Kimyo"}, headers=S).json()
    qid = str(all_qids(a1)[0])
    assert client.put(f"/api/attempts/{a1['id']}/answers", json={"answers": {qid: "A"}}, headers=S).status_code == 200
    a2 = client.post("/api/attempts/start", json={"kind": "dtm", "pair": "Biologiya|Kimyo"}, headers=S).json()
    assert a2["id"] == a1["id"] and a2["answers"] == {qid: "A"}


def test_bad_pair(client, S):
    for bad in ("Kimyo|Kimyo", "Kimyo|Astronomiya", "Kimyo"):
        assert client.post("/api/attempts/start", json={"kind": "dtm", "pair": bad}, headers=S).status_code == 400
    # yo‘nalishlar ro‘yxatida bo‘lmagan, lekin savollari yetarli juftlik ham ishlaydi
    assert client.post("/api/attempts/start", json={"kind": "dtm", "pair": "Kimyo|Tarix"}, headers=S).status_code == 200
    pairs = client.get("/api/formats").json()["dtm"]["pairs"]
    med = next(p for p in pairs if p["value"] == "Biologiya|Kimyo")
    assert med["group"] == "direction" and any("Tibbiyot" in d for d in med["directions"]) and med["available"]
    assert any(p["value"] == "Kimyo|Tarix" and p["group"] == "other" for p in pairs)


def test_expired_attempt_is_auto_finalized(client, main, S, monkeypatch):
    att = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=S).json()
    qid = str(all_qids(att)[0])
    key = answer_key(main, att)
    client.put(f"/api/attempts/{att['id']}/answers", json={"answers": {qid: key[qid]}}, headers=S)
    real_now = main.now
    monkeypatch.setattr(main, "now", lambda: real_now() + timedelta(hours=3))
    r = client.get(f"/api/attempts/{att['id']}", headers=S).json()
    assert r["status"] == "submitted" and r["correct"] == 1
    # vaqt tugagach yuborilgan javoblar hisobga olinmaydi
    assert client.put(f"/api/attempts/{att['id']}/answers", json={"answers": {}}, headers=S).status_code == 409


# ─── CEFR + writing ───
def test_cefr_with_writing_graded_by_teacher(client, main, S, T):
    """Multilevel (ichki nomi cefr): Listening + Reading + Writing (1.1, 1.2, 2), ko‘nikmalar teng ulushda."""
    att = client.post("/api/attempts/start", json={"kind": "cefr"}, headers=S).json()
    assert att["title"] == "Multilevel · Ingliz tili"
    ids = all_qids(att)
    assert [b["name"] for b in att["blocks"]] == ["Listening", "Reading"]
    assert [t["key"] for t in att["writing_tasks"]] == ["t11", "t12", "t2"]
    assert [t["min_words"] for t in att["writing_tasks"]] == [50, 120, 180]
    key = answer_key(main, att)
    r = client.post(f"/api/attempts/{att['id']}/submit",
                    json={"answers": {str(i): key[str(i)] for i in ids[:len(ids) // 2]},
                          "writings": {"t11": "Hi Sam, the pool is closing. Let's go running together instead!",
                                       "t12": "My essay text is here.", "t2": "My essay text is here."}},
                    headers=S).json()
    assert r["level"] in {"B1 dan past", "B1", "B2", "C1"} and r["writing"]["status"] == "pending"
    assert r["writing"]["auto"]["score"] > 0                      # avtomatik taxmin bor
    secs = [b["correct"] / b["total"] * 100 for b in r["breakdown"] if b.get("total")]
    ws = [x for x in client.get("/api/writings", headers=T).json() if x["kind"] == "cefr"]
    assert len(ws) == 3
    for w in ws:
        assert client.post(f"/api/writings/{w['id']}/grade", json={"score": 100, "feedback": "Good"}, headers=T).status_code == 200
    r2 = client.get(f"/api/attempts/{att['id']}", headers=S).json()
    assert r2["percent"] == round((sum(secs) + 100) / (len(secs) + 1), 1)
    assert r2["writing"]["status"] == "checked"


def test_cefr_level_and_cert_grade(main):
    import exams
    assert exams.cefr_level(100) == "C1" and exams.cefr_level(70) == "B2" and exams.cefr_level(0) == "B1 dan past"
    assert exams.cefr_level(51) == "B1"          # 51 % → 38,25 / 75
    assert exams.cert_grade(100) == "A+" and exams.cert_grade(62) == "C" and exams.cert_grade(10) == "Sertifikatsiz"


# ─── scheduled mock: registration, payment, hidden results ───
def test_mock_flow_payment_and_results_date(client, main, S, T, monkeypatch):
    mocks = client.get("/api/mocks", headers=S).json()
    m = next(x for x in mocks if x["kind"] == "subject" and x["subject"] == "Biologiya")
    assert m["state"] == "open" and m["price"] > 0
    assert client.post("/api/attempts/start", json={"mock_id": m["id"]}, headers=S).status_code == 400
    assert client.post(f"/api/mocks/{m['id']}/register", headers=S).status_code == 200
    assert client.post("/api/attempts/start", json={"mock_id": m["id"]}, headers=S).status_code == 402
    reg = client.get(f"/api/teacher/mocks/{m['id']}/registrations", headers=T).json()[0]
    assert client.post(f"/api/teacher/registrations/{reg['id']}/paid", json={"paid": True}, headers=T).status_code == 200
    att = client.post("/api/attempts/start", json={"mock_id": m["id"]}, headers=S).json()
    assert att["title"] == m["title"]
    r = client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {}}, headers=S).json()
    assert r["hidden"] is True and r["results_at"] == m["results_at"]
    assert "score" not in client.get("/api/me/attempts", headers=S).json()[0]
    assert client.get(f"/api/mocks/{m['id']}/ranking", headers=S).status_code == 403
    # o‘qituvchi natijani darhol ko‘radi
    assert client.get(f"/api/attempts/{att['id']}", headers=T).json()["hidden"] is False
    assert len(client.get(f"/api/mocks/{m['id']}/ranking", headers=T).json()["rows"]) == 1
    # mock qayta topshirilmaydi
    assert client.post("/api/attempts/start", json={"mock_id": m["id"]}, headers=S).status_code == 400
    # natija e’lon qilingan kundan keyin o‘quvchi ham ko‘radi
    real_now = main.now
    monkeypatch.setattr(main, "now", lambda: real_now() + timedelta(days=12))
    assert client.get(f"/api/attempts/{att['id']}", headers=S).json()["hidden"] is False
    assert client.get(f"/api/mocks/{m['id']}/ranking", headers=S).status_code == 200


def test_teacher_creates_mock_and_validates_dates(client, T):
    body = {"title": "Yangi DTM", "kind": "dtm", "pair": "Kimyo|Biologiya", "starts_at": "2027-01-10T09:00",
            "ends_at": "2027-01-10T12:00", "results_at": "2027-01-12T18:00", "price": 60000}
    r = client.post("/api/teacher/mocks", json=body, headers=T)
    assert r.status_code == 200 and r.json()["state"] in {"upcoming", "open", "waiting_results", "results"}
    bad = {**body, "ends_at": "2027-01-09T12:00"}
    assert client.post("/api/teacher/mocks", json=bad, headers=T).status_code == 422


# ─── teacher dashboard ───
def test_teacher_results_csv_stats(client, main, S, T):
    att = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=S).json()
    client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {}}, headers=S)
    rows = client.get("/api/teacher/results?kind=subject", headers=T).json()
    assert len(rows) == 1 and rows[0]["student_name"] == "Demo O‘quvchi"
    csv_r = client.get("/api/teacher/results.csv", headers=T)
    assert csv_r.status_code == 200 and "Demo O‘quvchi" in csv_r.text
    st = client.get("/api/teacher/stats", headers=T).json()
    assert st["attempts"] == 1 and st["students"] == 1


def test_question_bank_crud(client, S, T):
    q = {"subject": "Fizika", "prompt": "Tezlik birligi?", "options": ["m/s", "kg", "N", "J"], "answer": "A"}
    assert client.post("/api/teacher/questions", json=q, headers=S).status_code == 403
    qid = client.post("/api/teacher/questions", json=q, headers=T).json()["id"]
    assert qid in [x["id"] for x in client.get("/api/teacher/questions?subject=Fizika", headers=T).json()["questions"]]
    assert client.post("/api/teacher/questions", json={**q, "answer": "F"}, headers=T).status_code == 422
    assert client.delete(f"/api/teacher/questions/{qid}", headers=T).status_code == 200


def test_plans_editable(client, T):
    plans = client.get("/api/public/overview").json()["plans"]
    p = plans[1]
    r = client.put(f"/api/teacher/plans/{p['id']}", json={"name": p["name"], "price": 55000, "period": p["period"],
                                                          "features": p["features"]}, headers=T)
    assert r.status_code == 200 and r.json()[1]["price"] == 55000


# ─── free writing ───
def test_writing_flow(client, S, T):
    w = client.post("/api/writings", json={"subject": "Tarix", "title": "Ish", "body": "Bu yetarlicha uzun matn."}, headers=S)
    assert w.status_code == 200
    wid = w.json()["id"]
    assert client.post(f"/api/writings/{wid}/grade", json={"score": 90}, headers=S).status_code == 403
    assert client.post(f"/api/writings/{wid}/grade", json={"score": 101}, headers=T).status_code == 422
    g = client.post(f"/api/writings/{wid}/grade", json={"score": 85, "feedback": "yaxshi"}, headers=T).json()
    assert g["status"] == "checked" and g["score"] == 85
    assert client.get("/api/writings", headers=S).json()[0]["score"] == 85


# ─── rasch ───
def test_rasch(client, main, S):
    assert client.get("/api/rasch/me", headers=S).json()["available"] is False
    att = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Biologiya"}, headers=S).json()
    ids = all_qids(att)
    key = answer_key(main, att)
    client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {str(i): key[str(i)] for i in ids[:20]}}, headers=S)
    r = client.get("/api/rasch/me", headers=S).json()
    assert r["available"] is True and r["method"] == "bank" and isinstance(r["theta"], float)
    assert 0 <= r["ball"] <= 75 and r["grade"]


def test_change_password(client, S):
    bad = client.post("/api/auth/password", json={"old_password": "x", "new_password": "YangiParol2026"}, headers=S)
    assert bad.status_code == 400
    short = client.post("/api/auth/password", json={"old_password": "student123", "new_password": "qisqa"}, headers=S)
    assert short.status_code == 422
    ok = client.post("/api/auth/password", json={"old_password": "student123", "new_password": "YangiParol2026"}, headers=S)
    assert ok.status_code == 200
    assert client.get("/api/auth/me", headers=S).status_code == 200  # joriy sessiya saqlanadi
    assert client.post("/api/auth/login", json={"username": "student", "password": "student123"}).status_code == 401
    login(client, "student", "YangiParol2026")


def test_demo_accounts_locked_and_admin_password(main, monkeypatch):
    monkeypatch.setenv("DEMO_ACCOUNTS", "0")
    monkeypatch.setenv("ADMIN_PASSWORD", "Maxfiy-Admin-77")
    with TestClient(main.app) as c:
        assert c.get("/api/public/overview").json()["demo"] is False
        assert c.post("/api/auth/login", json={"username": "student", "password": "student123"}).status_code == 401
        assert c.post("/api/auth/login", json={"username": "teacher", "password": "teacher123"}).status_code == 401
        h = login(c, "teacher", "Maxfiy-Admin-77")
        assert c.get("/api/teacher/stats", headers=h).status_code == 200
    # qayta ishga tushganda sessiya saqlanadi (parol o‘zgarmagan)
    with TestClient(main.app) as c:
        assert c.get("/api/auth/me", headers=h).status_code == 200


def test_demo_lock_without_admin_password(main, monkeypatch):
    monkeypatch.setenv("DEMO_ACCOUNTS", "0")
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    with TestClient(main.app) as c:
        assert c.post("/api/auth/login", json={"username": "teacher", "password": "teacher123"}).status_code == 401


def test_cors(client):
    ok = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = client.get("/api/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in bad.headers
