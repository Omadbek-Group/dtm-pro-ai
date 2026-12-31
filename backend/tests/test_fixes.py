"""Pul qaytarish, id takrorlanmasligi, ishlatilgan savol, mock to‘plami sir saqlanishi va markazlar chegarasi."""
import os
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, all_qids, answer_key, client, login, main  # noqa: F401,E402
from test_groups import center, make  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

FAN = {"kind": "dtm", "part": "fan", "subject": "Kimyo"}


def balance(client, h):
    return client.get("/api/wallet", headers=h).json()["balance"]


def new_mock(client, main, h, start=-1, end=5, **kw):
    n = main.now()
    body = {"title": "Sinov mock", "kind": "subject", "subject": "Kimyo", "price": 7000,
            "starts_at": main.ts(n + timedelta(hours=start)), "ends_at": main.ts(n + timedelta(hours=end)),
            "results_at": main.ts(n + timedelta(hours=end)), **kw}
    r = client.post("/api/teacher/mocks", json=body, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_deleting_mock_returns_wallet_money(client, main, S, T):
    m = new_mock(client, main, T)
    client.post(f"/api/mocks/{m}/register", headers=S)
    client.post(f"/api/mocks/{m}/pay", headers=S)
    cash, _ = make(client, T, "Naqd_bir", 1, "")
    client.post(f"/api/mocks/{m}/register", headers=cash)
    reg = next(r for r in client.get(f"/api/teacher/mocks/{m}/registrations", headers=T).json() if r["username"] == "naqd_bir")
    client.post(f"/api/teacher/registrations/{reg['id']}/paid", json={"paid": True}, headers=T)
    assert balance(client, S) == 43000
    r = client.delete(f"/api/teacher/mocks/{m}", headers=T).json()
    assert r["refunded"] == 7000 and "1 o‘quvchi hamyonsiz" in r["message"]
    assert balance(client, S) == 50000 and balance(client, cash) == 0


def test_unmarking_paid_refunds_once_and_not_after_start(client, main, S, T):
    m = new_mock(client, main, T)
    client.post(f"/api/mocks/{m}/register", headers=S)
    reg = client.get(f"/api/teacher/mocks/{m}/registrations", headers=T).json()[0]["id"]
    paid = lambda v: client.post(f"/api/teacher/registrations/{reg}/paid", json={"paid": v}, headers=T)
    for _ in range(2):
        client.post(f"/api/mocks/{m}/pay", headers=S)
        assert balance(client, S) == 43000
        assert paid(False).status_code == 200 and paid(False).status_code == 200
        assert balance(client, S) == 50000
    paid(True); paid(False)                      # admin belgisi: hamyondan yechilmagan, qaytarilmaydi
    assert balance(client, S) == 50000
    client.post(f"/api/mocks/{m}/pay", headers=S)
    assert client.post("/api/attempts/start", json={"mock_id": m}, headers=S).status_code == 200
    assert paid(False).status_code == 409 and balance(client, S) == 43000


def test_deleted_ids_are_never_reused(client, main, T):
    a, a_id = make(client, T, "Eski_bir", 1, "")
    att = client.post("/api/attempts/start", json=FAN, headers=a).json()["id"]
    client.post(f"/api/attempts/{att}/event", json={"kind": "leave"}, headers=a)
    client.delete(f"/api/teacher/students/{a_id}", headers=T)
    b, b_id = make(client, T, "Yangi_bir", 1, "")
    new = client.post("/api/attempts/start", json=FAN, headers=b).json()
    assert b_id > a_id and new["id"] > att and new["leaves"] == 0
    c1 = client.post("/api/admin/centers", json={"name": "Bir markaz", "city": "", "admin_name": "A B", "admin_username": "bir_admin",
                                                 "admin_password": "markaz-parol-1"}, headers=T).json()["id"]
    client.delete(f"/api/admin/centers/{c1}", headers=T)
    assert center(client, T, "Ikki markaz", "ikki_admin")[0] > c1


def test_old_database_is_rebuilt_without_loss(main, monkeypatch):
    new_schema = main.SCHEMA
    monkeypatch.setattr(main, "SCHEMA", new_schema.replace(" AUTOINCREMENT", ""))
    monkeypatch.setattr(main, "migrate_autoincrement", lambda: None)
    with TestClient(main.app) as c:                       # eski versiya bazasi
        S = login(c, "student", "student123")
        a = c.post("/api/attempts/start", json=FAN, headers=S).json()["id"]
        c.post(f"/api/attempts/{a}/submit", json={"answers": {}}, headers=S)
    dump = lambda: {t: q.execute(f"SELECT * FROM {t} ORDER BY id").fetchall() for t in main.AUTO_IDS}
    q = sqlite3.connect(main.DB)
    q.execute("CREATE INDEX idx_sinov ON attempts(user_id)")
    q.execute("INSERT INTO attempt_events(attempt_id,kind,created_at) VALUES(?,'leave','2020-01-01T00:00:00')", (a,))   # begonaniki
    q.execute("INSERT INTO attempt_events(attempt_id,kind,created_at) VALUES(90,'leave','2020-01-01T00:00:00')")
    q.execute("INSERT INTO question_stats(qid,n,ok) VALUES(9000,1,1)")
    q.commit()
    before = dump()
    monkeypatch.undo()
    monkeypatch.setattr(main, "DB", q.execute("PRAGMA database_list").fetchone()[2])
    main.migrate_autoincrement()
    main.migrate_autoincrement()                          # ikkinchi marta hech narsa qilmaydi
    assert dump() == before
    assert not q.execute("SELECT 1 FROM attempt_events").fetchone()
    assert q.execute("SELECT 1 FROM sqlite_master WHERE name='idx_sinov'").fetchone()
    seq = dict(q.execute("SELECT name, seq FROM sqlite_sequence"))
    assert seq["attempts"] == 90 and seq["questions"] == 9000
    q.execute("PRAGMA foreign_keys=ON")
    q.execute("DELETE FROM users WHERE username='student'")
    assert not q.execute("SELECT 1 FROM attempts").fetchone()      # bog‘lanish (CASCADE) saqlangan
    q.close()


def test_used_question_goes_to_archive_and_score_stays_right(client, main, S, T):
    att = client.post("/api/attempts/start", json=FAN, headers=S).json()
    key, ids = answer_key(main, att), all_qids(att)
    r = client.delete(f"/api/teacher/questions/{ids[0]}", headers=T).json()
    assert r["archived"] is True
    res = client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {str(i): key[str(i)] for i in ids}}, headers=S).json()
    assert res["percent"] == 100 and len(all_qids(res)) == len(ids)
    for _ in range(3):                                    # arxivdagi savol qayta tushmaydi
        again = client.post("/api/attempts/start", json=FAN, headers=S).json()
        assert ids[0] not in all_qids(again)
        client.post(f"/api/attempts/{again['id']}/submit", json={"answers": {}}, headers=S)
    q = client.post("/api/teacher/questions", json={"subject": "Kimyo", "prompt": "Yangi?", "options": ["a", "b"], "answer": "A"}, headers=T).json()["id"]
    assert client.delete(f"/api/teacher/questions/{q}", headers=T).json()["archived"] is False


