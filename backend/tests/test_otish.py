"""Sertifikat balli, kirish balli va 8–18-tuzatishlar."""
import asyncio
import io
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, all_qids, answer_key, client, login, main  # noqa: F401,E402
from test_fixes import FAN, new_mock  # noqa: E402
from test_groups import center, make  # noqa: E402

import pytest  # noqa: E402

import exams  # noqa: E402
import otish  # noqa: E402

DTM = {"kind": "dtm", "pair": "Kimyo|Biologiya"}
PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="


def test_certificate_points_follow_the_regulation():
    p = lambda pair, certs: [s["cert"] for s in otish.slots(pair, otish.clean_certs(certs, pair))]
    # majburiy: Ona tili, Matematika, Tarix; keyin 1- va 2-mutaxassislik
    assert p("Matematika|Ingliz tili", {"Matematika": {"level": "A"}, "Ingliz tili": {"level": "B1"}}) == [None, 11, None, 93, 47.25]
    assert p("Ingliz tili|Ona tili", {"Ingliz tili": {"level": "B1"}, "Ona tili": {"level": "A+"}}) == [11, None, None, 69.75, 63]
    assert p("Ingliz tili|Ona tili", {"Ingliz tili": {"level": "B2"}})[3] == 93
    # 80 foiz: 93 × 80 % va 63 × 80 %
    assert p("Matematika|Fizika", {"Matematika": {"level": "C+", "percent": 80}, "Fizika": {"level": "C+", "percent": 80}}) == [None, 11, None, 74.4, 50.4]
    assert p("Kimyo|Biologiya", {"Kimyo": {"level": "C"}})[3] == 65.82            # foizsiz: 46 / 65
    # mutaxassislik uchun rad etilsa ham majburiy fan 11 ball
    assert p("Matematika|Fizika", {"Matematika": {"level": "B", "use": False}}) == [None, 11, None, None, None]
    for bad in ({"Kimyo": {"level": "B2"}}, {"Kimyo": {"level": "C", "percent": 95}}, {"Kimyo": {"level": "B+", "percent": 80}}):
        with pytest.raises(ValueError):
            otish.clean_certs(bad, "Kimyo|Biologiya")
    assert otish.clean_certs({"Fizika": {"level": "A"}}, "Kimyo|Biologiya") == {}    # bu imtihonda yo‘q fan


def test_admission_data_is_sane():
    rows = [r for v in otish._data()["rows"].values() for r in v]
    assert len(rows) > 3000
    for otm, name, form, lang, grant, contract in rows:
        assert otm and name and form in ("Kunduzgi", "Kechki", "Masofaviy", "Dual") and lang
        assert grant is None or otish.MIN_GRANT <= grant <= 189
        assert contract is None or otish.MIN_CONTRACT <= contract <= 189
    for _, a, b in exams.DIRECTIONS:              # saytdagi har bir yo‘nalish uchun OTM topiladi
        assert otish.programs(f"{a}|{b}"), (a, b)
    assert "Davolash ishi" in {r[1] for r in otish.programs("Biologiya|Kimyo")}
    assert "Bank ishi" in {r[1] for r in otish.programs("Matematika|Ingliz tili")}


def test_certified_subjects_are_skipped_and_counted(client, main, S):
    certs = {"Kimyo": {"level": "B", "percent": 90}, "Tarix": {"level": "C"}}
    assert client.post("/api/attempts/start", json={**DTM, "certs": {"Kimyo": {"level": "zo"}}}, headers=S).status_code == 422
    a = client.post("/api/attempts/start", json={**DTM, "certs": certs}, headers=S).json()
    assert [b["subject"] for b in a["blocks"]] == ["Ona tili", "Matematika", "Biologiya"] and len(all_qids(a)) == 50
    assert main.parse_ts(a["deadline"]) - main.parse_ts(a["started_at"]) == main.timedelta(minutes=100)      # 180 × 50/90
    url = f"/api/attempts/{a['id']}/admission"
    assert client.post(url, json={}, headers=S).status_code == 400          # hali topshirilmagan
    key = answer_key(main, a)
    client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {str(i): key[str(i)] for i in all_qids(a)}}, headers=S)
    assert "Kimyo" in client.get("/api/me/attempts", headers=S).json()[0]["subjects"]     # sertifikatli fan natijasi ham shu fanda
    r = client.post(url, json={}, headers=S).json()
    assert [p["score"] for p in r["parts"]] == [11, 11, 11, 83.7, 63] and r["total"] == 179.7 and r["max"] == 189
    assert r["programs"] and r["year"] == "2026/2027"
    r = client.post(url, json={"certs": {**certs, "Kimyo": {"level": "A"}}}, headers=S).json()
    assert r["total"] == 189
    every = {s: {"level": "A"} for s in ("Ona tili", "Matematika", "Tarix", "Kimyo", "Biologiya")}
    assert client.post("/api/attempts/start", json={**DTM, "certs": every}, headers=S).status_code == 400


