"""AI ustoz: dars fayllari, ketma-ket ochilish, savol berish, uy vazifasi."""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import lessons  # noqa: E402
import speaking  # noqa: E402


@pytest.fixture()
def gapir(monkeypatch):
    calls = []

    def fake_api(path, payload, timeout):
        calls.append((path, payload))
        if path == "/api/tts":
            return b"RIFF" + payload["text"].encode()
        if path == "/api/lesson":
            step = {"say": "Salom", "board": [{"kind": "title", "text": "Osmos", "uz": ""}]}
            quiz = {"q": "Osmos nima?", "options": ["a", "b", "c", "d"], "answer": 2, "why": "Chunki"}
            return json.dumps({"fits": payload["title"] != "Futbol", "goal": "g", "steps": [step] * 5,
                               "words": [{"word": "osmos", "read": "", "uz": "suv"}] * 8, "quiz": [quiz] * 5}).encode()
        return json.dumps({"question": "Nega is?", "say": "Chunki u birlikda.",
                           "board": [{"kind": "example", "text": "He **is**", "uz": "U"}]}).encode()

    monkeypatch.setattr(speaking, "SECRET", "test-secret")
    monkeypatch.setattr(speaking, "api", fake_api)
    return calls


@pytest.mark.parametrize("lang", list(lessons.SUBJECTS))
def test_lesson_files_are_complete(lang):
    course = lessons.COURSES[lang]
    assert course
    for x in course:
        assert x["level"] and x["unit"] and x["title"] and x["goal"] and len(x["steps"]) >= 5 and len(x["words"]) >= 8
        assert all(s["say"] and len(s["say"]) <= 1000 and s["board"] for s in x["steps"])   # 1000: Gapir /api/tts chegarasi
        assert all(len(set(q["options"])) == 4 and 0 <= q["answer"] < 4 and q["why"] for q in x["quiz"])


def _study(client, S, subject):
    r = client.put("/api/me/subject", json={"subject": subject}, headers=S)
    assert r.status_code == 200 and r.json()["study_subject"] == subject
    return client.get("/api/lessons", headers=S).json()


def _right(lang, n):
    return [q["answer"] for q in lessons.get(lang, n)["quiz"]]


def test_path_opens_one_by_one(client, S, T, gapir):
    assert client.get("/api/lessons", headers=T).status_code == 403
    first = _study(client, S, "Ingliz tili")["lessons"]
    assert [x["open"] for x in first[:3]] == [True, False, False]
    assert client.get("/api/lessons/en/2", headers=S).status_code == 403
    assert client.get("/api/lessons/en/2/voice/0", headers=S).status_code == 403
    assert client.get("/api/lessons/en/99", headers=S).status_code == 404
    assert client.get("/api/lessons/xx/1", headers=S).status_code == 404

    body = client.get("/api/lessons/en/1", headers=S).json()
    assert all(set(q) == {"q", "options"} for q in body["quiz"])   # javoblar oldindan chiqib ketmasin
    url, right = "/api/lessons/en/1/finish", _right("en", 1)
    assert client.post(url, json={"answers": right[:2]}, headers=S).status_code == 422
    bad = client.post(url, json={"answers": [(a + 1) % 4 for a in right]}, headers=S).json()
    assert (bad["percent"], bad["passed"]) == (0, False)
    assert client.get("/api/lessons/en/2", headers=S).status_code == 403
    assert client.post(url, json={"answers": right}, headers=S).json()["passed"] is True
    assert client.get("/api/lessons/en/2", headers=S).status_code == 200
    client.post(url, json={"answers": [(a + 1) % 4 for a in right]}, headers=S)   # yomon qayta urinish yo‘lni yopmaydi
    assert client.get("/api/lessons", headers=S).json()["lessons"][0]["percent"] == 100


def test_voice_made_once(client, S, gapir):
    a = client.get("/api/lessons/de/1/voice/0", headers=S).json()
    assert client.get("/api/lessons/de/1/voice/0", headers=S).json() == a
    assert [p for p, _ in gapir] == ["/api/tts"]
    assert client.get("/api/lessons/de/1/voice/50", headers=S).status_code == 404


