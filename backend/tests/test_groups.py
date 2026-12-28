"""Rasmiy dastur ulushi, savol manbasi va guruh bo‘yicha tahlil."""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, answer_key, client, login, main  # noqa: F401,E402

import bank_dtm  # noqa: E402
import exams  # noqa: E402
import guruh  # noqa: E402
import spets  # noqa: E402

NEW = bank_dtm.rows(bank_dtm.SPETS_BY_SUBJECT)


def sections(c, ids, profile, subject):
    return Counter(spets.section(profile, subject, r[0]) for r in c.execute(
        f"SELECT topic FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids))


def test_new_bank_is_valid_unique_and_every_topic_is_in_the_program():
    every = NEW + bank_dtm.rows() + bank_dtm.cert_rows()
    assert len(NEW) >= 270
    assert len({(s, p) for s, _, p, *_ in every}) == len(every)
    for s, t, p, o, a, _ in every:
        assert len(o) == 4 == len(set(o)) and a in "ABCD", p
        assert t in spets._KNOWN[s] or t in ("Inversion", "Subjunctive"), (s, t)      # bu ikkisi dasturda yo‘q, arxivda


def test_quotas_always_sum_to_n():
    for secs in spets.PROFILES.values():
        for n in range(0, 46):
            q = spets._quotas([w for _, w, _ in secs], n)
            assert sum(q) == n and min(q) >= 0


def test_exam_follows_official_distribution(client, main):
    with main.db() as c:
        for _ in range(3):
            b = exams.build_blocks(c, "dtm", "Kimyo|Biologiya", None)
            assert sections(c, b[1]["question_ids"], "majburiy", "Matematika") == {
                "Sonlar va amallar": 4, "Foiz, proporsiya va tenglama": 3, "Geometriya": 3}
            assert sections(c, b[0]["question_ids"], "majburiy", "Ona tili") == {
                "Imlo va tinish belgilari": 4, "Leksikologiya va uslubiyat": 4, "Grammatika": 2}
            assert sections(c, b[3]["question_ids"], "dtm", "Kimyo") == {
                    "Umumiy kimyo": 12, "Anorganik kimyo": 9, "Organik kimyo": 5, "Amaliy mashg‘ulot": 4}
        ids = exams.build_blocks(c, "subject", None, "Kimyo")[0]["question_ids"]
        assert sections(c, ids, "cert", "Kimyo")["Kimyoviy tahlil"] == 3


def test_teacher_questions_with_own_topics_still_appear():
    rows = [(i, "Sonlar") for i in range(50)] + [(1000 + i, "O‘qituvchi mavzusi") for i in range(50)]
    got = spets.pick(rows, 10, "majburiy", "Matematika")
    assert len(set(got)) == 10 and sum(i >= 1000 for i in got) == 5
    few = [(1, "Integral"), (2, "Sonlar"), (3, "Planimetriya")]          # kam bo‘lsa ham to‘ladi
    assert sorted(spets.pick(few, 10, "majburiy", "Matematika")) == [1, 2, 3]


def test_origin_is_shown_only_after_submit(client, main, S, T):
    a = client.post("/api/attempts/start", json={"kind": "dtm", "part": "majburiy"}, headers=S).json()
    assert "origin" not in a["blocks"][0]["questions"][0]
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S).json()
    assert all("Dastur:" in q["origin"] for b in r["blocks"] for q in b["questions"])
    assert r["sources"][0]["url"].startswith("https://")
    q = client.post("/api/teacher/questions", json={"subject": "Kimyo", "topic": "Metallar", "prompt": "Markaz savoli?",
                                                    "options": ["a", "b"], "answer": "A"}, headers=T).json()["id"]
    with main.db() as c:
        c.execute("UPDATE questions SET center_id=1 WHERE id=?", (q,))
    d = client.get("/api/teacher/questions?subject=Kimyo", headers=T).json()
    assert next(x for x in d["questions"] if x["id"] == q)["origin"].startswith("O‘qituvchi savoli: ")
    assert [p["title"] for p in d["programs"]] == ["DTM: mutaxassislik", "Milliy sertifikat"]
    assert [s["percent"] for s in d["programs"][0]["sections"]] == [40, 30, 17, 13]      # rasmiy tafsilot: 12, 9, 5, 4 savol


def make(client, admin_headers, name, center_id, group):
    r = client.post("/api/auth/register", json={"name": name, "username": name.lower(), "password": "Guruh-2026x", "group_name": group})
    h = {"Authorization": "Bearer " + r.json()["token"]}
    client.put("/api/me/choice", json={"subject": "Kimyo", "center_id": center_id}, headers=h)
    return h, r.json()["user"]["id"]


def take(client, main, h, right):
    a = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": "Kimyo"}, headers=h).json()
    key = answer_key(main, a)
    ids = [str(q["id"]) for b in a["blocks"] for q in b["questions"]]
    return client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {i: key[i] for i in ids[:right]}}, headers=h).json()


def center(client, T, name, admin):
    r = client.post("/api/admin/centers", json={"name": name, "city": "", "admin_name": admin, "admin_username": admin,
                                                "admin_password": "markaz-parol-1"}, headers=T).json()
    return r["id"], login(client, admin, "markaz-parol-1")