def test_mock_stays_equal_for_everyone_and_admission_respects_access(client, main, S, T):
    m = new_mock(client, main, T, kind="dtm", pair="Kimyo|Biologiya", price=0)
    client.post(f"/api/mocks/{m}/register", headers=S)
    a = client.post("/api/attempts/start", json={"mock_id": m, "certs": {"Kimyo": {"level": "A"}}}, headers=S).json()
    assert len(all_qids(a)) == 90 and a["certs"] == {}
    client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S)
    url = f"/api/attempts/{a['id']}/admission"
    assert client.post(url, json={}, headers=S).status_code == 403          # natija hali e’lon qilinmagan
    assert client.post(url, json={"certs": {"Kimyo": {"level": "A"}}}, headers=T).json()["total"] == 93
    other, _ = make(client, T, "Begona_bir", 1, "")
    assert client.post(url, json={}, headers=other).status_code == 404


def test_slow_telegram_does_not_block_the_site(main, monkeypatch):
    monkeypatch.setattr(main.telegram, "send", lambda *a, **k: time.sleep(1))
    monkeypatch.setattr(main.telegram, "enabled", lambda: True)
    monkeypatch.setattr(main.telegram, "webhook_secret", lambda: "s")

    class Req:
        headers = {"X-Telegram-Bot-Api-Secret-Token": "s"}

        async def json(self):
            return {"message": {"from": {"id": 5}, "chat": {"type": "private"}, "text": "/start"}}

    async def run():
        t = asyncio.create_task(main.telegram_webhook(Req()))
        t0 = time.time()
        await asyncio.sleep(0.05)
        waited = time.time() - t0
        assert await t == {"ok": True}
        return waited
    main.init_db()
    assert asyncio.run(run()) < 0.6


def test_student_upload_cannot_hide_question_image(client, S, T):
    name = client.post("/api/teacher/media", json={"filename": "a.png", "data": PNG}, headers=T).json()["name"]
    r = client.post("/api/writings", json={"exam": "free", "subject": "Kimyo", "title": "Ish", "body": "",
                                           "files": [{"filename": "a.png", "data": PNG}]}, headers=S)
    assert r.status_code == 200, r.text
    assert client.get(f"/api/media/{name}").status_code == 200


def test_center_switch_and_deleted_center(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    b, _ = center(client, T, "Beta markaz", "beta_admin")
    s, sid = make(client, T, "Kochar_bir", a, "")
    ch = lambda cid: client.put("/api/me/choice", json={"subject": "Kimyo", "center_id": cid}, headers=s).status_code
    assert ch(b) == 200 and ch(a) == 200                     # imtihon topshirmaguncha xatoni tuzatishi mumkin
    client.post("/api/attempts/start", json=FAN, headers=s)
    assert ch(b) == 409 and ch(a) == 200
    assert client.put(f"/api/admin/students/{sid}/center", json={"center_id": b}, headers=A).status_code == 403
    assert client.put(f"/api/admin/students/{sid}/center", json={"center_id": b}, headers=T).status_code == 200
    m = new_mock(client, main, A, title="Alfa yopiq")
    assert client.delete(f"/api/admin/centers/{a}", headers=T).status_code == 200
    assert m not in [x["id"] for x in client.get("/api/mocks", headers=s).json()]
    assert m not in [x["id"] for x in client.get("/api/public/overview").json()["mocks"]]


def test_backups_keep_daily_and_hide_old_tokens(client, main, tmp_path, monkeypatch):
    monkeypatch.setenv("BACKUP_DIR", str(tmp_path / "nusxa"))
    main.daily_backup()
    main.daily_backup()
    names = lambda t: [f for f in os.listdir(main.backup_dir()) if f.endswith(f"_{t}.db")]
    assert len(names("daily")) == 1
    n = main.now()
    for i in range(12):
        monkeypatch.setattr(main, "now", lambda i=i: n + main.timedelta(seconds=i))
        main.backup_db("startup")
    assert len(names("startup")) == main.BACKUP_KEEP and len(names("daily")) == 1
    path = os.path.join(main.backup_dir(), names("daily")[0])
    c = sqlite3.connect(path)
    c.execute("DELETE FROM meta WHERE key='security_v1'")
    c.execute("INSERT INTO tokens(token,user_id,created_at) VALUES('ochiq-kalit-123',1,'2026-01-01')")
    c.execute("UPDATE users SET issued_password='ochiq-parol-9' WHERE id=1")
    c.commit()
    users = c.execute("SELECT COUNT(*) FROM users").fetchone()
    c.close()
    main.scrub_old_backups()
    raw = open(path, "rb").read()
    assert b"ochiq-kalit-123" not in raw and b"ochiq-parol-9" not in raw
    c = sqlite3.connect(path)
    assert c.execute("SELECT COUNT(*) FROM users").fetchone() == users
    c.close()


def test_strangers_cannot_lock_the_owner_out(client, main, monkeypatch):
    ip = ["1.1.1.1"]
    monkeypatch.setattr(main, "client_ip", lambda r: ip[0])
    go = lambda p: client.post("/api/auth/login", json={"username": "student", "password": p}).status_code
    assert go("student123") == 200
    for i in range(45):
        ip[0] = f"2.2.2.{i}"
        go("xato-parol")
    assert go("student123") == 429                           # notanish manzil: himoya ishlayapti
    ip[0] = "1.1.1.1"
    assert go("student123") == 200                           # egasi odatdagi joyidan kiradi


def test_results_pages_formula_names_and_price_audit(client, main, T):
    from openpyxl import load_workbook
    hs = [make(client, T, f"Oquv_{i}", 1, "")[0] for i in range(4)]
    for h in hs:
        a = client.post("/api/attempts/start", json=FAN, headers=h).json()
        client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=h)
    with main.db() as c:
        c.execute("UPDATE users SET name='=1+1' WHERE username='oquv_0'")
    full = client.get("/api/teacher/results?sort=rank", headers=T).json()
    pages = [client.get(f"/api/teacher/results?sort=rank&limit=3&offset={o}", headers=T).json() for o in (0, 3)]
    assert [r["id"] for p in pages for r in p] == [r["id"] for r in full] and len(full) == 4
    assert [r["rank"] for r in full] == [1, 1, 1, 1]
    ws = load_workbook(io.BytesIO(client.get("/api/teacher/results/export?fmt=xlsx", headers=T).content)).active
    cell = next(x for row in ws.iter_rows() for x in row if x.value == "=1+1")
    assert cell.data_type == "s"
    client.put("/api/teacher/section_prices", json={"prices": {"dtm": {"full": 5000}}}, headers=T)
    with main.db() as c:
        assert c.execute("SELECT 1 FROM audit_log WHERE action='price.sections'").fetchone()