def test_used_passage_stays_in_old_result(client, S, T):
    a = client.post("/api/attempts/start", json={"kind": "cefr", "part": "reading"}, headers=S).json()
    pid = int(next(iter(a["passages"])))
    assert client.delete(f"/api/teacher/passages/{pid}", headers=T).status_code == 200
    assert pid not in [p["id"] for p in client.get("/api/teacher/passages", headers=T).json()]
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S).json()
    assert str(pid) in r["passages"] and len(all_qids(r)) == len(all_qids(a))


def upload(client, h, name, n=35):
    qs = [{"prompt": f"{name} savol {i}?", "options": ["a", "b", "c", "d"], "answer": "A"} for i in range(n)]
    assert client.post("/api/teacher/questions/bulk", json={"subject": "Kimyo", "topic": "Metallar", "source": name, "questions": qs},
                       headers=h).status_code == 200


def prompts(client, h, body):
    a = client.post("/api/attempts/start", json=body, headers=h).json()
    client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=h)
    return [q["prompt"] for b in a["blocks"] for q in b["questions"]]


def test_mock_set_is_hidden_from_practice_until_mock_ends(client, main, S, T):
    upload(client, T, "Maxfiy")
    m = new_mock(client, main, T, start=24, end=48, source="Maxfiy", price=0)
    practice = {"kind": "subject", "subject": "Kimyo"}
    for body in (practice, FAN):
        assert not [p for _ in range(3) for p in prompts(client, S, body) if p.startswith("Maxfiy")]
    now_ = main.ts(main.now() - timedelta(hours=1))
    with main.db() as c:
        c.execute("UPDATE mocks SET starts_at=? WHERE id=?", (now_, m))
    client.post(f"/api/mocks/{m}/register", headers=S)      # mockning o‘zida to‘plam tushadi
    assert all(p.startswith("Maxfiy") for p in prompts(client, S, {"mock_id": m}))
    with main.db() as c:
        c.execute("UPDATE mocks SET ends_at=? WHERE id=?", (now_, m))
    # mockni ishlagan o‘quvchiga avval ko‘rmagan savollari tushadi, shuning uchun boshqa o‘quvchi bilan tekshiriladi
    client.post("/api/auth/register", json={"name": "Yangi", "username": "yangi_oquvchi", "password": "secret123"})
    tok = client.post("/api/auth/login", json={"username": "yangi_oquvchi", "password": "secret123"}).json()["token"]
    assert any(p.startswith("Maxfiy") for _ in range(5) for p in prompts(client, {"Authorization": "Bearer " + tok}, practice))