def test_ask_and_daily_limit(client, S, gapir, monkeypatch):
    url = "/api/lessons/en/1/ask"
    assert client.post(url, json={"step": 0}, headers=S).status_code == 422
    assert client.post(url, json={"step": 0, "mime": "text/html", "data": "QQ=="}, headers=S).status_code == 422
    r = client.post(url, json={"step": 1, "text": "Nega is?"}, headers=S).json()
    assert r["board"][0]["uz"] == "U" and gapir[-1][1]["text"] == "Nega is?" and gapir[-1][1]["board"]
    assert client.post(url, json={"step": 1, "mime": "audio/webm;codecs=opus", "data": "data:audio/webm;base64,QQ=="}, headers=S).status_code == 200
    assert gapir[-1][1]["audio"] == "QQ==" and gapir[-1][1]["mime"] == "audio/webm"
    # faqat ustoz aytgan matn ovozga aylanadi
    say = {"subject": "Ingliz tili", "text": r["say"], "sig": r["sig"]}
    assert client.post("/api/lessons/say", json=say, headers=S).status_code == 200
    assert client.post("/api/lessons/say", json={**say, "text": "boshqa matn"}, headers=S).status_code == 403
    assert client.post("/api/lessons/say", json={**say, "sig": "ё"}, headers=S).status_code == 403
    monkeypatch.setattr(lessons, "DAILY_ASKS", 2)
    assert client.post(url, json={"step": 1, "text": "yana"}, headers=S).status_code == 429


def test_bir_xil_savolga_bitta_sorov(client, S, gapir, monkeypatch):
    url = "/api/lessons/en/1/ask"
    first = client.post(url, json={"step": 1, "text": "Nega CO?"}, headers=S).json()
    monkeypatch.setattr(lessons, "DAILY_ASKS", 1)
    assert client.post(url, json={"step": 1, "text": " nega  CO"}, headers=S).json() == first      # tayyor javob, kunlik hisobga kirmaydi
    assert len(gapir) == 1
    monkeypatch.setattr(lessons, "DAILY_ASKS", 20)
    for body in ({"step": 1, "text": "Nega Co?"}, {"step": 0, "text": "Nega CO?"}):
        assert client.post(url, json=body, headers=S).status_code == 200
    assert len(gapir) == 3


def test_ovozli_savol_javobi_yozganlarga_tayyor(client, S, gapir):
    url = "/api/lessons/en/1/ask"
    spoken = client.post(url, json={"step": 2, "mime": "audio/webm", "data": "QQ=="}, headers=S).json()
    assert client.post(url, json={"step": 2, "text": "nega is"}, headers=S).json() == spoken      # soxta AI ovozni «Nega is?» deb eshitadi
    assert len(gapir) == 1


def test_birdan_berilgan_savol_bir_marta_sanaladi(client, S, gapir, monkeypatch):
    fast, url = speaking.api, "/api/lessons/en/1/ask"
    monkeypatch.setattr(speaking, "api", lambda *a, **k: (time.sleep(.3), fast(*a, **k))[1])
    monkeypatch.setattr(lessons, "DAILY_ASKS", 1)
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(lambda _: client.post(url, json={"step": 3, "text": "Misol keltiring"}, headers=S).status_code, range(5)))
    assert codes == [200] * 5 and len(gapir) == 1


def test_ochilmagan_darsga_token_ketmaydi(client, main, gapir, monkeypatch):
    monkeypatch.setattr(main.time, "sleep", lambda sec: None)
    main._warm_voices()
    said = {p["text"] for path, p in gapir}
    assert not said & {s["say"] for c in lessons.COURSES.values() for x in c for s in x["steps"]}


def test_birdan_kelgan_sorovlar_bitta_ovoz(client, main, gapir, monkeypatch):
    fast = speaking.api
    monkeypatch.setattr(speaking, "api", lambda *a, **k: (time.sleep(.3), fast(*a, **k))[1])
    with ThreadPoolExecutor(5) as pool:
        names = {r["name"] for r in pool.map(lambda _: main.ai_voice("en", "Bir vaqtda"), range(5))}
    assert len(names) == 1 and len(gapir) == 1


def test_eski_aksentli_til_ovozi_qayta_yoziladi(client, main, gapir):
    """Til ovozlari yangidan yoziladi, boshqa fanning tayyor ovozi esa o‘z joyida qoladi."""
    old = main.save_media(b"RIFFeski", "wav")
    with main.db() as c:
        for lang in ("ru", "Fizika"):
            key = "tts:" + main.hashlib.sha1(f"{lang}:Aksent".encode()).hexdigest()
            c.execute("INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)", (key, old))
    assert main.ai_voice("Fizika", "Aksent")["name"] == old and not gapir
    assert main.ai_voice("ru", "Aksent")["name"] != old and len(gapir) == 1