def test_duel_with_certified_attempt_gives_friend_same_test(client, main, S, T):
    a = client.post("/api/attempts/start", json={**DTM, "certs": {"Kimyo": {"level": "A"}, "Tarix": {"level": "C"}}}, headers=S).json()
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S).json()
    tok = r["duel"]["url"].split("duel")[1][1:]
    f, _ = make(client, T, "Dost_bir", 1, "")
    b = client.post("/api/attempts/start", json={"duel": tok, "certs": {"Biologiya": {"level": "A"}}}, headers=f).json()
    assert sorted(all_qids(b)) == sorted(all_qids(a)) and b["certs"] == {}      # savollar bir xil, sertifikat o‘tmaydi
    assert main.parse_ts(b["deadline"]) - main.parse_ts(b["started_at"]) == main.timedelta(minutes=100)
    client.post(f"/api/attempts/{b['id']}/submit", json={"answers": {}}, headers=f)
    adm = client.post(f"/api/attempts/{b['id']}/admission", json={}, headers=f).json()
    assert adm["total"] == 0 and adm["missing"] == ["O‘zbekiston tarixi", "Kimyo"]


def test_every_direction_has_scores():
    """Har fan juftligida o‘tish ballari bor, shu jumladan huquqshunoslik va rus tili; eng katta OTMlar tushib qolmagan."""
    pairs = {(d[1], d[2]) for d in exams.DIRECTIONS}
    assert [p for p in pairs if not otish.programs("|".join(p))] == []
    assert {"O‘zbekiston Milliy universiteti", "Samarqand davlat universiteti"} <= set(otish.otms())
    keys = [(p, *r[:4]) for p, rows in otish._data()["rows"].items() for r in rows]
    assert len(keys) == len(set(keys))


def test_english_programs_need_english():
    names = lambda pair: {r[1] for r in otish.programs(pair)}
    assert any("ingliz tili" in n for n in names("Ingliz tili|Ona tili"))
    assert names("Koreys tili|Ona tili") and not any("ingliz tili" in n for n in names("Koreys tili|Ona tili"))


def test_short_exam_shows_universities_too():
    part = lambda score, top: {"score": score, "max": top}
    r = otish.report("Kimyo|Biologiya", otish.fit("Kimyo|Biologiya", {("Kimyo", False): part(46.5, 93)}, {}), {}, guess=True)
    assert r["total"] == 94.5 and [p["guess"] for p in r["parts"]] == [True, True, True, False, True] and r["programs"]
    assert otish.report("Kimyo|Biologiya", [], {}, guess=True)["total"] == 0
    assert otish.pair_for("Kimyo", {"pair": "Kimyo|Biologiya"}, []) == "Kimyo|Biologiya"
    assert otish.pair_for("Fizika", {"pair": "Kimyo|Biologiya"}, ["Fizika", "Matematika"]) in ("Fizika|Matematika", "Matematika|Fizika")
    assert "Koreys tili" in otish.pair_for("Koreys tili", None, []) and otish.pair_for("", None, []) is None
    for s in ("Matematika", "Fizika", "Kimyo", "Biologiya", "Tarix", "Ona tili", "Geografiya", "Huquqshunoslik", "Rus tili", *exams.FOREIGN_LANGS):
        p = otish.pair_for(s, None, [])
        assert s in p.split("|") and otish.programs(p), s
