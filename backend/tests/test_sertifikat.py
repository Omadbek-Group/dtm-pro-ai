"""Sertifikat imtihonlari: rasmiy tuzilish, 75 ballik hisob, qayta topshirganda boshqa savollar, Speaking qismi."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, all_qids, answer_key, client, main  # noqa: F401,E402

import autograde  # noqa: E402
import exams  # noqa: E402
import sertifikat  # noqa: E402
import speaking  # noqa: E402
import yozma  # noqa: E402

FANLAR = sorted(sertifikat.FANLAR)
TILLAR = ["Ingliz tili", "Nemis tili", "Turk tili", "Arab tili"]      # xitoy va koreys tilida faqat HSK va TOPIK: test_daraja.py


def start(client, S, **body):
    r = client.post("/api/attempts/start", json=body, headers=S)
    assert r.status_code == 200, r.text
    return r.json()


def submit(client, S, a, answers=None, writings=None):
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": answers or {}, "writings": writings or {}}, headers=S)
    assert r.status_code == 200, r.text
    return r.json()


def test_bank_is_complete():
    """Har qismda kamida ikki variant, javob harfi ro‘yxatda bor, so‘zlovchi ismi o‘chirilganda matn yo‘qolmaydi."""
    for name, subject in sertifikat.FILES.items():
        parts: dict = {}
        for p in sertifikat.load(name):
            parts.setdefault(p["part"], []).append(p)
            for q in p["questions"]:
                assert q["answer"], q
                if q["qtype"] == "mcq":
                    assert ord(q["answer"]) - 65 < len(q["options"]) == len(set(q["options"])), q
        assert all(len(v) >= 2 and len({len(p["questions"]) for p in v}) == 1 for v in parts.values()), name
        need = {"listening": 35, "reading": 35} if subject in sertifikat.LANG_CODE else {
            sec: n for _, sec, n in sertifikat.FANLAR[subject][1] if sec not in ("yopiq", "yozma")}
        for sec, n in need.items():
            # ochiq topshiriqda a) va b) bo‘lishi mumkin: savol emas, topshiriq sanaladi
            assert sum(1 if sec == "ochiq" else len(v[0]["questions"]) for v in parts.values() if v[0]["section"] == sec) == n, (name, sec)
    body = "主持人：你好。\n今天我想谈一个和每个人都有关系的话题：环境。\nFrau Keller: Guten Tag."
    assert sertifikat.voice_chunks(body) == ["你好。\n今天我想谈一个和每个人都有关系的话题：环境。\nGuten Tag."]
    long = "Speaker: " + " ".join(f"This is sentence number {i}." for i in range(60))      # bitta uzun qator ham xizmat chegarasiga sig‘adi
    cut = sertifikat.voice_chunks(long)
    assert len(cut) > 1 and max(map(len, cut)) <= 900 and "Speaker: " + " ".join(cut) == long


def test_model_solutions_get_full_marks():
    for subject, tasks in yozma.MASALA.items():
        assert sum(ball for ball, _ in tasks.values()) == 75
        for ball, items in tasks.values():
            for prompt, keys, solution in items:
                assert autograde.check_points(solution, keys)["points"] == ball == sum(k[0] for k in keys)
                assert autograde.check_points("bilmayman", keys)["points"] == 0
    assert autograde.check_points("n = 0,5 mol", [(5, "b", "5mol")])["points"] == 0      # 0,5 ichidagi 5 hisoblanmaydi


@pytest.mark.parametrize("subject", FANLAR)
def test_subject_layout_and_retake(client, main, S, subject):
    a = start(client, S, kind="subject", subject=subject)
    minutes, layout = sertifikat.FANLAR[subject]
    test_part = [x for x in layout if x[1] != "yozma"]
    assert [b["name"] for b in a["blocks"]] == [x[0] for x in test_part]
    assert len(a["blocks"][0]["questions"]) == layout[0][2] and all(q["qtype"] == "mcq" for q in a["blocks"][0]["questions"])
    assert (main.parse_ts(a["deadline"]) - main.parse_ts(a["started_at"])).total_seconds() == minutes * 60
    written = [x for x in layout if x[1] == "yozma"]
    assert len(a["writing_tasks"]) == (written[0][2] if written else 0)
    assert not any({"keys", "yechim"} & set(t) for t in a["writing_tasks"])
    match = next(b for b in a["blocks"] if b["section"] == "moslash")["questions"]
    if subject != "Huquqshunoslik":      # huquqda 33–35 bitta vaziyat bo‘yicha oddiy savollar
        assert match[0]["options"] == match[1]["options"] == match[2]["options"]      # umumiy ro‘yxat bir xil tartibda
    right = submit(client, S, a, answer_key(main, a), {t["key"]: solution(a, t) for t in a["writing_tasks"]})
    assert right["correct"] == right["total"] and right["rasch"]["ball"] == 75
    if subject not in sertifikat.ESSELI:
        assert right["percent"] == 100 and right["level"] == "A+"
    b = start(client, S, kind="subject", subject=subject)
    assert not set(all_qids(a)) & set(all_qids(b)), "qayta topshirganda savollar takrorlandi"
    assert not {t["prompt"] for t in a["writing_tasks"]} & {t["prompt"] for t in b["writing_tasks"]}
    empty = submit(client, S, b)
    assert empty["percent"] < 10 and empty["level"] == "Sertifikatsiz"


def solution(a, t):
    items = yozma.MASALA.get(a["subject"], {}).get(int(t["key"][1:]) if t["key"][1:].isdigit() else 0, (0, []))[1]
    return next((y for p, _, y in items if p == t["prompt"]), "Menimcha, har ikki fikr ham o‘rinli. " * 40)


@pytest.mark.parametrize("subject", TILLAR)
def test_language_layout_and_retake(client, main, S, subject):
    a = start(client, S, kind="cefr", subject=subject)
    assert a["title"] == f"Multilevel · {subject}"
    assert [b["name"] for b in a["blocks"]] == list(sertifikat.SKILLS[subject][:2])
    assert [len(b["questions"]) for b in a["blocks"]] == [35, 35] and [t["key"] for t in a["writing_tasks"]] == ["t11", "t12", "t2"]
    assert (main.parse_ts(a["deadline"]) - main.parse_ts(a["started_at"])).total_seconds() == 165 * 60
    r = submit(client, S, a, answer_key(main, a))
    assert [x["ball"] for x in r["breakdown"]] == [75, 75, 0] and r["percent"] == round(50 / 0.75, 2) and r["level"] == "B1"
    b = start(client, S, kind="cefr", subject=subject)
    assert not set(all_qids(a)) & set(all_qids(b))
    assert not {t["prompt"] for t in a["writing_tasks"]} & {t["prompt"] for t in b["writing_tasks"]}


def test_kimyo_va_biologiyada_yozma_qism_80_daqiqa():
    for subject in ("Kimyo", "Biologiya"):
        assert {b["part"]: b["minutes"] for b in sertifikat.bolimlar(subject)}["writing"] == 80
        assert sum(b["minutes"] for b in sertifikat.bolimlar(subject)) == 180
    assert {b["part"]: b["minutes"] for b in sertifikat.bolimlar("Ona tili")}["writing"] == 60


def test_score_tables():
    assert [sertifikat.skill_ball(n, 35) for n in (0, 10, 18, 28, 35)] == [0, 38, 51, 65, 75]
    for ball, grade in ((70, "A+"), (65, "A"), (60, "B+"), (55, "B"), (50, "C+"), (46, "C"), (45.9, "Sertifikatsiz")):
        assert exams.cert_grade(sertifikat.percent(ball)) == grade
    for ball, level in ((65, "C1"), (51, "B2"), (38, "B1"), (37.9, "B1 dan past")):
        assert exams.cefr_level(sertifikat.percent(ball)) == level


def test_writing_grade_updates_certificate(client, main, S, T):
    a = start(client, S, kind="subject", subject="Kimyo")
    r = submit(client, S, a, answer_key(main, a), {"y41": "bilmayman"})
    assert r["percent"] == 50 and r["writing_tasks"][0]["yechim"]
    w = next(x for x in client.get("/api/writings", headers=T).json() if x["attempt_id"] == a["id"])
    assert w["subject"].startswith("Kimyo")
    client.post(f"/api/writings/{w['id']}/grade", json={"score": 100}, headers=T)
    assert client.get(f"/api/attempts/{a['id']}", headers=S).json()["percent"] == round((75 + 25) / 2 / 0.75, 2)


def test_speaking_is_fourth_skill(client, main, S, monkeypatch):
    monkeypatch.setattr(speaking, "SECRET", "test-kalit")
    parts = [{"part": p, "score": m, "comment": "yaxshi"} for p, m in speaking.MAX_RAW.items()]
    monkeypatch.setattr(speaking, "api", lambda path, payload, timeout: json.dumps(
        {"parts": parts, "answers": ["ja"] * 8, "tips": [], "mistakes": []}).encode())
    a = start(client, S, kind="cefr", subject="Nemis tili")
    body = {"lang": "de", "attempt_id": a["id"]}
    assert client.post("/api/speaking/start", json=body, headers=S).status_code == 400      # avval imtihon topshirilsin
    r = submit(client, S, a, answer_key(main, a))
    assert r["speaking"] == {"enabled": True, "done": False, "lang": "de", "level": ""}
    assert client.post("/api/speaking/start", json={**body, "lang": "en"}, headers=S).status_code == 400
    sp = client.post("/api/speaking/start", json=body, headers=S).json()
    answers = [{"mime": "audio/webm", "data": "AAAA"}] * len(sp["tasks"])
    assert client.post(f"/api/speaking/{sp['id']}/submit", json={"answers": answers}, headers=S).status_code == 200
    r = client.get(f"/api/attempts/{a['id']}", headers=S).json()
    assert r["breakdown"][-1]["name"] == "Sprechen" and r["breakdown"][-1]["ball"] == 75
    assert r["percent"] == 75 and r["level"] == "B2" and r["speaking"]["done"]      # (75 + 75 + 0 + 75) / 4 = 56,25
    assert client.post("/api/speaking/start", json=body, headers=S).status_code == 409


def test_listening_voice_only_for_own_exam(client, main, S, T, monkeypatch):
    monkeypatch.setattr(speaking, "SECRET", "test-kalit")
    monkeypatch.setattr(speaking, "voice", lambda lang, text: f"{lang}:{text}".encode())
    a = start(client, S, kind="cefr", subject="Nemis tili", part="listening")
    p = next(iter(a["passages"].values()))
    assert p["lang"] == "de" and p["voices"] >= 1
    url = f"/api/attempts/{a['id']}/voice/{p['id']}/"
    tayyor = client.get(url + "0", headers=S).json()["name"]      # oldindan yozilgani bor: AI ga murojaat yo‘q
    assert tayyor.endswith(".mp3") and client.get("/api/media/" + tayyor).status_code == 200
    monkeypatch.setattr(sertifikat, "voice_file", lambda lang, text: "")      # yozuvi yo‘q matnni AI o‘qiydi
    assert client.get(url + "0", headers=S).json()["name"].endswith(".wav")
    assert client.get(url + "99", headers=S).status_code == 404 and client.get(url + "0", headers=T).status_code == 403
    with main.db() as c:
        other = c.execute("SELECT id FROM passages WHERE section='listening' AND subject='Xitoy tili'").fetchone()[0]
    assert client.get(f"/api/attempts/{a['id']}/voice/{other}/0", headers=S).status_code == 404


def test_language_mock(client, main, T):
    body = {"title": "Nemis tili mock", "kind": "cefr", "subject": "Nemis tili", "starts_at": "2026-01-01T00:00",
            "ends_at": "2099-01-01T00:00", "results_at": "2099-01-01T00:00", "price": 0}
    m = client.post("/api/teacher/mocks", json=body, headers=T).json()
    assert m["subjects"] == ["Nemis tili"] and m["duration"] == 165
    m = client.post("/api/teacher/mocks", json={**body, "kind": "subject", "subject": "Tarix"}, headers=T).json()
    assert m["duration"] == 90


@pytest.mark.parametrize("subject", FANLAR)
def test_subject_parts_can_be_taken_separately(client, main, S, subject):
    """Har qism alohida topshiriladi: savollar soni e’lon qilinganidek, qismlar yig‘indisi to‘liq imtihonga teng."""
    total, blocks = sertifikat.FANLAR[subject]
    parts = sertifikat.bolimlar(subject)
    assert sum(p["count"] for p in parts) == sum(n for *_, n in blocks) and abs(sum(p["minutes"] for p in parts) - total) <= 5
    for p in parts:
        a = start(client, S, kind="subject", subject=subject, part=p["part"])
        asked = sum(len(b["questions"]) for b in a["blocks"])
        if p["part"] == "ochiq":      # a) va b) javobi bor topshiriq bitta sanaladi
            asked = len({q["passage_id"] for b in a["blocks"] for q in b["questions"]})
        assert (len(a["writing_tasks"]), asked) == ((p["count"], 0) if p["part"] == "writing" else (0, p["count"]))
        assert a["title"].endswith(p["name"])
        res = submit(client, S, a, answer_key(main, a) if asked else {}, {t["key"]: "Yechim. " * 60 for t in a["writing_tasks"]})
        assert subject in client.get("/api/me/attempts", headers=S).json()[0]["subjects"]
        assert res["status"] == "submitted" and (res["percent"] > 60 or not asked)
    assert start(client, S, kind="subject", subject=subject)["part"] == "full"


def test_sheet_matches_real_certificate():
    """Haqiqiy sertifikat (Biologiya, 27.10.2026): test 48,7, yozma 66,74 → 57,72 ball, 88,8 %, B."""
    assert exams.varaqa(48.7, 66.74) == {"ball": 57.72, "foiz": 88.8, "daraja": "B", "test": 48.7, "yozma": 66.74}
    assert exams.varaqa(53.2, None)["foiz"] == 81.8 and exams.varaqa(53.2, None)["daraja"] == "C+"
    assert exams.varaqa(75, 70)["foiz"] == 100
    assert exams.foiz("dtm", 70.9) == 70.9 and exams.foiz("subject", None) is None


@pytest.mark.parametrize("subject", FANLAR)
def test_sheet_for_every_subject(client, main, S, subject):
    a = start(client, S, kind="subject", subject=subject)
    r = submit(client, S, a, answer_key(main, a))
    v, written = r["varaqa"], bool(a["writing_tasks"])
    assert v["yozma_bor"] == written and v["qoshilgan"] is None
    assert v["test"] == 75 and v["yozma"] == (0 if written else None)
    assert v["ball"] == (37.5 if written else 75) and v["daraja"] == r["level"]
    row = next(x for x in client.get("/api/me/attempts", headers=S).json() if x["id"] == a["id"])
    assert row["foiz"] == v["foiz"] == (57.7 if written else 100)


def test_sheet_joins_separately_taken_parts(client, main, S):
    """Test va yozma qism alohida topshirilsa, varaqada ikkalasi birga chiqadi."""
    w = start(client, S, kind="subject", subject="Biologiya", part="writing")
    submit(client, S, w, writings={"y41": "Javob: 12"})
    written = 30.0
    with main.db() as c:                 # savol tasodifiy, taxminiy baho 0 chiqishi ham mumkin: ball aniq qo‘yiladi
        c.execute("UPDATE attempts SET percent=40 WHERE id=?", (w["id"],))
    t = start(client, S, kind="subject", subject="Biologiya", part="test")
    v = submit(client, S, t, answer_key(main, t))["varaqa"]
    assert v["qoshilgan"] == "writing" and v["yozma"] == written and v["test"] == 75
    assert v["ball"] == round((75 + written) / 2, 2)


def test_sheet_ignores_empty_other_part(client, main, S):
    """Bo‘sh topshirilgan (0 ball) yozma ish test natijasini pastga tortmaydi."""
    w = start(client, S, kind="subject", subject="Biologiya", part="writing")
    submit(client, S, w)
    with main.db() as c:
        c.execute("UPDATE attempts SET percent=0 WHERE id=?", (w["id"],))
    t = start(client, S, kind="subject", subject="Biologiya", part="test")
    v = submit(client, S, t, answer_key(main, t))["varaqa"]
    assert v["qoshilgan"] is None and v["yozma"] is None and v["ball"] == 75


def test_new_exams_reach_a_database_made_before_them(client, main):
    """Jonli bazada eski to‘plam bor: yangi fanlar bir marta qo‘shiladi, eskisi takrorlanmaydi."""
    with main.db() as c:
        count = lambda s: c.execute("SELECT COUNT(*) FROM passages WHERE subject=? AND source=?", (s, sertifikat.SOURCE)).fetchone()[0]
        old, new = count("Fizika"), count("Turk tili")
        assert old and new
        c.execute("DELETE FROM passages WHERE subject='Turk tili'")
        c.execute("DELETE FROM meta WHERE key='bank_sert_v2'")
        main.migrate_sert_bank(c)
        assert (count("Fizika"), count("Turk tili")) == (old, new)
        first, second = (len(sertifikat.load(n)) for n in ("fizika", "fizika2"))      # 2027-yil yanvar: ikkinchi to‘plam birinchisiga qo‘shiladi
        assert second and old == first + second
        c.execute("DELETE FROM passages WHERE id IN (SELECT id FROM passages WHERE subject='Fizika' AND source=? ORDER BY id DESC LIMIT ?)", (sertifikat.SOURCE, second))
        c.execute("DELETE FROM meta WHERE key='bank_sert_v3'")
        main.migrate_sert_bank(c)
        assert count("Fizika") == old
        main.migrate_sert_bank(c)
        assert count("Turk tili") == new
        c.rollback()


@pytest.mark.parametrize("lang, text", [
    ("tr", "Bence telefon derste yasak olmalı, çünkü dikkati dağıtır. Ayrıca öğrenciler birbirleriyle daha az konuşur."),
    ("ar", "في رأيي يجب منعُ الهاتف في الدرس، لأن الهاتف يشتت الانتباه. لذلك يتعلم الطلاب أفضل."),
    ("ko", "제 생각에는 휴대 전화를 금지해야 합니다. 그래서 학생들이 수업에 더 집중할 수 있습니다."),
    ("ru", "На мой взгляд, книга нужна каждому, потому что она учит думать. Поэтому я читаю каждый день.")])
def test_essay_grader_knows_the_language(lang, text):
    r = autograde.analyze(text, 10, text, lang)
    assert r["lang"] == lang and r["stats"]["linkers"] >= 2
    assert not any("bosh harf" in t for t in r["tips"])


def test_fan_savollarining_mavzusi_rasmiy_bolimga_tushadi():
    """Bo‘limi yo‘q mavzudagi savol imtihonga deyarli tushmaydi va manbasi ham ko‘rinmaydi."""
    import bank_sert_yangi
    import spets
    mavzular = {(s, t) for s, t, *_ in bank_sert_yangi.rows()}
    mavzular |= {(p["subject"], p["topic"]) for n in sertifikat.FILES if n not in sertifikat.TF for p in sertifikat.load(n) if not p["part"].startswith("R")}
    assert [m for m in mavzular if not spets.section("cert", *m)] == []
