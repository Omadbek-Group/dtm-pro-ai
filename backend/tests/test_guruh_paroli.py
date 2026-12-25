"""Guruh paroli, o‘quvchilar reytingi fayli, o‘qituvchi savollari alohida, tuzatilgan mavzu darsi."""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from openpyxl import load_workbook  # noqa: E402
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_groups import center, make, take  # noqa: E402

import guruh  # noqa: E402
import lessons  # noqa: E402

PW = "Ustoz-2026x"


def teacher(client, admin, name, subject):
    r = client.post("/api/admin/teachers", json={"name": name, "subject": subject, "username": name.lower(), "password": PW}, headers=admin)
    assert r.status_code == 200, r.text
    return login(client, name.lower(), PW)


def new_student(client, name):
    r = client.post("/api/auth/register", json={"name": name, "username": name.lower(), "password": "Guruh-2026x"}).json()
    return {"Authorization": "Bearer " + r["token"]}


def join(client, h, code):
    return client.post("/api/me/group", json={"code": code}, headers=h)


def test_password_opens_the_group_and_sets_center_teacher_subject(client, main, T):
    a, A = center(client, T, "Parol markazi", "parol_admin")
    K, B = teacher(client, A, "Kimyogar_p", "Kimyo"), teacher(client, A, "Biolog_p", "Biologiya")
    g = client.post("/api/teacher/study-groups", json={"name": "11 - a"}, headers=K).json()
    assert g["name"] == "11-A" and len(g["code"]) == 6 and set(g["code"]) <= set(guruh.ALPHABET)
    assert client.post("/api/teacher/study-groups", json={"name": "11-A"}, headers=B).status_code == 409
    assert client.post("/api/teacher/study-groups", json={"name": "X"}, headers=T).status_code == 422      # dasturchi: markazi yo‘q

    h = new_student(client, "Parolli_1")
    assert join(client, h, "ZZZZZZ").status_code == 404
    u = join(client, h, f" {g['code'][:3].lower()}-{g['code'][3:]} ").json()["user"]                       # kichik harf, chiziqcha ham bo‘ladi
    assert (u["group_name"], u["center_id"], u["study_subject"], u["teacher_name"], u["needs_setup"]) == ("11-A", a, "Kimyo", "Kimyogar_p", False)
    assert client.post("/api/teacher/study-groups", json={"name": "Y"}, headers=h).status_code == 403
    assert join(client, K, g["code"]).status_code == 403

    # begona o‘qituvchi parolni ko‘rmaydi va guruhga tega olmaydi, admin ko‘radi
    assert client.get("/api/teacher/study-groups", headers=B).json()["groups"] == []
    assert client.post(f"/api/teacher/study-groups/{g['id']}/code", headers=B).status_code == 404
    assert client.delete(f"/api/teacher/study-groups/{g['id']}", headers=B).status_code == 404
    seen = client.get("/api/teacher/study-groups", headers=A).json()
    assert [(x["code"], x["students"]) for x in seen["groups"]] == [(g["code"], 1)] and seen["can_create"]

    new = client.post(f"/api/teacher/study-groups/{g['id']}/code", headers=K).json()["code"]
    h2 = new_student(client, "Parolli_2")
    assert join(client, h2, g["code"]).status_code == 404 and join(client, h2, new).status_code == 200

    # ikkinchi fan bo‘sh bo‘lsa, unga yoziladi; ikkalasi band bo‘lsa, fan o‘zicha almashmaydi
    bio = client.post("/api/teacher/study-groups", json={"name": "Bio"}, headers=B).json()["code"]
    u = join(client, h, bio).json()["user"]
    assert (u["study_subject"], u["study_subject2"], u["teacher2_name"], u["group_name"]) == ("Kimyo", "Biologiya", "Biolog_p", "BIO")
    F = teacher(client, A, "Fizik_p", "Fizika")
    fiz = client.post("/api/teacher/study-groups", json={"name": "Fiz"}, headers=F).json()["code"]
    assert join(client, h, fiz).status_code == 409
    assert client.get("/api/auth/me", headers=h).json()["group_name"] == "BIO"

    r = client.delete(f"/api/teacher/study-groups/{g['id']}", headers=K)
    assert r.status_code == 200
    u = client.get("/api/auth/me", headers=h2).json()
    assert u["group_name"] == "" and u["center_id"] == a


