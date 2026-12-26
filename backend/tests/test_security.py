"""Xavfsizlik regressiyalari: media, markaz izolyatsiyasi, tokenlar, parollar, rate limit, anti-cheat, backup, audit."""
import base64
import json
import os
import sqlite3
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_center_split import two_centers  # noqa: E402

import pytest  # noqa: E402

import security  # noqa: E402


def png(shade=200):
    import pymupdf
    p = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 30, 20), False)
    p.clear_with(shade)
    return base64.b64encode(p.tobytes("png")).decode()


def student_in(client, main, center, username):
    client.post("/api/auth/register", json={"name": "Sinov " + username, "username": username, "password": "Oquvchi-2026"})
    with main.db() as c:
        c.execute("UPDATE users SET center_id=?, study_subject='Kimyo' WHERE username=?", (center, username))
    return login(client, username, "Oquvchi-2026")


def add_mock(main, center, results_in=-1):
    n = main.now()
    with main.db() as c:
        return c.execute(
            "INSERT INTO mocks(title,kind,subject,starts_at,ends_at,results_at,price,created_at,center_id) "
            "VALUES('Markaz mocki','subject','Kimyo',?,?,?,0,?,?)",
            (main.ts(n - timedelta(hours=1)), main.ts(n + timedelta(hours=5)), main.ts(n + timedelta(hours=results_in)),
             main.ts(n), center)).lastrowid


# ── Media ──
def test_receipt_needs_signed_link(client, main, S, T):
    r = client.post("/api/wallet/topup", json={"amount": 20000, "receipt": {"filename": "chek.png", "data": png()}}, headers=S)
    url = r.json()["topup"]["receipt_url"]
    bare = url.split("?")[0]
    assert client.get(bare).status_code == 403                          # imzosiz
    assert client.get(bare + "?exp=9999999999&sig=" + "0" * 32).status_code == 403   # soxta imzo
    ok = client.get(url)
    assert ok.status_code == 200 and "no-store" in ok.headers["cache-control"]
    name = bare.rsplit("/", 1)[1]
    old = security.signed_query(main.media_secret(), name, ttl=-10)
    assert client.get(f"{bare}?{old}").status_code == 403               # muddati o‘tgan
    admin = client.get("/api/teacher/topups", headers=T).json()
    assert client.get(next(x for x in admin["topups" if "topups" in admin else "rows"])["receipt_url"]).status_code == 200


def test_question_image_stays_public_and_no_traversal(client, T):
    n = client.post("/api/teacher/media", json={"filename": "a.png", "data": png(90)}, headers=T).json()["name"]
    assert client.get("/api/media/" + n).status_code == 200
    for bad in ("..%2f..%2fmain.py", "..%5cmain.py", "t.db", "%2e%2e%2ft.db"):
        r = client.get("/api/media/" + bad)
        assert r.status_code == 404 or "html" in r.headers.get("content-type", "")


# ── Markazlar ──
def test_student_cannot_touch_other_centers_mock(client, main):
    a, b = two_centers(main)
    SA, SB = student_in(client, main, a, "oquvchi_a"), student_in(client, main, b, "oquvchi_b")
    mid = add_mock(main, a)
    for path in ("register", "pay"):
        assert client.post(f"/api/mocks/{mid}/{path}", headers=SB).status_code == 404
    assert client.get(f"/api/mocks/{mid}/ranking", headers=SB).status_code == 404
    assert client.post("/api/attempts/start", json={"mock_id": mid}, headers=SB).status_code == 404
    with main.db() as c:       # ro‘yxatga qo‘lda qo‘shilgan bo‘lsa ham boshlanmaydi
        c.execute("INSERT INTO registrations(mock_id,user_id,paid) SELECT ?, id, 1 FROM users WHERE username='oquvchi_b'", (mid,))
    assert client.post("/api/attempts/start", json={"mock_id": mid}, headers=SB).status_code == 404
    assert client.post(f"/api/mocks/{mid}/register", headers=SA).status_code == 200
    assert client.post("/api/attempts/start", json={"mock_id": mid}, headers=SA).status_code == 200
    TB = login(client, "kimyo_b", "Parol-B-12345")
    assert client.get(f"/api/mocks/{mid}/ranking", headers=TB).status_code == 404


