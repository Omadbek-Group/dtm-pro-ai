"""Dasturchi → o‘quv markazi va uning admini → markaz o‘qituvchilari → o‘quvchi tanlovi; markazlar bir-biridan ajratilgan."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402


def center(name, admin):
    return {"name": name, "city": "Toshkent", "admin_name": admin.title(), "admin_username": admin,
            "admin_password": "markaz-parol-1"}


def test_developer_centers_admins_and_isolation(client, S, T):
    me_t = client.get("/api/auth/me", headers=T).json()
    assert me_t["is_dev"] is True                          # ADMIN akkaunti — dasturchi

    # Saminov school birinchi markaz bo‘lib turadi
    ch = client.get("/api/choices", headers=S).json()
    assert ch["centers"][0]["name"] == "Saminov school"
    saminov = ch["centers"][0]["id"]

    # dasturchi markaz ochadi va admin parolini beradi; boshqalar ocholmaydi
    assert client.post("/api/admin/centers", json=center("Ilm markazi", "ilm_admin"), headers=S).status_code == 403
    r = client.post("/api/admin/centers", json=center("Ilm markazi", "ilm_admin"), headers=T)
    assert r.status_code == 200, r.text
    ilm = r.json()["id"]
    assert client.post("/api/admin/centers", json=center("ilm markazi", "x_admin"), headers=T).status_code == 409
    assert client.post(f"/api/admin/centers/{saminov}/admins",
                       json={"admin_name": "Saminov Admin", "admin_username": "saminov_admin",
                             "admin_password": "markaz-parol-1"}, headers=T).status_code == 200
    A = login(client, "saminov_admin", "markaz-parol-1")
    B = login(client, "ilm_admin", "markaz-parol-1")
    me_a = client.get("/api/auth/me", headers=A).json()
    assert me_a["is_admin"] and not me_a["is_dev"] and me_a["center_name"] == "Saminov school"

    # markaz admini markaz ocholmaydi, faqat o‘z markazini ko‘radi
    assert client.post("/api/admin/centers", json=center("Yana", "yana_admin"), headers=A).status_code == 403
    assert [c["id"] for c in client.get("/api/admin/centers", headers=A).json()] == [saminov]

    # markaz admini o‘qituvchi ochadi — u avtomatik o‘z markaziga tushadi
    t = {"name": "Kimyo Ustoz", "username": "kimyo_s", "password": "kimyo-parol-1", "subject": "Kimyo", "center_id": ilm}
    assert client.post("/api/admin/teachers", json=t, headers=A).status_code == 200
    t2 = {**t, "name": "Ilm Kimyo", "username": "kimyo_i"}
    assert client.post("/api/admin/teachers", json=t2, headers=B).status_code == 200
    names = {x["name"]: x for x in client.get("/api/admin/teachers", headers=A).json()["teachers"]}
    assert "Kimyo Ustoz" in names and "Ilm Kimyo" not in names
    assert names["Kimyo Ustoz"]["center_id"] == saminov
    kid = names["Kimyo Ustoz"]["id"]
    other_tid = next(x["id"] for x in client.get("/api/admin/teachers", headers=B).json()["teachers"] if x["name"] == "Ilm Kimyo")
    assert client.delete(f"/api/admin/teachers/{other_tid}", headers=A).status_code == 404   # boshqa markaz
    admin_b = next(x["id"] for x in client.get("/api/admin/teachers", headers=T).json()["teachers"] if x["username"] == "ilm_admin")
    assert client.post(f"/api/admin/teachers/{admin_b}/password", json={"password": "yangi-parol-12"}, headers=A).status_code == 404
    assert client.post(f"/api/admin/teachers/{admin_b}/password", json={"password": "yangi-parol-12"}, headers=T).status_code == 200
    assert client.get("/api/auth/me", headers=B).status_code == 401           # eski sessiya yopildi
    B = login(client, "ilm_admin", "yangi-parol-12")

    # o‘quvchi: markaz majburiy, o‘qituvchi shu markazdan bo‘lishi kerak
    assert client.put("/api/me/choice", json={"subject": "Kimyo"}, headers=S).status_code == 422
    assert client.put("/api/me/choice", json={"subject": "Kimyo", "center_id": ilm, "teacher_id": kid},
                      headers=S).status_code == 422
    r = client.put("/api/me/choice", json={"subject": "Kimyo", "center_id": saminov, "teacher_id": kid}, headers=S)
    assert r.status_code == 200, r.text
    u = r.json()["user"]
    assert u["needs_setup"] is False and u["teacher_name"] == "Kimyo Ustoz"

    # o‘quvchini o‘z markazi ko‘radi, boshqa markaz ko‘rmaydi
    K = login(client, "kimyo_s", "kimyo-parol-1")
    rk = client.get("/api/teacher/students", headers=K)
    assert rk.status_code == 200, rk.text
    assert next(x for x in rk.json() if x["username"] == "student")["mine"]
    assert any(x["username"] == "student" for x in client.get("/api/teacher/students", headers=A).json())
    assert all(x["username"] != "student" for x in client.get("/api/teacher/students", headers=B).json())
    assert client.get("/api/teacher/stats", headers=B).json()["students"] == 0

    # natijalar ham markaz bo‘yicha ajratilgan
    att = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=S).json()
    client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {}}, headers=S)
    assert any(x["id"] == att["id"] for x in client.get("/api/teacher/results", headers=A).json())
    assert all(x["id"] != att["id"] for x in client.get("/api/teacher/results", headers=B).json())
    assert client.get(f"/api/attempts/{att['id']}", headers=B).status_code in (403, 404)

    # markaz mocki faqat shu markaz o‘quvchilariga ko‘rinadi
    mock = {"title": "Ilm mocki", "kind": "subject", "subject": "Kimyo", "starts_at": "2026-01-01T09:00",
            "ends_at": "2030-01-01T09:00", "results_at": "2030-01-02T09:00", "price": 0}
    r = client.post("/api/teacher/mocks", json=mock, headers=B)
    assert r.status_code == 200, r.text
    assert all(m["title"] != "Ilm mocki" for m in client.get("/api/mocks", headers=S).json())
    assert all(m["title"] != "Ilm mocki" for m in client.get("/api/mocks", headers=A).json())
    assert any(m["title"] == "Ilm mocki" for m in client.get("/api/mocks", headers=T).json())

    # umumiy bazadagi savolni markaz admini o‘chira olmaydi
    q = client.get("/api/teacher/questions?subject=Kimyo", headers=A).json()["questions"][0]
    assert client.delete(f"/api/teacher/questions/{q['id']}", headers=A).status_code == 403

    # tariflarni faqat dasturchi o‘zgartiradi; o‘quvchisi bor markazni o‘chirib bo‘lmaydi
    assert client.put("/api/teacher/plans/1", json={"name": "Xyz", "price": 1}, headers=A).status_code == 403
    assert client.delete(f"/api/admin/centers/{saminov}", headers=T).status_code == 409
    assert client.delete(f"/api/admin/centers/{ilm}", headers=T).status_code == 200


def test_auto_login_password_shown_once_and_writing_grading(client, S, T):
    saminov = client.get("/api/choices", headers=S).json()["centers"][0]["id"]
    # login va parol bo‘sh — avtomatik beriladi, admin ko‘radi
    sug = client.get("/api/admin/suggest_login?name=Nodira%20Karimova&subject=Kimyo", headers=T).json()
    assert sug["username"] == "kimyo_nodira" and len(sug["password"]) == 8
    r = client.post("/api/admin/teachers", json={"name": "Nodira Karimova", "subject": "Kimyo", "center_id": saminov}, headers=T)
    assert r.status_code == 200, r.text
    login_, pw = r.json()["username"], r.json()["password"]
    assert login_ == "kimyo_nodira" and pw in r.json()["message"]
    K = login(client, login_, pw)
    row = next(t for t in client.get("/api/admin/teachers", headers=T).json()["teachers"] if t["username"] == login_)
    assert row["password"] is None and row["temp_password"] is True and row["password_changed"] is False   # faqat bir marta ko‘rsatiladi
    assert client.get("/api/auth/me", headers=K).json()["must_change_password"] is True
    assert client.get("/api/admin/teachers", headers=K).status_code == 403      # o‘qituvchi parollarni ko‘rmaydi

    # o‘qituvchi parolini o‘zi o‘zgartirsa — admin endi ko‘rmaydi
    assert client.post("/api/auth/password", json={"old_password": pw, "new_password": "ozim-tanladim-9"}, headers=K).status_code == 200
    row = next(t for t in client.get("/api/admin/teachers", headers=T).json()["teachers"] if t["username"] == login_)
    assert row["temp_password"] is False and row["password_changed"] is True
    assert client.get("/api/auth/me", headers=K).json()["must_change_password"] is False
    # admin parolni tiklasa — yangisi avtomatik va bir marta ko‘rsatiladi
    r = client.post(f"/api/admin/teachers/{row['id']}/password", json={}, headers=T)
    newpw = r.json()["password"]
    row = next(t for t in client.get("/api/admin/teachers", headers=T).json()["teachers"] if t["username"] == login_)
    assert row["password"] is None and row["temp_password"] is True
    K = login(client, login_, newpw)

    # markaz admini ham avtomatik login-parol bilan ochiladi
    r = client.post("/api/admin/centers", json={"name": "Yangi markaz", "admin_name": "Bobur Aliyev"}, headers=T)
    assert r.status_code == 200 and r.json()["username"] == "bobur" and len(r.json()["password"]) == 8

    # yozma ish: o‘qituvchi taxminni tasdiqlaydi yoki o‘zi baho qo‘yadi
    client.put("/api/me/choice", json={"subject": "Kimyo", "center_id": saminov, "teacher_id": row["id"]}, headers=S)
    body = ("Kimyoviy reaksiyalar tezligi harorat, konsentratsiya va katalizatorga bog‘liq. Masalan, harorat oshsa "
            "molekulalar tezroq harakatlanadi va to‘qnashuvlar ko‘payadi. Shuning uchun reaksiya tezlashadi. ") * 3
    w1 = client.post("/api/writings", json={"subject": "Kimyo", "title": "Reaksiya tezligi", "body": body}, headers=S).json()
    w2 = client.post("/api/writings", json={"subject": "Kimyo", "title": "Katalizator", "body": body}, headers=S).json()
    lst = client.get("/api/writings", headers=K).json()
    assert {w1["id"], w2["id"]} <= {w["id"] for w in lst} and all(w["mine"] for w in lst)
    auto = next(w for w in lst if w["id"] == w1["id"])["auto"]
    r = client.post(f"/api/writings/{w1['id']}/grade", json={"from_auto": True}, headers=K).json()
    assert r["score"] == auto["score"] and r["graded_from"] == "auto" and r["feedback"]
    r = client.post(f"/api/writings/{w2['id']}/grade", json={"score": 91, "feedback": "Yaxshi"}, headers=K).json()
    assert r["score"] == 91 and r["graded_from"] == "teacher"
    mine = {w["id"]: w for w in client.get("/api/writings", headers=S).json()}
    assert mine[w1["id"]]["checked_by_name"] == "Nodira Karimova" and mine[w2["id"]]["graded_from"] == "teacher"