def test_group_report_numbers_scope_and_group_edit(client, main, T):
    a, A = center(client, T, "Guruh markazi", "guruh_admin")
    b, B = center(client, T, "Begona markaz", "begona_admin")
    ali, ali_id = make(client, T, "Ali_bir", a, "11-a")
    vali, vali_id = make(client, T, "Vali_ikki", a, "11 - A")          # yozilishi boshqa, guruh bitta
    sami, sami_id = make(client, T, "Sami_uch", a, "")
    other, _ = make(client, T, "Begona_bir", b, "11-A")
    take(client, main, ali, 15); take(client, main, ali, 30)
    take(client, main, vali, 6)
    take(client, main, other, 0)

    d = client.get("/api/teacher/groups", params={"group": "11-A"}, headers=A).json()
    g = d["groups"][0]
    assert g["name"] == "11-A" and g["students"] == 2 and g["attempts"] == 3
    assert g["avg"] == 47.5 and g["change"] == 50.0 and g["low"] == 1        # (75 + 20) / 2
    assert [x["name"] for x in d["groups"]] == ["11-A", guruh.NO_GROUP]
    s = d["selected"]
    assert [(p["name"], p["avg"]) for p in s["students"]] == [("Ali_bir", 75.0), ("Vali_ikki", 20.0)]
    assert s["subjects"] == [{"subject": "Kimyo", "percent": round(51 / 90 * 100, 1), "answers": 90}]
    assert s["topics"] == sorted(s["topics"], key=lambda t: (t["percent"], -t["answers"])) and s["topics"][0]["section"]
    assert client.get("/api/teacher/groups?kind=ielts&group=11-A", headers=A).json()["selected"]["subjects"] == []

    # dasturchi ikki markazning bir xil nomli guruhini alohida ko‘radi
    names = [x["name"] for x in client.get("/api/teacher/groups", headers=T).json()["groups"]]
    assert {"11-A (Guruh markazi)", "11-A (Begona markaz)"} <= set(names)

    # guruhni admin o‘zgartiradi, begona markaz va o‘quvchi o‘zgartira olmaydi
    url = f"/api/teacher/students/{sami_id}/group"
    assert client.put(url, json={"group_name": "x"}, headers=B).status_code == 404
    assert client.put(url, json={"group_name": "x"}, headers=sami).status_code == 403
    assert client.put(url, json={"group_name": " 11-a "}, headers=A).json()["group_name"] == "11-A"
    d = client.get("/api/teacher/groups?group=11-A", headers=A).json()
    assert d["groups"][0]["students"] == 3 and d["selected"]["students"][-1]["avg"] is None

    # yuklab olinadigan faylda faqat shu guruh
    from io import BytesIO
    from openpyxl import load_workbook
    x = client.get("/api/teacher/results/export", params={"fmt": "xlsx", "group": "11-A"}, headers=A)
    logins = [r[2] for r in load_workbook(BytesIO(x.content)).active.iter_rows(min_row=5, values_only=True)]
    assert sorted(logins) == ["ali_bir", "ali_bir", "vali_ikki"]


def test_subject_teacher_sees_own_subject_only(client, main, T):
    a, A = center(client, T, "Fan markazi", "fan_admin")
    r = client.post("/api/admin/teachers", json={"name": "Kimyogar", "subject": "Kimyo"}, headers=A).json()
    K = login(client, r["username"], r["password"])
    h, sid = make(client, T, "Nodir_bir", a, "10-B")
    att = client.post("/api/attempts/start", json={"kind": "dtm", "pair": "Kimyo|Biologiya"}, headers=h).json()
    key = answer_key(main, att)
    kimyo = next(b for b in att["blocks"] if b["subject"] == "Kimyo")
    client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {str(q["id"]): key[str(q["id"])] for q in kimyo["questions"]}}, headers=h)
    s = client.get("/api/teacher/groups?group=10-B", headers=K).json()["selected"]
    assert s["students"][0]["avg"] == 100.0 and [x["subject"] for x in s["subjects"]] == ["Kimyo"]
    assert client.put(f"/api/teacher/students/{sid}/group", json={"group_name": "9-A"}, headers=K).status_code == 404
    with main.db() as c:
        c.execute("UPDATE users SET teacher_id=(SELECT id FROM users WHERE username=?) WHERE id=?", (r["username"], sid))
    assert client.put(f"/api/teacher/students/{sid}/group", json={"group_name": "9-A"}, headers=K).status_code == 200


def test_stats_work_after_writing_exam(client, S, T):
    a = client.post("/api/attempts/start", json={"kind": "ielts"}, headers=S).json()
    client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}, "writings": {"t1": "hello world " * 30}}, headers=S)
    assert client.get("/api/teacher/stats", headers=T).status_code == 200
    d = client.get("/api/teacher/groups", headers=T).json()
    assert client.get("/api/teacher/groups", params={"group": d["groups"][0]["name"]}, headers=T).status_code == 200


def test_new_bank_added_once_and_keeps_old_data(client, main):
    with main.db() as c:
        n = lambda: c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        before = n()
        main.migrate_spets_bank(c)
        assert n() == before
        c.execute("DELETE FROM questions WHERE source=?", (bank_dtm.SPETS_SOURCE,))
        c.execute("DELETE FROM meta WHERE key LIKE 'bank_spets_v%' OR key IN ('bank_fanlar_v1', 'bank_koreys_v1', 'bank_arab_v1', 'bank_turk_v1')")
        old = n()
        main.migrate_spets_bank(c)
        assert old < n() == before          # bazada bor savol ikkinchi marta qo‘shilmaydi
