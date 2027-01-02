"""Speaking (Gapir): chipta, imtihon formati, AI bahosi, kunlik limit; Telegram Mini App orqali kirish."""
import hashlib
import hmac
import json
import os
import sys
import time
from urllib.parse import urlencode

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import speaking  # noqa: E402
import telegram  # noqa: E402


@pytest.fixture()
def gapir(monkeypatch):
    calls = []

    def fake_api(path, payload, timeout):
        calls.append((path, payload))
        if path == "/api/tts":
            return b"RIFF" + payload["text"].encode()
        return json.dumps({"parts": [{"part": p, "score": m, "comment": "ok"} for p, m in speaking.MAX_RAW.items()],
                           "answers": ["hi"] * 8, "tips": ["mashq qiling"],
                           "mistakes": [{"said": "he have", "correct": "he has", "why": "3-shaxs"}]}).encode()

    monkeypatch.setattr(speaking, "SECRET", "test-secret")
    monkeypatch.setattr(speaking, "api", fake_api)
    return calls


def _answers(n=8):
    return {"answers": [{"mime": "audio/webm;codecs=opus", "data": "data:audio/webm;base64,QUJD"}] * n}


def test_ticket_matches_gapir(monkeypatch):
    monkeypatch.setattr(speaking, "SECRET", "test-secret")   # xuddi shu namuna gapir/test.js da ham bor
    assert speaking.ticket(7, 2000000000) == "7.2000000000.70d914d87efa0abc80707beecbce84223253090b398215b6332d05a7c5e2a5bd"


@pytest.mark.parametrize("lang", list(speaking.LANGS))
def test_official_format(lang):
    t = speaking.build_tasks(lang)
    assert [(x["part"], x["prep"], x["secs"]) for x in t] == [
        ("1.1", 0, 30)] * 3 + [("1.2", 0, 45), ("1.2", 0, 30), ("1.2", 0, 30), ("2", 60, 120), ("3", 60, 120)]
    assert len({x["say"] for x in t}) == 8


def test_closed_without_secret(client, S, monkeypatch):
    monkeypatch.setattr(speaking, "SECRET", "")
    assert client.get("/api/speaking", headers=S).json()["enabled"] is False
    assert client.get("/api/speaking/live", headers=S).status_code == 503
    assert client.post("/api/speaking/start", json={}, headers=S).status_code == 503


def test_exam_flow_and_daily_limit(client, main, S, T, gapir, monkeypatch):
    assert client.get("/api/speaking/live", headers=S).json()["url"].startswith(speaking.URL + "/?lang=")
    assert client.post("/api/speaking/start", json={"lang": "en"}, headers=T).status_code == 403
    ex = client.post("/api/speaking/start", json={"lang": "en"}, headers=S).json()
    # oldindan yozilgan savol AI siz beriladi; yozuvi yo‘g‘i bir marta yaratiladi va ochiq media sifatida beriladi
    tayyor = client.get(f"/api/speaking/{ex['id']}/voice/0", headers=S).json()["name"]
    assert tayyor.endswith(".mp3") and not gapir and client.get("/api/media/" + tayyor).status_code == 200
    monkeypatch.setattr(main.sertifikat, "voice_file", lambda lang, text: "")
    v = client.get(f"/api/speaking/{ex['id']}/voice/0", headers=S).json()["name"]
    assert client.get(f"/api/speaking/{ex['id']}/voice/0", headers=S).json()["name"] == v
    assert [p for p, _ in gapir].count("/api/tts") == 1 and client.get("/api/media/" + v).status_code == 200
    assert client.get(f"/api/speaking/{ex['id']}/voice/8", headers=S).status_code == 404

    url = f"/api/speaking/{ex['id']}/submit"
    assert client.post(url, json=_answers(3), headers=S).status_code == 422
    assert client.post(url, json={"answers": [{"mime": "text/html", "data": "QUJD"}] * 8}, headers=S).status_code == 422
    assert client.post(url, json={"answers": [{}] * 8}, headers=S).status_code == 422
    done = client.post(url, json=_answers(), headers=S).json()
    assert done["status"] == "done" and done["percent"] == 100 and done["level"] == "C1"
    sent = gapir[-1][1]["items"]
    assert sent[0]["mime"] == "audio/webm" and sent[0]["audio"] == "QUJD" and "AGAINST" in sent[7]["question"]
    n = len(gapir)
    assert client.post(url, json=_answers(), headers=S).json()["id"] == ex["id"] and len(gapir) == n   # qayta to‘lanmaydi

    # boshqa o‘quvchi ko‘ra olmaydi
    client.post("/api/auth/register", json={"name": "Boshqa Bola", "username": "boshqa", "password": "parol-123"})
    O = login(client, "boshqa", "parol-123")
    assert client.post(url, json=_answers(), headers=O).status_code == 404
    assert client.get("/api/speaking", headers=O).json()["items"] == []

    for _ in range(speaking.DAILY_LIMIT - 1):
        i = client.post("/api/speaking/start", json={}, headers=S).json()["id"]
        assert client.post(f"/api/speaking/{i}/submit", json=_answers(), headers=S).status_code == 200
    assert client.post("/api/speaking/start", json={}, headers=S).status_code == 429
    st = client.get("/api/speaking", headers=S).json()
    assert st["left"] == 0 and len(st["items"]) == speaking.DAILY_LIMIT


