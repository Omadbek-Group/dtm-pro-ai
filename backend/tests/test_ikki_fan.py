"""O‘quvchi bitta yoki ikkita fan tanlaydi, har fanning o‘z o‘qituvchisi bor."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_mustaqil import fresh  # noqa: E402

PW = "Ustoz-2026x"


def staff(client, admin, subject, username):
    r = client.post("/api/admin/teachers", json={"name": username, "subject": subject, "username": username, "password": PW}, headers=admin)
    return r.json()["id"], login(client, username, PW)


def choose(client, h, **kw):
    return client.put("/api/me/choice", json={"subject": "Kimyo", "center_id": None, **kw}, headers=h)


def test_one_or_two_subjects(client, main):
    h, _ = fresh(client, "Fanlar_1")
    assert choose(client, h).json()["user"]["study_subject2"] == ""                          # bitta fan yetarli
    assert choose(client, h, subject2="Kimyo").status_code == 422
    assert choose(client, h, subject2="Astrologiya").status_code == 422
    u = choose(client, h, subject2="Biologiya").json()["user"]
    assert (u["study_subject"], u["study_subject2"], u["needs_setup"]) == ("Kimyo", "Biologiya", False)
    # ikkala fandan yechilgan test ham «o‘z fanlarim» hisobiga kiradi, begona fan kirmaydi
    for s in ("Kimyo", "Biologiya", "Fizika"):
        a = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": s}, headers=h).json()
        client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=h)
    assert client.get("/api/me/summary", headers=h).json()["attempts"] == 2
    assert choose(client, h).json()["user"]["study_subject2"] == ""                          # ikkinchisini olib tashlash


def test_both_teachers_own_the_student(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    b, B = center(client, T, "Beta markaz", "beta_admin")
    k, K = staff(client, A, "Kimyo", "alfa_kimyo")
    o, O = staff(client, A, "Biologiya", "alfa_bio")
    x, _ = staff(client, B, "Biologiya", "beta_bio")
    h, u = fresh(client, "Fanlar_2")
    two = {"center_id": a, "subject2": "Biologiya", "teacher_id": k}
    assert choose(client, h, **two, teacher2_id=k).status_code == 422                        # kimyo ustozi biologiyadan emas
    assert choose(client, h, **two, teacher2_id=x).status_code == 422                        # boshqa markaz
    assert choose(client, h, center_id=a, teacher_id=k, teacher2_id=o).status_code == 422    # ikkinchi fansiz ikkinchi ustoz
    assert choose(client, h, **two, teacher2_id=o).status_code == 200
    for H in (K, O):
        row = next(r for r in client.get("/api/teacher/students", headers=H).json() if r["id"] == u["id"])
        assert row["mine"] and row["study_subject2"] == "Biologiya" and row["teacher2_name"] == "alfa_bio"
        assert client.put(f"/api/teacher/students/{u['id']}/group", json={"group_name": "11-A"}, headers=H).status_code == 200
    counts = {t["id"]: t["students"] for t in client.get("/api/admin/teachers", headers=A).json()["teachers"]}
    assert counts[k] == counts[o] == 1
    client.post("/api/writings", json={"subject": "Biologiya", "title": "Hujayra", "body": "Hujayra hayot birligi. " * 5}, headers=h)
    assert client.get("/api/writings", headers=O).json()[0]["mine"] is True
    # ikkala ustozning kanali ham majburiy
    for H, ch in ((K, "@alfa_kimyo_kanal"), (O, "@alfa_bio_kanal")):
        assert client.put("/api/staff/telegram/me", json={"channel": ch}, headers=H).status_code == 200
    with main.db() as c:
        assert {r["channel"] for r in main.required_channels(c, {"id": u["id"]})} >= {"@alfa_kimyo_kanal", "@alfa_bio_kanal"}
    # tepadagi menyuda ikkinchi fan bosilsa, ikkalasi o‘rin almashadi, hech kim yo‘qolmaydi
    s = client.put("/api/me/subject", json={"subject": "Biologiya"}, headers=h).json()
    assert (s["study_subject"], s["teacher_id"], s["study_subject2"], s["teacher2_id"]) == ("Biologiya", o, "Kimyo", k)
    s = client.put("/api/me/subject", json={"subject": "Fizika"}, headers=h).json()
    assert (s["study_subject"], s["teacher_id"], s["study_subject2"], s["teacher2_id"]) == ("Fizika", None, "Kimyo", k)
    client.delete(f"/api/admin/teachers/{k}", headers=A)
    assert client.get("/api/auth/me", headers=h).json()["teacher2_id"] is None


def test_moving_teacher_or_student_unlinks_second_teacher(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    b, _ = center(client, T, "Beta markaz", "beta_admin")
    o, _ = staff(client, A, "Biologiya", "alfa_bio")
    h, u = fresh(client, "Fanlar_3")
    second = lambda: client.get("/api/auth/me", headers=h).json()["teacher2_id"]
    pick = lambda: choose(client, h, center_id=a, subject2="Biologiya", teacher2_id=o)
    pick()
    client.put(f"/api/admin/teachers/{o}/center", json={"center_id": a}, headers=T)
    assert second() == o                                                                     # o‘sha markaz — uzilmaydi
    client.put(f"/api/admin/teachers/{o}/center", json={"center_id": b}, headers=T)
    assert second() is None
    client.put(f"/api/admin/teachers/{o}/center", json={"center_id": a}, headers=T)
    pick()
    client.put(f"/api/admin/students/{u['id']}/center", json={"center_id": b}, headers=T)
    assert second() is None


def test_two_subject_exam_has_no_mandatory_block(client, main, T):
    h, _ = fresh(client, "Oltmish_1")
    choose(client, h, subject2="Biologiya")
    body = {"kind": "dtm", "part": "ikki", "pair": "Kimyo|Biologiya"}
    start = lambda **kw: client.post("/api/attempts/start", json={**body, **kw}, headers=h)
    a = start(certs={"Kimyo": {"level": "A+"}}).json()                     # sertifikat bu testni qisqartirmaydi
    assert [(b["subject"], b["weight"], len(b["questions"])) for b in a["blocks"]] == [("Kimyo", 3.1, 30), ("Biologiya", 2.1, 30)]
    assert a["pair"] == "Kimyo|Biologiya" and a["title"] == "DTM · Kimyo + Biologiya"
    minutes = (main.parse_ts(a["deadline"]) - main.parse_ts(a["started_at"])).total_seconds() / 60
    assert minutes == 120
    assert start().json()["id"] == a["id"]                                                   # davom etadi
    full = start(part="full").json()
    assert full["id"] != a["id"] and len(full["blocks"]) == 5                                # to‘liq DTM bilan adashmaydi
    for bad in (None, "Kimyo", "Kimyo|Kimyo", "Kimyo|Astrologiya"):
        assert start(pair=bad).status_code == 400
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=h)
    assert r.status_code == 200 and r.json()["max_score"] == 156
    # majburiy blok yo‘q: u taxminan olinadi va shunday belgilanadi
    adm = client.post(f"/api/attempts/{a['id']}/admission", json={}, headers=h).json()
    assert adm["programs"] and adm["max"] == 189 and [p["guess"] for p in adm["parts"]] == [True] * 3 + [False] * 2
    # shunday mock ham yaratiladi va faqat shu ikki fanga tegishli
    m = {"title": "Ikki fan mock", "starts_at": "2030-01-01T09:00", "ends_at": "2030-01-01T12:00", "results_at": "2030-01-01T13:00", "price": 0}
    made = client.post("/api/teacher/mocks", json={**body, **m}, headers=T).json()
    assert (made["pair"], made["part_label"], made["duration"], made["subjects"]) == ("Kimyo|Biologiya", "Ikki fan", 120, ["Kimyo", "Biologiya"])
    assert client.post("/api/teacher/mocks", json={**body, **m, "pair": "Kimyo"}, headers=T).status_code == 422
