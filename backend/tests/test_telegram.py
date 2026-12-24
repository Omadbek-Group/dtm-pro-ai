"""Majburiy obuna: markaz kanali + o‘qituvchi kanali; bot bor (haqiqiy tekshiruv) va bot yo‘q (o‘zi tasdiqlaydi)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import telegram  # noqa: E402


def _setup(client, S, T):
    saminov = client.get("/api/choices", headers=S).json()["centers"][0]["id"]
    r = client.post("/api/admin/teachers", json={"name": "Lola Karimova", "subject": "Biologiya", "center_id": saminov}, headers=T).json()
    L = login(client, r["username"], r["password"])
    assert client.put("/api/staff/telegram/center/%d" % saminov, json={"channel": "https://t.me/saminov_school"}, headers=T).json()["channel"] == "@saminov_school"
    assert client.put("/api/staff/telegram/me", json={"channel": "lola_bio"}, headers=L).json()["channel"] == "@lola_bio"
    assert client.put("/api/staff/telegram/me", json={"channel": "https://t.me/+AbCdEf"}, headers=L).status_code == 422
    assert client.put("/api/staff/telegram/me", json={"channel": "@lola_bio"}, headers=T).status_code == 403   # admin — markaz kanali
    client.put("/api/me/choice", json={"subject": "Biologiya", "center_id": saminov, "teacher_id": r["id"]}, headers=S)
    return saminov, L


def test_self_confirm_when_no_bot(client, S, T, monkeypatch):
    monkeypatch.setattr(telegram, "TOKEN", "")
    saminov, L = _setup(client, S, T)
    st = client.get("/api/me/subscriptions", headers=S).json()
    assert st["mode"] == "self" and not st["all_ok"]
    assert [c["channel"] for c in st["channels"]] == ["@saminov_school", "@lola_bio"]
    # obunasiz imtihon va yozma ish yo‘q
    assert client.post("/api/attempts/start", json={"kind": "subject", "subject": "Biologiya"}, headers=S).status_code == 403
    assert client.post("/api/writings", json={"subject": "Biologiya", "title": "t", "body": "salom dunyo matn"}, headers=S).status_code == 403
    assert client.post("/api/me/subscriptions/confirm", headers=S).json()["all_ok"] is True
    assert client.post("/api/attempts/start", json={"kind": "subject", "subject": "Biologiya"}, headers=S).status_code == 200
    # o‘qituvchi yangi kanal qo‘shsa — yana so‘raladi
    client.put("/api/staff/telegram/me", json={"channel": "@lola_bio_2"}, headers=L)
    assert client.get("/api/me/subscriptions", headers=S).json()["all_ok"] is False
    # kanallar olib tashlansa — majburiy obuna yo‘q
    client.put("/api/staff/telegram/me", json={"channel": ""}, headers=L)
    client.put("/api/staff/telegram/center/%d" % saminov, json={"channel": ""}, headers=T)
    st = client.get("/api/me/subscriptions", headers=S).json()
    assert st["channels"] == [] and st["all_ok"] is True


def test_bot_checks_real_membership(client, S, T, monkeypatch):
    members = {"@saminov_school": set(), "@lola_bio": set()}
    sent = []

    def fake_api(method, **p):
        if method == "getMe":
            return {"id": 999, "username": "dtm_test_bot"}
        if method == "getChatMember":
            if p["user_id"] == 999:
                return {"status": "administrator"}
            if p["chat_id"] not in members:
                raise telegram.TgError("chat not found")
            return {"status": "member" if p["user_id"] in members[p["chat_id"]] else "left"}
        if method == "getChat":
            return {"title": p["chat_id"]}
        if method == "sendMessage":
            sent.append(p)
            return {}
        raise AssertionError(method)

    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", fake_api)
    telegram._me.clear()
    _setup(client, S, T)

    st = client.get("/api/me/subscriptions", headers=S).json()
    assert st["mode"] == "bot" and st["linked"] is False and st["bot_username"] == "dtm_test_bot" and not st["all_ok"]
    # «Obuna bo‘ldim» deb aldab bo‘lmaydi
    assert client.post("/api/me/subscriptions/confirm", headers=S).json()["all_ok"] is False

    # Telegram’ni ulash: sayt kod beradi, bot /start kodini oladi
    url = client.post("/api/me/telegram/link", headers=S).json()["url"]
    code = url.split("start=")[1]
    hook = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}
    upd = {"message": {"text": f"/start {code}", "chat": {"type": "private", "id": 555}, "from": {"id": 555, "username": "sevara"}}}
    assert client.post("/api/telegram/webhook", json=upd).status_code == 403          # sirsiz — rad
    assert client.post("/api/telegram/webhook", json=upd, headers=hook).status_code == 200
    assert "ulandi" in sent[-1]["text"]

    members["@saminov_school"].add(555)
    st = client.post("/api/me/subscriptions/confirm", headers=S).json()
    assert st["linked"] and [c["ok"] for c in st["channels"]] == [True, False] and "@lola_bio" in st["message"]
    members["@lola_bio"].add(555)
    assert client.post("/api/me/subscriptions/confirm", headers=S).json()["all_ok"] is True
    assert client.post("/api/attempts/start", json={"kind": "subject", "subject": "Biologiya"}, headers=S).status_code == 200

    # obunadan chiqsa — qayta tekshiruvda yana yopiladi
    members["@lola_bio"].discard(555)
    assert client.get("/api/me/subscriptions?refresh=true", headers=S).json()["all_ok"] is False
    # admin panel: bot kanalda admin ekani ko‘rinadi
    info = client.get("/api/staff/telegram", headers=T).json()
    assert info["bot"]["username"] == "dtm_test_bot" and info["centers"][0]["status"]["ok"] is True


def test_platform_channel_for_all_and_student_delete(client, S, T, monkeypatch):
    monkeypatch.setattr(telegram, "TOKEN", "")
    saminov, L = _setup(client, S, T)
    assert client.put("/api/staff/telegram/platform", json={"channel": "@Omadbekgroupoffical"}, headers=L).status_code == 403
    assert client.put("/api/staff/telegram/platform", json={"channel": "t.me/Omadbekgroupoffical"}, headers=T).json()["channel"] == "@Omadbekgroupoffical"
    st = client.get("/api/me/subscriptions", headers=S).json()
    assert [(c["channel"], c["kind"]) for c in st["channels"]] == [
        ("@Omadbekgroupoffical", "platform"), ("@saminov_school", "center"), ("@lola_bio", "teacher")]
    # markaz kanali platforma kanali bilan bir xil bo‘lsa — bir marta chiqadi
    client.put("/api/staff/telegram/center/%d" % saminov, json={"channel": "@Omadbekgroupoffical"}, headers=T)
    st = client.get("/api/me/subscriptions", headers=S).json()
    assert [c["channel"] for c in st["channels"]] == ["@Omadbekgroupoffical", "@lola_bio"]
    # admin o‘quvchini o‘chira oladi, o‘qituvchi — yo‘q
    r = client.post("/api/auth/register", json={"name": "Sinov Oquvchi", "username": "sinov_1", "password": "sinov-parol-1"})
    sid = r.json()["user"]["id"]
    assert client.delete(f"/api/teacher/students/{sid}", headers=L).status_code == 403
    assert client.delete(f"/api/teacher/students/{sid}", headers=T).status_code == 200
    assert client.post("/api/auth/login", json={"username": "sinov_1", "password": "sinov-parol-1"}).status_code == 401
    client.put("/api/staff/telegram/platform", json={"channel": ""}, headers=T)


def test_bot_photo_is_uploaded_once(monkeypatch):
    """Profil rasmi multipart bilan to‘g‘ri yuboriladi va rasm o‘zgarmasa qayta yuklanmaydi."""
    import email
    import io
    import json
    calls = []

    def fake_open(req, timeout):
        calls.append(req)
        return io.BytesIO(b'{"ok": true, "result": true}')

    monkeypatch.setattr(telegram.urllib.request, "urlopen", fake_open)
    sha = telegram.set_photo("")
    assert telegram.set_photo(sha) == sha and len(calls) == 1
    req = calls[0]
    assert req.full_url.endswith("/setMyProfilePhoto")
    msg = email.message_from_bytes(b"Content-Type: " + req.get_header("Content-type").encode() + b"\r\n\r\n" + req.data)
    parts = {p.get_param("name", header="content-disposition"): p.get_payload(decode=True) for p in msg.get_payload()}
    assert json.loads(parts["photo"]) == {"type": "static", "photo": "attach://file"}
    with open(telegram.PHOTO, "rb") as f:
        assert parts["file"] == f.read()