@pytest.mark.parametrize("reply", [b"not json", b"{}", b'{"parts": [], "answers": [], "tips": [], "mistakes": []}'])
def test_bad_ai_reply_can_be_retried(client, S, gapir, monkeypatch, reply):
    good = speaking.api
    i = client.post("/api/speaking/start", json={}, headers=S).json()["id"]
    monkeypatch.setattr(speaking, "api", lambda *a, **k: reply)
    assert client.post(f"/api/speaking/{i}/submit", json=_answers(), headers=S).status_code == 502
    assert client.get("/api/speaking", headers=S).json()["left"] == speaking.DAILY_LIMIT
    monkeypatch.setattr(speaking, "api", good)
    assert client.post(f"/api/speaking/{i}/submit", json=_answers(), headers=S).status_code == 200


def _init_data(user, token="123:abc", age=0):
    d = {"auth_date": str(int(time.time()) - age), "query_id": "q", "user": json.dumps(user)}
    key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(key, "\n".join(f"{k}={d[k]}" for k in sorted(d)).encode(), hashlib.sha256).hexdigest()
    return {"init_data": urlencode(d)}


def test_telegram_mini_app_login(client, S, main, monkeypatch):
    U = {"id": 555, "first_name": "Sevara", "username": "Sevara_1"}
    monkeypatch.setattr(telegram, "TOKEN", "")
    assert client.post("/api/auth/telegram", json=_init_data(U)).status_code == 503
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    assert client.post("/api/auth/telegram", json=_init_data(U, token="123:evil")).status_code == 401
    assert client.post("/api/auth/telegram", json=_init_data(U, age=2 * 86400)).status_code == 401
    assert client.post("/api/auth/telegram", json={"init_data": "axlat=1&hash=zz"}).status_code == 401
    a = client.post("/api/auth/telegram", json=_init_data(U)).json()
    b = client.post("/api/auth/telegram", json=_init_data(U)).json()
    assert a["user"]["id"] == b["user"]["id"] and a["user"]["username"] == "sevara_1" and a["user"]["role"] == "student"
    app = lambda: client.post("/api/auth/telegram", json=_init_data(U)).json()["user"]["username"]  # noqa: E731
    # obuna uchun ulash (/start kod) kirish huquqini bermaydi: begona havola orqali akkaunt almashtirib bo‘lmaydi
    with main.db() as c:
        c.execute("UPDATE users SET tg_id=555 WHERE username='student'")
    assert app() == "sevara_1"
    # ilova ichida parol bilan kirgach — sayt akkaunti ochiladi
    assert client.post("/api/me/telegram/app", json=_init_data(U, token="123:evil"), headers=S).status_code == 401
    assert client.post("/api/me/telegram/app", json=_init_data(U), headers=S).status_code == 200
    assert app() == "student"
    # parol almashtirilsa parolsiz kirish bekor bo‘ladi
    r = client.post("/api/auth/password", json={"old_password": "student123", "new_password": "yangi-parol-1"}, headers=S)
    assert r.status_code == 200 and app() != "student"


def test_busy_ai_does_not_block_site(client, S, main, gapir, monkeypatch):
    i = client.post("/api/speaking/start", json={}, headers=S).json()["id"]
    monkeypatch.setattr(main, "_ai_slots", main.threading.BoundedSemaphore(1))
    with main.ai_slot():
        assert client.post(f"/api/speaking/{i}/submit", json=_answers(), headers=S).status_code == 503
    assert client.post(f"/api/speaking/{i}/submit", json=_answers(), headers=S).status_code == 200


def test_bot_menu_opens_app(client, main, monkeypatch):
    sent = []
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", lambda m, **p: sent.append((m, p)) or {})
    monkeypatch.setattr(main, "BOT_CHANNEL", "")
    monkeypatch.setenv("PUBLIC_URL", "https://dtm.example")
    hook = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}
    upd = {"message": {"text": "/start", "chat": {"type": "private", "id": 5}, "from": {"id": 5}}}
    assert client.post("/api/telegram/webhook", json=upd, headers=hook).status_code == 200
    rows = sent[-1][1]["reply_markup"]["inline_keyboard"]
    assert rows[0][0]["web_app"]["url"].endswith("?page=speaking")                       # ilovada faqat ovozli dars, qolgani botning o‘zida
    menu = [b["callback_data"] for r in rows for b in r if "callback_data" in b]
    assert menu == ["/im", "/yana"]

    # qolgan bo‘limlar «/yana» ichida, har bir tugmasi javob beradi
    def press(data):
        cb = {"id": "q", "from": {"id": 5}, "data": data, "message": {"chat": {"type": "private", "id": 5}, "text": "eski", "from": {"id": 9}}}
        n = len(sent)
        assert client.post("/api/telegram/webhook", json={"callback_query": cb}, headers=hook).status_code == 200
        return [p for m, p in sent[n:] if m == "sendMessage"]
    more = [b["callback_data"] for r in press("/yana")[0]["reply_markup"]["inline_keyboard"] for b in r]
    assert more == ["/quiz", "/kod", "/ota", "/ustoz"]      # menyu ataylab qisqa, qolgani /help da
    assert all(press(data) for data in (*menu, *more, "/natijalar", "/profil", "/hamyon", "/yarat", "/chatlarim", "/haqida", "/menyu", "/sanalar", "/dasturlash", "/reyting", "/ustozim", "/maktab"))      # tugmasi olingani ham buyruq bo‘lib ishlaydi


def test_bot_profile_within_telegram_limits(monkeypatch):
    sent = {}
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", lambda m, **p: sent.update({m: p}) or {})
    telegram.set_webhook("https://dtm.example")
    assert len(sent["setMyDescription"]["description"]) <= 512 and len(sent["setMyShortDescription"]["short_description"]) <= 120
    assert sent["setMyCommands"]["commands"][0]["command"] == "start"