def test_protected_group_cannot_be_entered_without_password_or_from_another_center(client, main, T):
    a, A = center(client, T, "Qulfli markaz", "qulf_admin")
    b, B = center(client, T, "Qo‘shni markaz", "qoshni_admin")
    code = client.post("/api/teacher/study-groups", json={"name": "9-V"}, headers=A).json()["code"]
    h, _ = make(client, T, "Ayyor", a, "9-v")                             # nomini yozib kirmoqchi
    assert client.get("/api/auth/me", headers=h).json()["group_name"] == ""
    assert join(client, h, code).json()["user"]["group_name"] == "9-V"
    h2, _ = make(client, T, "Kochgan", b, "")
    take(client, main, h2, 3)
    assert join(client, h2, code).status_code == 409                       # imtihon topshirgan: markazini o‘zi almashtira olmaydi
    client.put("/api/me/choice", json={"subject": "Kimyo", "center_id": b}, headers=h)
    assert client.get("/api/auth/me", headers=h).json()["group_name"] == ""


def test_wrong_passwords_are_limited(client, main):
    h = new_student(client, "Taxminchi")
    codes = [join(client, h, f"AAAA{i:02d}").status_code for i in range(11)]
    assert codes == [404] * 10 + [429]


def test_student_ranking_places_and_files(client, main, T):
    a, A = center(client, T, "Reyting markazi", "reyting_admin")
    people = [make(client, T, n, a, g) for n, g in (("Birinchi", "A1"), ("Teng_a", "A1"), ("Teng_b", "B1"), ("Dangasa", "B1"))]
    for (h, _), right in zip(people, (20, 10, 10)):
        take(client, main, h, right)
    rows = {r["name"]: r for r in client.get("/api/teacher/students", headers=A).json()}
    assert [rows[n]["place"] for n in ("Birinchi", "Teng_a", "Teng_b", "Dangasa")] == [1, 2, 2, None]
    assert [rows[n]["group_place"] for n in ("Birinchi", "Teng_a", "Teng_b", "Dangasa")] == [1, 2, 1, None]
    get = lambda **p: client.get("/api/teacher/students/export", params=p, headers=A)
    sheet = lambda r: [[c.value for c in row] for row in load_workbook(io.BytesIO(r.content)).active.iter_rows(min_row=4)]
    x = sheet(get(fmt="xlsx"))
    assert x[0] == main.STUDENT_HEAD and [(r[0], r[1]) for r in x[1:]] == [(1, "Birinchi"), (2, "Teng_a"), (2, "Teng_b"), ("—", "Dangasa")]
    assert [(r[0], r[1]) for r in sheet(get(fmt="xlsx", group="B1"))[1:]] == [(1, "Teng_b"), ("—", "Dangasa")]
    assert get(fmt="pdf").content.startswith(b"%PDF") and get(fmt="docx").content.startswith(b"PK")
    assert get(fmt="exe").status_code == 422
    assert client.get("/api/teacher/students/export", headers=people[0][0]).status_code == 403


def test_teacher_questions_are_separate_from_the_platform_bank(client, main, T):
    a, A = center(client, T, "Savol markazi", "savol_admin")
    K = teacher(client, A, "Savolchi", "Kimyo")
    q = {"subject": "Kimyo", "topic": "Metallar", "prompt": "Ustoz savoli?", "options": ["a", "b"], "answer": "A"}
    i = client.post("/api/teacher/questions", json=q, headers=K).json()["id"]
    get = lambda owner: client.get("/api/teacher/questions", params={"owner": owner, "subject": "Kimyo"}, headers=K).json()
    mine, base = get("teacher"), get("base")
    assert [(x["id"], x["origin"]) for x in mine["questions"]] == [(i, "O‘qituvchi savoli: Savolchi")]
    assert i not in {x["id"] for x in base["questions"]} and all(x["center_id"] is None for x in base["questions"])
    assert mine["owners"] == base["owners"] == {"teacher": 1, "base": len(base["questions"])}


def test_corrected_topic_lesson_replaces_the_ai_one_once(client, main):
    with main.db() as c:
        get = lambda: c.execute("SELECT lesson FROM topic_lessons WHERE subject='Rus tili' AND key='orfografiya'").fetchone()
        x = main.json.loads(get()["lesson"])
        assert len(x["steps"]) == 8 and len(x["words"]) >= 8 and "нести" not in str(x)
        assert all(len(set(q["options"])) == 4 and 0 <= q["answer"] < 4 for q in x["quiz"])
        assert all(s["board"] and len(s["say"]) <= 1000 for s in x["steps"])
        c.execute("DELETE FROM meta WHERE key='topic_lessons_v1'")
        c.execute("UPDATE topic_lessons SET lesson='{}' WHERE key='orfografiya'")
        main.migrate_topic_lessons(c)
        assert main.json.loads(get()["lesson"]) == x
        c.execute("UPDATE topic_lessons SET lesson='{}' WHERE key='orfografiya'")
        main.migrate_topic_lessons(c)
        assert get()["lesson"] == "{}"
        c.execute("UPDATE topic_lessons SET lesson=? WHERE key='orfografiya'", (main.json.dumps(x, ensure_ascii=False),))
    assert lessons.topic_key("Orfografiya") == "orfografiya"
