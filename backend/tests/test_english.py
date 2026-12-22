"""IELTS / CEFR: Listening, Reading, Writing, avtomatik taxmin, yozma ish fayllari, fan o‘qituvchisi doirasi."""
import base64
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, all_qids, answer_key, client, login, main  # noqa: F401,E402

import autograde  # noqa: E402
import english  # noqa: E402
import exams  # noqa: E402

GOOD = """Some people argue that university education should be free for everyone, while others believe students should pay for it themselves. In this essay I will discuss both views before giving my own opinion.

On the one hand, free higher education gives every talented young person the opportunity to study, regardless of their family's income. Moreover, a country with more graduates usually has a stronger economy, because educated workers are more productive and innovative.

On the other hand, universities are expensive to run, and if tuition is free, the cost must be paid through taxes. Furthermore, students who pay for their studies may value their education more and work harder.

In conclusion, although paying fees can encourage responsibility, I believe that free university education is a better investment for society, because it rewards ability rather than wealth."""


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def teacher(client, T, username, subject):
    body = {"name": username, "username": username, "password": "Parol12345", "subject": subject}
    assert client.post("/api/admin/teachers", json=body, headers=T).status_code == 200
    return login(client, username, "Parol12345")


def test_ielts_bands_and_rounding():
    assert exams.ielts_band("listening", 40, 40) == 9 and exams.ielts_band("reading", 0, 40) == 0
    assert exams.ielts_band("listening", 30, 40) == 7 and exams.ielts_band("reading", 13, 13) == 9
    assert exams.ielts_round(6.25) == 6.5 and exams.ielts_round(6.75) == 7 and exams.ielts_round(6.1) == 6
    assert exams.ielts_overall([9, 9, 6.5]) == 8.0
    assert exams.text_ok("  HARTLEY.", "Hartley") and exams.text_ok("Forty-Two", "42|forty-two")
    assert not exams.text_ok("", "x")


def test_autograde_ranks_good_above_bad():
    good = autograde.analyze(GOOD, 250, english.IELTS_TASK2[0])
    bad = autograde.analyze("i think university should free because it is good. people like free.", 250)
    assert good["band"] > bad["band"] and bad["band"] <= 4
    assert {c["key"] for c in good["criteria"]} == {"TR", "CC", "LR", "GRA"} and good["stats"]["paragraphs"] == 4
    assert any("so‘z" in t for t in bad["tips"])
    uz = autograde.analyze("Mening sevimli kasbim shifokorlik. Chunki shifokorlar odamlarga yordam beradi. "
                           "Bundan tashqari, bu kasb juda sharafli.", 120)
    assert uz["lang"] == "uz" and uz["score"] > 0
    assert autograde.analyze("two words", 150) is None


def test_ielts_full_flow_with_teacher_bands(client, main, S, T):
    f = client.get("/api/formats").json()["ielts"]
    assert f["available"] and f["listening"] >= 10 and f["reading"] >= 10
    att = client.post("/api/attempts/start", json={"kind": "ielts", "subject": "general"}, headers=S).json()
    assert [b["name"] for b in att["blocks"]] == ["Listening", "Reading"]
    assert att["title"] == "IELTS · General Training"
    tasks = att["writing_tasks"]
    assert [t["key"] for t in tasks] == ["t1", "t2"] and "letter" in tasks[0]["prompt"].lower()
    lis = [p for p in att["passages"].values() if p["section"] == "listening"]
    assert lis and all(p["body"] for p in lis)                 # audio yo‘q — brauzer skriptni o‘qiydi
    assert any(q["qtype"] == "text" for b in att["blocks"] for q in b["questions"])
    key = answer_key(main, att)
    answers = {str(i): key[str(i)] for i in all_qids(att)}
    first_text = next(q["id"] for q in att["blocks"][0]["questions"] if q["qtype"] == "text")
    answers[str(first_text)] = "  " + answers[str(first_text)].upper() + "."   # katta harf, nuqta — baribir to‘g‘ri
    r = client.post(f"/api/attempts/{att['id']}/submit",
                    json={"answers": answers, "writings": {"t1": GOOD, "t2": GOOD}}, headers=S).json()
    bands = {b["name"]: b for b in r["breakdown"]}
    assert bands["Listening"]["band"] == 9 and bands["Reading"]["band"] == 9
    assert bands["Writing"]["auto"] is True and len(r["writings"]) == 2
    assert r["max_score"] == 9 and r["score"] == exams.ielts_overall([9, 9, bands["Writing"]["band"]])
    # o‘qituvchi band qo‘yadi: Task 1 = 6, Task 2 = 7 → Writing (6 + 2·7)/3 = 6.67 → 6.5; umumiy (9+9+6.5)/3 → 8.0
    ws = {w["task"]: w for w in client.get("/api/writings", headers=T).json() if w["kind"] == "ielts"}
    assert client.post(f"/api/writings/{ws['t1']['id']}/grade", json={"band": 6}, headers=T).status_code == 200
    assert client.post(f"/api/writings/{ws['t2']['id']}/grade", json={"band": 7, "feedback": "ok"}, headers=T).status_code == 200
    r2 = client.get(f"/api/attempts/{att['id']}", headers=S).json()
    wb = next(b for b in r2["breakdown"] if b["name"] == "Writing")
    assert wb["band"] == 6.5 and wb["auto"] is False and r2["score"] == 8.0 and r2["level"] == "8.0"
    assert all(p.get("body") for p in r2["passages"].values())   # natijada skript ham ko‘rinadi