def test_shared_ranking_hides_other_centers_names(client, main, T):
    a, b = two_centers(main)
    SA, SB = student_in(client, main, a, "oquvchi_a"), student_in(client, main, b, "oquvchi_b")
    mid = add_mock(main, None)
    for s in (SA, SB):
        client.post(f"/api/mocks/{mid}/register", headers=s)
        att = client.post("/api/attempts/start", json={"mock_id": mid}, headers=s).json()
        client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {}}, headers=s)
    rows = client.get(f"/api/mocks/{mid}/ranking", headers=SA).json()["rows"]
    assert len(rows) == 2 and "Sinov oquvchi_b" not in json.dumps(rows, ensure_ascii=False)
    assert [r["name"] for r in rows if r["me"]] == ["Sinov oquvchi_a"]
    rows = client.get(f"/api/mocks/{mid}/ranking", headers=T).json()["rows"]     # dasturchi — hammasi
    assert {"Sinov oquvchi_a", "Sinov oquvchi_b"} == {r["name"] for r in rows}


def test_ranking_closed_until_results_day(client, main):
    a, _ = two_centers(main)
    SA = student_in(client, main, a, "oquvchi_a")
    mid = add_mock(main, a, results_in=48)
    assert client.get(f"/api/mocks/{mid}/ranking", headers=SA).status_code == 403


# ── Tokenlar ──
def test_tokens_hashed_expire_and_revoke(client, main, S):
    raw = S["Authorization"][7:]
    with main.db() as c:
        saved = [r[0] for r in c.execute("SELECT token FROM tokens")]
    assert raw not in saved and security.token_hash(raw) in saved
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + security.token_hash(raw)}).status_code == 401
    S2 = login(client, "student", "student123")
    assert client.post("/api/auth/logout_all", headers=S2).json()["closed"] == 1
    assert client.get("/api/auth/me", headers=S).status_code == 401
    assert client.get("/api/auth/me", headers=S2).status_code == 200
    with main.db() as c:
        c.execute("UPDATE tokens SET expires_at=?", (main.ts(main.now() - timedelta(minutes=1)),))
    assert client.get("/api/auth/me", headers=S2).status_code == 401
    S3 = login(client, "student", "student123")
    client.post("/api/auth/logout", headers=S3)
    assert client.get("/api/auth/me", headers=S3).status_code == 401


def test_old_plain_tokens_and_passwords_are_migrated(client, main):
    with main.db() as c:
        uid = c.execute("SELECT id FROM users WHERE username='student'").fetchone()[0]
        c.execute("INSERT INTO tokens(token,user_id,created_at) VALUES('eski-token',?,?)", (uid, main.ts(main.now())))
        c.execute("UPDATE users SET issued_password='ochiq1234' WHERE username='teacher'")
        c.execute("DELETE FROM meta WHERE key='security_v1'")
    main.init_db()
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer eski-token"}).status_code == 200   # sessiya uzilmadi
    with main.db() as c:
        assert not c.execute("SELECT 1 FROM tokens WHERE token='eski-token'").fetchone()
        assert not c.execute("SELECT 1 FROM users WHERE issued_password='ochiq1234'").fetchone()


# ── Parol va kirish ──
def test_login_rate_limit_and_log(client, main, T):
    for _ in range(8):
        assert client.post("/api/auth/login", json={"username": "student", "password": "xato"}).status_code == 401
    r = client.post("/api/auth/login", json={"username": "student", "password": "student123"})
    assert r.status_code == 429 and "daqiqa" in r.json()["detail"]
    assert login(client, "teacher", "teacher123")                      # boshqa login bloklanmaydi
    logs = client.get("/api/admin/audit", headers=T).json()["logins"]
    assert sum(1 for x in logs if x["username"] == "student" and not x["ok"]) >= 9
    assert "xato" not in json.dumps(logs)