def test_centers_do_not_see_each_other(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    b, B = center(client, T, "Beta markaz", "beta_admin")
    m = new_mock(client, main, A, title="Alfa siri", source="Alfa to‘plam")
    pub = new_mock(client, main, T, title="Umumiy mock", source="Umumiy to‘plam")
    seen = {x["id"]: x for x in client.get("/api/public/overview").json()["mocks"]}
    assert m not in seen and seen[pub]["source"] == ""
    assert client.post(f"/api/teacher/mocks/{m}/rasch", headers=B).status_code == 403
    assert client.post(f"/api/teacher/mocks/{m}/rasch", headers=A).status_code == 200
    body = {"section": "reading", "title": "Alfa matni", "body": "Bu faqat Alfa markazi uchun yozilgan yopiq matn. " * 3,
            "questions": [{"qtype": "text", "prompt": "x?", "options": [], "answer": "sir"}]}
    pid = client.post("/api/teacher/passages", json=body, headers=A).json()["id"]
    ids = lambda h: [p["id"] for p in client.get("/api/teacher/passages", headers=h).json()]
    assert pid in ids(A) and pid in ids(T) and pid not in ids(B) and ids(B)


def test_double_start_makes_one_attempt(client, main, S):
    for kind in ({"kind": "dtm", "pair": "Kimyo|Biologiya"}, FAN):
        with ThreadPoolExecutor(6) as ex:
            got = list(ex.map(lambda _: client.post("/api/attempts/start", json=kind, headers=S).json()["id"], range(6)))
        assert len(set(got)) == 1


def test_origin_names_the_program_of_the_exam(client, S):
    a = client.post("/api/attempts/start", json={"kind": "dtm", "pair": "Kimyo|Biologiya"}, headers=S).json()
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S).json()
    assert all(("kirish imtihoni test tafsiloti" if b["subject"] in ("Kimyo", "Tarix") else "DTM taqsimoti") in q["origin"]
               for b in r["blocks"] for q in b["questions"])
    a = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=S).json()
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S).json()
    assert all("BMBA" in q["origin"] for b in r["blocks"] for q in b["questions"])


def test_mocklar_royxati_uzaysa_ham_bazaga_murojaat_kopaymaydi(main, client, T, S, monkeypatch):
    """Ro‘yxatdagi har mock uchun alohida so‘rov ketsa, sayt odam ko‘payganda sekinlashadi."""
    sorovlar, asl = [], sqlite3.connect

    def ulan(*a, **k):
        c = asl(*a, **k)
        c.set_trace_callback(sorovlar.append)
        return c

    def sana(kim):
        sorovlar.clear()
        soni = len(client.get("/api/mocks", headers=kim).json())
        return soni, len(sorovlar)

    monkeypatch.setattr(sqlite3, "connect", ulan)
    oldin = {k: sana(h) for k, h in (("ustoz", T), ("oquvchi", S))}
    with asl(main.DB) as c:
        ustun = [r[1] for r in c.execute("PRAGMA table_info(mocks)") if r[1] != "id"]
        nom = ",".join(ustun)
        for _ in range(12):
            c.execute(f"INSERT INTO mocks ({nom}) SELECT {nom} FROM mocks LIMIT 1")
    for k, h in (("ustoz", T), ("oquvchi", S)):
        soni, jami = sana(h)
        assert soni > oldin[k][0]
        assert jami <= oldin[k][1]