def test_english_teacher_manages_passages_and_ielts_mocks(client, main, S, T):
    E = teacher(client, T, "eng_ustoz", "Ingliz tili")
    K = teacher(client, T, "kim_ustoz", "Kimyo")
    body = {"section": "reading", "title": "Test passage", "level": "B1",
            "body": "Tashkent is the capital of Uzbekistan. It is a large and modern city with a long history.",
            "questions": [{"qtype": "mcq", "prompt": "Tashkent is…", "options": ["a village", "the capital"], "answer": "B"},
                          {"qtype": "text", "prompt": "Tashkent is the ______ of Uzbekistan.", "answer": "capital"}]}
    assert client.post("/api/teacher/passages", json=body, headers=K).status_code == 403
    r = client.post("/api/teacher/passages", json=body, headers=E)
    assert r.status_code == 200, r.text
    pid = r.json()["id"]
    bad = {**body, "questions": [{"qtype": "mcq", "prompt": "x", "options": ["a", "b"], "answer": "D"}]}
    assert client.post("/api/teacher/passages", json=bad, headers=E).status_code == 422
    lst = client.get("/api/teacher/passages", headers=E).json()
    assert any(p["id"] == pid and len(p["questions"]) == 2 for p in lst)
    # matn savollari oddiy savollar bazasida va DTM hisobida ko‘rinmaydi
    assert all(q["passage_id"] is None for q in client.get("/api/teacher/questions", headers=T).json()["questions"])
    audio = client.post("/api/teacher/audio", json={"filename": "part1.mp3", "data": b64(b"ID3" + b"\0" * 64)}, headers=E)
    assert audio.status_code == 200 and audio.json()["name"].endswith(".mp3")
    assert client.get("/api/media/" + audio.json()["name"]).status_code == 200
    assert client.post("/api/teacher/audio", json={"filename": "x.exe", "data": b64(b"MZ")}, headers=E).status_code == 422
    assert client.delete(f"/api/teacher/passages/{pid}", headers=E).status_code == 200
    mock = {"title": "IELTS Mock", "kind": "ielts", "subject": "academic", "starts_at": "2026-01-01T09:00",
            "ends_at": "2026-01-02T09:00", "results_at": "2026-01-03T09:00"}
    assert client.post("/api/teacher/mocks", json=mock, headers=K).status_code == 403
    m = client.post("/api/teacher/mocks", json=mock, headers=E)
    assert m.status_code == 200 and m.json()["subject"] == "academic"


def test_free_writing_with_files_and_auto_estimate(client, main, S, T):
    import docx
    import pymupdf

    d = docx.Document()
    for para in GOOD.split("\n\n"):
        d.add_paragraph(para)
    buf = io.BytesIO()
    d.save(buf)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 30), False)
    pix.clear_with(200)
    files = [{"filename": "insho.docx", "data": b64(buf.getvalue())},
             {"filename": "qolyozma.jpg", "data": b64(pix.tobytes("png"))}]
    r = client.post("/api/writings", json={"subject": "Ingliz tili", "title": "Free university education",
                                           "files": files}, headers=S)
    assert r.status_code == 200, r.text
    assert r.json()["auto"]["score"] > 50 and "Taxminiy ball" in r.json()["message"]
    mine = client.get("/api/writings", headers=S).json()[0]
    assert "university" in mine["body"] and len(mine["files"]) == 1 and mine["auto"]["band"] > 0
    assert client.get("/api/media/" + mine["files"][0]).status_code == 403     # ochiq havola bilan ko‘rinmaydi
    assert client.get(mine["file_urls"][0]).status_code == 200
    # faqat rasm — taxmin yo‘q, o‘qituvchi tekshiradi
    r2 = client.post("/api/writings", json={"subject": "Ona tili", "title": "Insho", "files": files[1:]}, headers=S).json()
    assert r2["auto"] is None and "o‘qituvchi" in r2["message"]
    assert client.post("/api/writings", json={"subject": "Ona tili", "title": "Bo‘sh"}, headers=S).status_code == 422
    # o‘qituvchi ro‘yxatida avtomatik taxmin ham ko‘rinadi
    tw = [w for w in client.get("/api/writings", headers=T).json() if w["subject"] == "Ingliz tili"][0]
    assert tw["auto"]["criteria"] and tw["auto_score"] == r.json()["auto"]["score"]


def test_subject_teacher_sees_only_own_students(client, main, S, T):
    K = teacher(client, T, "kim2", "Kimyo")
    client.post("/api/auth/register", json={"name": "Boshqa O‘quvchi", "username": "boshqa", "password": "parol2026"})
    S2 = login(client, "boshqa", "parol2026")
    a = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=S).json()
    client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S)
    b = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Biologiya"}, headers=S2).json()
    client.post(f"/api/attempts/{b['id']}/submit", json={"answers": {}}, headers=S2)
    names = [s["username"] for s in client.get("/api/teacher/students", headers=K).json()]
    assert names == ["student"]
    assert {s["username"] for s in client.get("/api/teacher/students", headers=T).json()} >= {"student", "boshqa"}