def test_ovoz_limitidan_qolgani(client, main):
    assert main.voice_quota_left() == 100
    with main.db() as c:
        data = main.ai_limit.load(c)
        main.ai_limit.save(c, {**data, "boots": {"a": {main.ai_limit.VOICE: {"requests": 6, "tokens": 0, "errors": 0, "limit": 10, "full": False}}}})
    assert main.voice_quota_left() == 40


def test_closed_without_secret(client, S, monkeypatch):
    monkeypatch.setattr(speaking, "SECRET", "")
    assert client.get("/api/lessons", headers=S).json()["enabled"] is False
    assert client.get("/api/lessons/en/1", headers=S).status_code == 503
    assert client.post("/api/lessons/say", json={"subject": "Kimyo", "text": "a", "sig": lessons.sign("Kimyo", "a")}, headers=S).status_code == 403


def test_everything_follows_the_subject(client, S, T, gapir):
    home = _study(client, S, "Biologiya")
    assert (home["subject"], home["code"], home["talk"], home["exam"]) == ("Biologiya", "bio", False, False)
    assert home["lessons"][0]["title"] == lessons.get("bio", 1)["title"] and home["topics"]
    assert client.post("/api/lessons/bio/1/ask", json={"step": 0, "text": "Nega?"}, headers=S).status_code == 200
    assert gapir[-1][1]["subject"] == "Biologiya" and "lang" not in gapir[-1][1]
    assert (en := _study(client, S, "Ingliz tili"))["talk"] and en["exam"]
    assert client.put("/api/me/subject", json={"subject": "Futbol"}, headers=S).status_code == 422
    assert client.put("/api/me/subject", json={"subject": "Kimyo"}, headers=T).status_code == 403


def test_each_subject_keeps_its_teacher(client, S, T, main):
    center = client.get("/api/choices", headers=S).json()["centers"][0]["id"]
    new = {"name": "Kimyo Ustoz", "username": "kimyo_u", "password": "kimyo-parol-1", "subject": "Kimyo", "center_id": center}
    assert client.post("/api/admin/teachers", json=new, headers=T).status_code == 200
    with main.db() as c:
        t = c.execute("SELECT id, center_id FROM users WHERE username='kimyo_u'").fetchone()
    assert client.put("/api/me/choice", json={"subject": "Kimyo", "center_id": t["center_id"], "teacher_id": t["id"]}, headers=S).status_code == 200
    away = client.put("/api/me/subject", json={"subject": "Biologiya"}, headers=S).json()
    assert away["teacher_id"] != t["id"] and away["center_id"] == t["center_id"]
    assert client.put("/api/me/subject", json={"subject": "Kimyo"}, headers=S).json()["teacher_id"] == t["id"]


def test_har_til_darajasi_alohida_dars(client, S, gapir):
    url, x = "/api/lessons/topic", {"subject": "Nemis tili", "topic": "Oila haqida gapirish"}
    ids = [client.post(url, json={**x, "level": lv}, headers=S).json()["id"] for lv in ("", "A1", "B1", "A1")]
    assert ids[1] == ids[3] and len(set(ids)) == 3
    assert [b.get("level") for _, b in gapir] == [None, "A1", "B1"]
    client.post(f"/api/lessons/t/{ids[2]}/ask", json={"step": 0, "text": "Nega?"}, headers=S)
    assert gapir[-1][1]["level"] == "B1"                          # savolga javob ham dars darajasida
    assert client.post(url, json={**x, "level": "Z9"}, headers=S).status_code == 422
    assert client.post(url, json={"subject": "Biologiya", "topic": "Hujayra", "level": "A1"}, headers=S).status_code == 422
    client.put("/api/me/subject", json={"subject": "Xitoy tili"}, headers=S)
    levels = client.get("/api/lessons", headers=S).json()["levels"]
    assert [v["name"] for v in levels] == [f"HSK {i}" for i in range(1, 7)] and all(len(set(v["topics"])) == 8 for v in levels)
    client.put("/api/me/subject", json={"subject": "Biologiya"}, headers=S)
    assert client.get("/api/lessons", headers=S).json()["levels"] == []