def test_password_policy(client):
    for pw in ("qisqa1", "faqatharflar", "12345678", "parol123"):
        r = client.post("/api/auth/register", json={"name": "Ali Vali", "username": "ali_p", "password": pw})
        assert r.status_code == 422, pw


def test_demo_accounts_policy(main, monkeypatch):
    for k in ("DEMO_ACCOUNTS", "ADMIN_PASSWORD", "RAILWAY_ENVIRONMENT", "RAILWAY_ENVIRONMENT_NAME", "RAILWAY_PUBLIC_DOMAIN", "DTM_ENV"):
        monkeypatch.delenv(k, raising=False)
    assert main.demo_enabled()                                         # lokal
    monkeypatch.setenv("RAILWAY_ENVIRONMENT_NAME", "production")
    assert main.demo_enabled()                                         # ADMIN_PASSWORD yo‘q — admin qulflanib qolmasin
    monkeypatch.setenv("ADMIN_PASSWORD", "Kuchli-Parol-1")
    assert not main.demo_enabled()
    monkeypatch.setenv("DEMO_ACCOUNTS", "1")
    assert main.demo_enabled()


# ── Imtihon ──
def test_no_answers_before_finish(client, S):
    a = client.post("/api/attempts/start", json={"kind": "dtm", "part": "majburiy"}, headers=S).json()
    for q in (q for b in a["blocks"] for q in b["questions"]):
        assert not {"answer", "correct", "is_correct"} & set(q)


def test_server_counts_leaves_and_finishes(client, main, S):
    a = client.post("/api/attempts/start", json={"kind": "dtm", "part": "majburiy"}, headers=S).json()
    q = str(a["blocks"][0]["questions"][0]["id"])
    ev = f"/api/attempts/{a['id']}/event"
    back = lambda: main.db()  # noqa: E731
    for i in (1, 2):
        r = client.post(ev, json={"detail": "tab"}, headers=S).json()
        assert r == {"leaves": i, "finished": False}
        with back() as c:       # keyingi chiqish kamida 1 soniyadan keyin hisoblanadi
            c.execute("UPDATE attempt_events SET created_at=?", (main.ts(main.now() - timedelta(seconds=5)),))
    client.put(f"/api/attempts/{a['id']}/answers", json={"answers": {}, "leaves": 0}, headers=S)   # kamaytirib bo‘lmaydi
    assert client.get(f"/api/attempts/{a['id']}", headers=S).json()["leaves"] == 2
    # 3-chiqish: hali saqlanmagan javob ham yo‘qolmaydi
    r = client.post(ev, json={"detail": "tab", "answers": {q: "A"}}, headers=S).json()
    assert r == {"leaves": 3, "finished": True}
    done = client.get(f"/api/attempts/{a['id']}", headers=S).json()
    assert done["status"] == "submitted"
    assert next(x for b in done["blocks"] for x in b["questions"] if str(x["id"]) == q)["chosen"]
    # ketidan kelgan «Yakunlash» natijani ikki marta hisoblamaydi
    assert client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S).json()["percent"] == done["percent"]
    with main.db() as c:
        assert c.execute("SELECT n FROM question_stats WHERE qid=?", (int(q),)).fetchone()[0] == 1


def test_double_finish_writes_once(client, main, S):
    a = client.post("/api/attempts/start", json={"kind": "dtm", "part": "majburiy"}, headers=S).json()
    with main.db() as c:
        row = c.execute("SELECT * FROM attempts WHERE id=?", (a["id"],)).fetchone()
        main._finish(c, row, {})
        main._finish(c, row, {})        # eskirgan qator bilan ikkinchi urinish
        q = a["blocks"][0]["questions"][0]["id"]
        assert c.execute("SELECT n FROM question_stats WHERE qid=?", (q,)).fetchone()[0] == 1


