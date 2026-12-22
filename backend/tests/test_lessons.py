"""AI ustoz: dars fayllari, ketma-ket ochilish, savol berish, uy vazifasi."""
import json
import os
import sys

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
        return json.dumps({"question": "Nega is?", "say": "Chunki u birlikda.",
                           "board": [{"kind": "example", "text": "He **is**", "uz": "U"}]}).encode()

    monkeypatch.setattr(speaking, "SECRET", "test-secret")
    monkeypatch.setattr(speaking, "api", fake_api)
    return calls


@pytest.mark.parametrize("lang", list(speaking.LANGS))
def test_lesson_files_are_complete(lang):
    course = lessons.COURSES[lang]
    assert course
    for x in course:
        assert x["level"] and x["unit"] and x["title"] and x["goal"] and len(x["steps"]) >= 5 and len(x["words"]) >= 8
        assert all(s["say"] and len(s["say"]) <= 1000 and s["board"] for s in x["steps"])   # 1000: Gapir /api/tts chegarasi
        assert all(len(set(q["options"])) == 4 and 0 <= q["answer"] < 4 and q["why"] for q in x["quiz"])


def _right(lang, n):
    return [q["answer"] for q in lessons.get(lang, n)["quiz"]]


def test_path_opens_one_by_one(client, S, T, gapir):
    assert client.get("/api/lessons", headers=T).status_code == 403
    first = client.get("/api/lessons", headers=S).json()["langs"][0]["lessons"]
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
    assert client.get("/api/lessons", headers=S).json()["langs"][0]["lessons"][0]["percent"] == 100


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
    say = {"lang": "en", "text": r["say"], "sig": r["sig"]}
    assert client.post("/api/lessons/say", json=say, headers=S).status_code == 200
    assert client.post("/api/lessons/say", json={**say, "text": "boshqa matn"}, headers=S).status_code == 403
    assert client.post("/api/lessons/say", json={**say, "sig": "ё"}, headers=S).status_code == 403
    monkeypatch.setattr(lessons, "DAILY_ASKS", 2)
    assert client.post(url, json={"step": 1, "text": "yana"}, headers=S).status_code == 429


def test_closed_without_secret(client, S, monkeypatch):
    monkeypatch.setattr(speaking, "SECRET", "")
    assert client.get("/api/lessons", headers=S).json()["enabled"] is False
    assert client.get("/api/lessons/en/1", headers=S).status_code == 503
    assert client.post("/api/lessons/say", json={"lang": "en", "text": "a", "sig": lessons.sign("en", "a")}, headers=S).status_code == 403