def test_topic_lesson_made_once_and_shared(client, S, gapir, monkeypatch):
    url, x = "/api/lessons/topic", {"subject": "Biologiya", "topic": "Osmos bosimi"}
    n = client.post(url, json=x, headers=S).json()["id"]
    assert client.post(url, json={**x, "topic": " osmos  Bosimi!"}, headers=S).json()["id"] == n   # ikkinchi marta AI chaqirilmaydi
    assert [p for p, _ in gapir] == ["/api/lesson"]
    body = client.get(f"/api/lessons/t/{n}", headers=S).json()
    assert body["subject"] == "Biologiya" and all(set(q) == {"q", "options"} for q in body["quiz"])
    assert client.post(f"/api/lessons/t/{n}/finish", json={"answers": [2] * 5}, headers=S).json()["percent"] == 100
    assert client.post(url, json={**x, "topic": "Futbol"}, headers=S).status_code == 422   # fanga aloqasi yo‘q
    assert client.post(url, json={**x, "subject": "Futbol"}, headers=S).status_code == 422
    assert client.get("/api/lessons/t/999999", headers=S).status_code == 404
    monkeypatch.setattr(lessons, "DAILY_TOPICS", 0)
    assert client.post(url, json={**x, "topic": "Boshqa mavzu"}, headers=S).status_code == 429
    assert client.post(url, json=x, headers=S).status_code == 200   # tayyori cheklanmaydi


def test_rad_etilgan_mavzu_qayta_soralmaydi(client, main, S, gapir):
    url, x = "/api/lessons/topic", {"subject": "Fizika", "topic": "Futbol"}
    first = client.post(url, json=x, headers=S)
    again = client.post(url, json={**x, "topic": "futbol!"}, headers=S)
    assert first.status_code == again.status_code == 422 and len(gapir) == 1
    with main.db() as c:      # 30 kundan keyin AI dan qayta so‘raladi
        assert c.execute("UPDATE meta SET value='2020-01-01T00:00:00' WHERE key='nofit:Fizika:futbol'").rowcount == 1
    assert client.post(url, json=x, headers=S).status_code == 422 and len(gapir) == 2


def test_failed_topic_is_not_counted(client, S, gapir, monkeypatch):
    monkeypatch.setattr(lessons, "DAILY_TOPICS", 1)
    url, x, ok = "/api/lessons/topic", {"subject": "Biologiya", "topic": "Genetik kod"}, speaking.api

    def broken(path, payload, timeout):
        raise speaking.GapirError("band")
    monkeypatch.setattr(speaking, "api", broken)
    assert client.post(url, json=x, headers=S).status_code >= 500
    monkeypatch.setattr(speaking, "api", ok)
    assert client.post(url, json=x, headers=S).status_code == 200


def test_mistakes_become_topics(client, S, gapir):
    _study(client, S, "Biologiya")
    a = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": "Biologiya"}, headers=S).json()
    client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S)
    weak = client.get("/api/lessons", headers=S).json()["weak"]
    assert weak and weak[0]["wrong"] >= weak[-1]["wrong"] >= 1
    assert client.get("/api/me/attempts", headers=S).json()[0]["subjects"] == ["Biologiya"]
    before = client.get("/api/me/summary", headers=S).json()["attempts"]
    _study(client, S, "Fizika")
    assert before >= 1 and client.get("/api/me/summary", headers=S).json()["attempts"] < before


def test_live_teacher_for_every_subject_and_lesson(client, S, gapir):
    import base64
    import hashlib
    import hmac
    from urllib.parse import parse_qs, urlsplit

    def course(path):
        q = {k: v[0] for k, v in parse_qs(urlsplit(client.get(path, headers=S).json()["url"]).query).items()}
        assert q["s"] == hmac.new(b"test-secret", f"{q['t']}|{q['c']}".encode(), hashlib.sha256).hexdigest()   # Gapir ham shunday tekshiradi
        return q.get("lang"), json.loads(base64.urlsafe_b64decode(q["c"] + "=" * (-len(q["c"]) % 4)))

    _study(client, S, "Biologiya")
    assert course("/api/speaking/live") == (None, {"subject": "Biologiya", "topic": "", "notes": ""})
    lang, x = course("/api/speaking/live?code=bio&n=1")
    assert lang is None and x["topic"] == lessons.get("bio", 1)["title"] and lessons.get("bio", 1)["steps"][0]["board"][0]["text"] in x["notes"]
    assert client.get("/api/speaking/live?code=bio&n=2", headers=S).status_code == 403   # yopiq dars
    lang, x = course("/api/speaking/live?code=en&n=1")
    assert lang == "en" and x["subject"] is None and x["topic"] == lessons.get("en", 1)["title"]
    assert x["notes"].startswith(speaking.SPEAK_RULE) and lessons.get("en", 1)["steps"][0]["board"][0]["text"] in x["notes"] and len(x["notes"]) <= 1500