def test_writing_draft_survives_timeout(client, main, S):
    a = client.post("/api/attempts/start", json={"kind": "ielts", "part": "writing"}, headers=S).json()
    key = a["writing_tasks"][0]["key"]
    text = "The chart shows the number of students. " * 12
    client.put(f"/api/attempts/{a['id']}/answers", json={"answers": {}, "writings": {key: text}}, headers=S)
    assert client.get(f"/api/attempts/{a['id']}", headers=S).json()["writings_draft"][key] == text
    with main.db() as c:
        c.execute("UPDATE attempts SET deadline=? WHERE id=?", (main.ts(main.now() - timedelta(hours=1)), a["id"]))
        main.finalize_expired(c)
        assert c.execute("SELECT body FROM writings WHERE attempt_id=?", (a["id"],)).fetchone()["body"] == text.strip()


# ── Pul ──
def test_topup_credited_once(client, main, S, T):
    tid = client.post("/api/wallet/topup", json={"amount": 20000, "receipt": {"filename": "c.png", "data": png(50)}},
                      headers=S).json()["topup"]["id"]
    before = client.get("/api/wallet", headers=S).json()["balance"]
    codes = [client.post(f"/api/teacher/topups/{tid}/decide", json={"approve": True}, headers=T).status_code for _ in range(3)]
    assert codes == [200, 409, 409]
    assert client.get("/api/wallet", headers=S).json()["balance"] == before + 20000
    acts = [r["action"] for r in client.get("/api/admin/audit", headers=T).json()["rows"]]
    assert acts.count("topup.approve") == 1


# ── Zaxira, tizim holati, audit huquqlari ──
def test_backup_restore_and_rights(client, main, S, T, tmp_path):
    a, _ = two_centers(main)
    TA = login(client, "kimyo_a", "Parol-A-12345")
    for path in ("/api/admin/system", "/api/admin/audit"):
        assert client.get(path, headers=S).status_code == 403 and client.get(path, headers=TA).status_code == 403
    assert client.post("/api/admin/backup", headers=TA).status_code == 403
    name = client.post("/api/admin/backup", headers=T).json()["name"]
    assert client.get("/api/admin/backup/" + name, headers=TA).status_code == 403
    blob = client.get("/api/admin/backup/" + name, headers=T)
    assert blob.status_code == 200 and blob.content[:15] == b"SQLite format 3"
    assert client.get("/api/admin/backup/..%2ft.db", headers=T).status_code != 200 or b"SQLite" not in \
        client.get("/api/admin/backup/..%2ft.db", headers=T).content[:20]
    # tiklash: nusxa to‘liq baza va undan server ishga tushadi
    p = tmp_path / "tiklangan.db"
    p.write_bytes(blob.content)
    with sqlite3.connect(p) as c:
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert c.execute("SELECT COUNT(*) FROM users").fetchone()[0] >= 4
    st = client.get("/api/admin/system", headers=T).json()
    assert st["journal_mode"] == "wal" and any(b["name"] == name for b in st["backups"])
    assert main.media_secret() not in json.dumps(st)


def test_center_admin_sees_only_own_audit(client, main, T):
    r = client.post("/api/admin/centers", json={"name": "Audit markazi", "admin_name": "Bobur Aliyev"}, headers=T).json()
    A = login(client, r["username"], r["password"])
    client.post("/api/admin/teachers", json={"name": "Nodira K", "subject": "Kimyo"}, headers=A)
    d = client.get("/api/admin/audit", headers=A).json()
    assert [x["action"] for x in d["rows"]] == ["staff.create"] and d["logins"] == []
    assert r["password"] not in json.dumps(client.get("/api/admin/audit", headers=T).json())


def test_page_is_revalidated_after_a_release(client, main):
    if not os.path.isdir(main.DIST):
        pytest.skip("frontend yig‘ilmagan")
    for path in ("/", "/?page=results", "/index.html"):
        assert client.get(path).headers["cache-control"] == "no-cache"
