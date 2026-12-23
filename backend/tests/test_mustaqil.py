"""Mustaqil o‘quvchi (o‘quv markazisiz) va audit ro‘yxatidan tashqari mayda kamchiliklar."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_fixes import FAN, new_mock  # noqa: E402
from test_groups import center  # noqa: E402


def fresh(client, name):
    r = client.post("/api/auth/register", json={"name": name, "username": name.lower(), "password": "Parol-2026x"}).json()
    return {"Authorization": f"Bearer {r['token']}"}, r["user"]


def choose(client, h, center_id):
    return client.put("/api/me/choice", json={"subject": "Kimyo", "center_id": center_id}, headers=h)


def test_student_must_say_solo_or_center(client, main, T):
    h, u = fresh(client, "Mustaqil_1")
    assert u["needs_setup"] and not u["solo"]
    assert client.put("/api/me/choice", json={"subject": "Kimyo"}, headers=h).status_code == 422     # tanlov aytilmagan
    client.put("/api/me/subject", json={"subject": "Kimyo"}, headers=h)
    assert client.get("/api/auth/me", headers=h).json()["needs_setup"]                               # fan yetarli emas
    u = choose(client, h, None).json()["user"]
    assert u["solo"] and not u["needs_setup"] and u["center_id"] is None
    row = next(r for r in client.get("/api/teacher/students", headers=T).json() if r["username"] == "mustaqil_1")
    assert row["solo"] == 1 and row["center_name"] is None


def test_solo_student_sees_only_common_mocks_and_center_sees_only_own(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    own, common = new_mock(client, main, A, title="Alfa yopiq"), new_mock(client, main, T, title="Umumiy", price=0)
    h, u = fresh(client, "Mustaqil_2")
    choose(client, h, None)
    ids = [m["id"] for m in client.get("/api/mocks", headers=h).json()]
    assert common in ids and own not in ids
    assert client.post(f"/api/mocks/{own}/register", headers=h).status_code == 404
    assert client.post("/api/attempts/start", json=FAN, headers=h).status_code == 200
    assert "mustaqil_2" not in [r["username"] for r in client.get("/api/teacher/students", headers=A).json()]
    # mustaqil o‘quvchi keyin markazga qo‘shila oladi, markazdan esa imtihondan keyin o‘zi chiqolmaydi
    r = choose(client, h, a)
    assert r.status_code == 200 and r.json()["user"]["solo"] is False
    assert choose(client, h, None).status_code == 409
    assert client.put(f"/api/admin/students/{u['id']}/center", json={"center_id": None}, headers=A).status_code == 403
    assert client.put(f"/api/admin/students/{u['id']}/center", json={"center_id": None}, headers=T).status_code == 200
    assert client.get("/api/auth/me", headers=h).json()["solo"] is True


def test_ranking_hides_strangers_from_solo_students(client, main, T):
    m = new_mock(client, main, T, title="Umumiy reyting", price=0)
    hs = []
    for i in (3, 4):
        h, _ = fresh(client, f"Mustaqil_{i}")
        choose(client, h, None)
        client.post(f"/api/mocks/{m}/register", headers=h)
        a = client.post("/api/attempts/start", json={"mock_id": m}, headers=h).json()
        client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=h)
        hs.append(h)
    with main.db() as c:
        c.execute("UPDATE mocks SET ends_at=?, results_at=? WHERE id=?", (*[main.ts(main.now() - main.timedelta(minutes=1))] * 2, m))
    rows = client.get(f"/api/mocks/{m}/ranking", headers=hs[0]).json()["rows"]
    assert sorted(r["name"] for r in rows) == ["Boshqa ishtirokchi", "Mustaqil_3"]


def test_free_section_price_and_bad_price(client, main, T):
    put = lambda p: client.put("/api/teacher/section_prices", json={"prices": p}, headers=T)
    assert put({"ielts": {"listening": 0, "full": 15000}}).status_code == 200
    with main.db() as c:
        assert main.price_for(c, "ielts", "listening") == 0 and main.price_for(c, "dtm", "fan") == 10000
    assert put({"dtm": {"full": -5}}).status_code == 422
    with main.db() as c:
        assert main.price_for(c, "ielts", "listening") == 0      # xato so‘rov saqlangan narxni o‘zgartirmadi


def test_foreign_answers_are_not_stored(client, main, S):
    a = client.post("/api/attempts/start", json=FAN, headers=S).json()
    q = str(a["blocks"][0]["questions"][0]["id"])
    junk = {q: "A", **{f"zz{i}": "x" * 200 for i in range(500)}}
    url = f"/api/attempts/{a['id']}"
    assert client.put(url + "/answers", json={"answers": junk}, headers=S).status_code == 200
    stored = lambda: main.json.loads(main.sqlite3.connect(main.DB).execute("SELECT answers FROM attempts WHERE id=?", (a["id"],)).fetchone()[0])
    assert stored() == {q: "A"}
    client.post(url + "/submit", json={"answers": junk}, headers=S)
    assert stored() == {q: "A"}


def test_huge_number_is_404(client, S):
    assert client.get("/api/attempts/99999999999999999999", headers=S).status_code == 404


def test_dashboard_counts_active_questions_of_own_scope(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    b, _ = center(client, T, "Beta markaz", "beta_admin")
    n = lambda h: client.get("/api/teacher/stats", headers=h).json()["questions"]
    before = n(A)
    with main.db() as c:
        for cid in (a, b):
            c.execute("INSERT INTO questions(subject,prompt,options,answer,center_id) VALUES('Kimyo','Yangi','[\"1\",\"2\"]','A',?)", (cid,))
        assert n(T) == c.execute("SELECT COUNT(*) FROM questions WHERE IFNULL(pool,'')<>'archive'").fetchone()[0] - 2
    assert n(A) == before + 1


def test_mock_changes_are_in_audit(client, main, T):
    m = new_mock(client, main, T, title="Audit mock", price=5000)
    x = next(r for r in client.get("/api/mocks", headers=T).json() if r["id"] == m)
    body = {k: x[k] for k in ("title", "kind", "pair", "subject", "starts_at", "ends_at", "results_at", "price", "location", "part")}
    client.put(f"/api/teacher/mocks/{m}", json=body, headers=T)                       # hech narsa o‘zgarmadi
    client.put(f"/api/teacher/mocks/{m}", json={**body, "price": 7000}, headers=T)
    log = [(r["action"], r["detail"]) for r in client.get("/api/admin/audit", headers=T).json()["rows"] if r["action"].startswith("mock.")]
    assert [a for a, _ in log] == ["mock.update", "mock.create"] and log[0][1] == "price: 5000 → 7000"


def test_failed_ai_answer_does_not_burn_daily_limit(client, main, S, monkeypatch):
    monkeypatch.setattr(main.speaking, "enabled", lambda: True)

    def broken(*a, **k):
        raise main.speaking.GapirError("AI javob bermadi")
    monkeypatch.setattr(main.lessons, "ask", broken)
    code = main.lessons.CODES["Kimyo"]
    r = client.post(f"/api/lessons/{code}/1/ask", json={"step": 0, "text": "Nega?"}, headers=S)
    assert r.status_code == 502, r.text
    with main.db() as c:
        assert c.execute("SELECT used FROM lesson_asks").fetchone()[0] == 0


def test_short_password_message_is_consistent(client):
    r = client.post("/api/auth/register", json={"name": "Ali", "username": "ali_x", "password": "a1"})
    assert r.status_code == 422 and "kamida 8 ta" in r.json()["detail"]


def test_deleting_student_and_adding_admin_are_in_audit(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    h, u = fresh(client, "Mustaqil_9")
    choose(client, h, a)
    client.post(f"/api/teacher/students/{u['id']}/balance", json={"amount": 5000}, headers=A)
    assert client.delete(f"/api/teacher/students/{u['id']}", headers=A).status_code == 200
    log = {r["action"]: r["detail"] for r in client.get("/api/admin/audit", headers=A).json()["rows"]}
    assert "mustaqil_9" in log["student.delete"] and "5 000" in log["student.delete"].replace("\u00a0", " ")
    client.post(f"/api/admin/centers/{a}/admins", json={"admin_name": "Ikkinchi", "admin_username": "ikkinchi"}, headers=T)
    assert any("ikkinchi" in r["detail"] for r in client.get("/api/admin/audit", headers=T).json()["rows"] if r["action"] == "staff.create")
