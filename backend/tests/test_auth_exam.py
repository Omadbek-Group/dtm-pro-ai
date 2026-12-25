"""Ro‘yxatdan o‘tish (email/telefon), o‘zbekcha xatolar, Google orqali kirish, Writing mashqi, imtihon nazorati."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402


def reg(client, username, password="parol2026", name="Yangi O‘quvchi"):
    return client.post("/api/auth/register", json={"name": name, "username": username, "password": password})


def test_register_with_email_phone_and_clear_errors(client):
    r = reg(client, "Ali.Valiyev@Gmail.com")
    assert r.status_code == 200, r.text and r.json()["user"]["username"] == "ali.valiyev@gmail.com"
    login(client, "ali.valiyev@gmail.com", "parol2026")
    login(client, "  ALI.VALIYEV@gmail.com ", "parol2026")
    r = reg(client, "+998 (90) 123-45-67")
    assert r.status_code == 200 and r.json()["user"]["username"] == "998901234567"
    login(client, "+998901234567", "parol2026")                     # telefon har xil yozilsa ham kiradi
    login(client, "90 123 45 67", "parol2026")                      # 998 siz ham
    assert reg(client, "901234567").status_code == 409
    bad = reg(client, "ali valiyev")
    assert bad.status_code == 422 and "bo‘sh joy" in bad.json()["detail"]
    short = reg(client, "al", "123", "A")
    assert short.status_code == 422
    msg = short.json()["detail"]
    assert "Parol kamida 8" in msg and "Login kamida 3" in msg and "Ism-familiya kamida 2" in msg
    assert reg(client, "student").status_code == 409


def test_old_phone_login_without_country_code(client, main):
    """Avval 998 siz ochilgan akkauntga ikkala yozuvda ham kirsa bo‘ladi."""
    assert reg(client, "901112233").json()["user"]["username"] == "998901112233"
    with main.db() as c:
        c.execute("UPDATE users SET username='901112233' WHERE username='998901112233'")
    login(client, "901112233", "parol2026")
    login(client, "+998 90 111 22 33", "parol2026")
    assert client.post("/api/auth/login", json={"username": "901112233", "password": "xato"}).status_code == 401


def test_google_login(client, main, monkeypatch):
    assert client.get("/api/auth/config").json() == {"google_client_id": "", "telegram_bot": ""}
    assert client.post("/api/auth/google", json={"credential": "x" * 30}).status_code == 503
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "abc.apps.googleusercontent.com")
    assert client.get("/api/auth/config").json()["google_client_id"].startswith("abc")
    monkeypatch.setattr(main, "verify_google_token", lambda cred: {
        "sub": "1234567890", "email": "Student@gmail.com", "name": "Google O‘quvchi"})
    r = client.post("/api/auth/google", json={"credential": "x" * 30})
    assert r.status_code == 200 and r.json()["user"]["role"] == "student"
    assert r.json()["user"]["username"] == "student2"                 # «student» band — raqam qo‘shildi
    again = client.post("/api/auth/google", json={"credential": "y" * 30}).json()
    assert again["user"]["id"] == r.json()["user"]["id"]              # ikkinchi marta o‘sha akkaunt
    H = {"Authorization": "Bearer " + again["token"]}
    assert client.get("/api/auth/me", headers=H).json()["name"] == "Google O‘quvchi"


def test_google_token_checks(main, monkeypatch):
    import io
    import json
    import pytest
    from fastapi import HTTPException

    monkeypatch.setenv("GOOGLE_CLIENT_ID", "abc")

    def fake(info):
        class R(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): return False
        return lambda url, timeout=10: R(json.dumps(info).encode())

    ok = {"aud": "abc", "iss": "https://accounts.google.com", "email_verified": "true", "sub": "1", "email": "a@b.c"}
    monkeypatch.setattr(main.urllib.request, "urlopen", fake(ok))
    assert main.verify_google_token("t")["sub"] == "1"
    for bad in ({**ok, "aud": "other"}, {**ok, "email_verified": "false"}, {**ok, "iss": "evil.com"}):
        monkeypatch.setattr(main.urllib.request, "urlopen", fake(bad))
        with pytest.raises(HTTPException):
            main.verify_google_token("t")


def test_writing_practice_prompts_and_band(client, S, T):
    ps = client.get("/api/writing/prompts").json()
    groups = {p["group"] for p in ps}
    assert "IELTS Task 2 (essay)" in groups and any(g.startswith("IELTS Task 1") for g in groups)
    t2 = next(p for p in ps if p["task"] == "t2")
    essay = ("Many people believe that this is an important issue. However, others disagree. " * 12).strip()
    r = client.post("/api/writings", json={"subject": "Ingliz tili", "title": t2["prompt"], "body": essay,
                                           "exam": "ielts", "task": "t2", "min_words": 250}, headers=S).json()
    assert r["auto"]["band"] > 0 and r["auto"]["stats"]["min_words"] == 250
    w = client.get("/api/writings", headers=T).json()[0]
    assert w["kind"] == "ielts" and "mashqi" in w["subject"]
    g = client.post(f"/api/writings/{w['id']}/grade", json={"band": 6.5}, headers=T).json()
    assert g["band"] == 6.5 and g["score"] == round(6.5 / 9 * 100, 1)


def test_leaving_exam_window_is_recorded(client, S, T):
    a = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=S).json()
    assert a["leaves"] == 0
    client.put(f"/api/attempts/{a['id']}/answers", json={"answers": {}, "leaves": 2}, headers=S)
    client.put(f"/api/attempts/{a['id']}/answers", json={"answers": {}, "leaves": 1}, headers=S)   # kamaymaydi
    live = client.get("/api/teacher/live", headers=T).json()["active"]
    assert live[0]["leaves"] == 2
    client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}, "leaves": 3}, headers=S)
    assert client.get("/api/teacher/results", headers=T).json()[0]["leaves"] == 3
