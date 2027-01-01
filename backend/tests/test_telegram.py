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
    assert "ulandi" in sent[-2]["text"]

    members["@saminov_school"].add(555)
    st = client.post("/api/me/subscriptions/confirm", headers=S).json()
    assert st["linked"] and [c["ok"] for c in st["channels"][1:]] == [True, False] and "@lola_bio" in st["message"]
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


def _bot(client, main, monkeypatch, member, admin=True):
    """Kanalli bot: member() — odamning holati (yoki xato), sent — Telegram’ga ketgan chaqiruvlar."""
    sent = []

    def fake_api(method, **p):
        if method == "getMe":
            return {"id": 999, "username": "dtm_test_bot"}
        if method == "getChatMember":
            return {"status": ("administrator" if admin else "left") if p["user_id"] == 999 else member()}
        if method == "getChat":
            return {"title": "DTM"}
        sent.append((method, p))
        return {}

    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", fake_api)
    monkeypatch.setattr(main, "BOT_CHANNEL", "@dtm_kanal")
    monkeypatch.setenv("PUBLIC_URL", "https://dtm.example")
    telegram._me.clear()
    hook = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}
    chat = {"chat": {"type": "private", "id": 7}}

    def say(text):
        assert client.post("/api/telegram/webhook", headers=hook, json={"message": {**chat, "text": text, "from": {"id": 7}}}).status_code == 200

    def press(data, headers=hook):
        return client.post("/api/telegram/webhook", headers=headers, json={"callback_query": {
            "id": "q1", "from": {"id": 7}, "data": data, "message": {**chat, "text": "eski", "from": {"id": 999}}}}).status_code
    return sent, say, press


def test_start_asks_to_subscribe_first(client, main, S, monkeypatch):
    state = {"now": "left"}
    sent, say, press = _bot(client, main, monkeypatch, lambda: state["now"])
    say("/start s_yt")
    (sub,), (check,) = sent[-1][1]["reply_markup"]["inline_keyboard"]
    assert len(sent) == 1 and sub["url"] == "https://t.me/dtm_kanal" and check["callback_data"] == "/start s_yt"
    # sirsiz rad; obuna bo‘lmasdan bosilsa faqat ogohlantirish chiqadi
    assert press("/start s_yt", {}) == 403 and len(sent) == 1
    assert press("/start s_yt") == 200
    assert len(sent) == 2 and sent[-1][0] == "answerCallbackQuery" and sent[-1][1]["show_alert"] is True
    # oddiy matn ham menyuni ochib yubormaydi, uzun matn tugmani buzmaydi, test kodi esa ishlayveradi
    for text in ("salom", "/start " + "x" * 80):
        say(text)
        assert sent[-1][1]["reply_markup"]["inline_keyboard"][1][0]["callback_data"] == "/start"
    say("99999")
    assert "kodli test topilmadi" in sent[-1][1]["text"]
    # obunadan keyin menyu ochiladi, manba belgisi saqlanadi
    state["now"] = "member"
    assert press("/start s_yt") == 200
    assert [m for m, _ in sent[-2:]] == ["answerCallbackQuery", "sendMessage"] and sent[-2][1]["show_alert"] is False
    assert sent[-1][1]["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"].endswith("&src=yt")
    # saytdan ulash kodi ham tekshiruvdan omon chiqadi
    state["now"] = "left"
    start = "/start " + client.post("/api/me/telegram/link", headers=S).json()["url"].split("start=")[1]
    say(start)
    assert "obuna bo‘ling" in sent[-1][1]["text"]
    state["now"] = "member"
    press(sent[-1][1]["reply_markup"]["inline_keyboard"][1][0]["callback_data"])
    assert "ulandi" in sent[-2][1]["text"]
    telegram._me.clear()


def test_start_opens_menu_when_check_is_impossible(client, main, monkeypatch):
    def broken():
        raise telegram.TgError("member list is inaccessible")

    for member, admin in ((broken, True), (lambda: "left", False)):
        sent, say, _ = _bot(client, main, monkeypatch, member, admin)
        say("/start")
        assert "Assalomu alaykum!\n\nDTM PRO AI" in sent[-1][1]["text"]
    # kanal yo‘q — so‘ralmaydi
    sent, say, _ = _bot(client, main, monkeypatch, lambda: "left")
    monkeypatch.setattr(main, "BOT_CHANNEL", "")
    say("/start")
    assert "DTM PRO AI" in sent[-1][1]["text"]
    telegram._me.clear()


def test_default_channel_until_admin_picks_another(client, main, T, monkeypatch):
    sent, say, _ = _bot(client, main, monkeypatch, lambda: "left")
    assert client.get("/api/staff/telegram", headers=T).json()["platform"]["channel"] == main.BOT_CHANNEL
    with main.db() as c:
        c.execute("INSERT INTO meta(key,value) VALUES('tg_platform','@boshqa_kanal') ON CONFLICT(key) DO UPDATE SET value=excluded.value")
    say("/start")                                                      # paneldagi kanal ustun
    assert sent[-1][1]["reply_markup"]["inline_keyboard"][0][0]["url"] == "https://t.me/boshqa_kanal"
    with main.db() as c:
        c.execute("DELETE FROM meta WHERE key='tg_platform'")
    telegram._me.clear()


def test_webhook_receives_button_presses(monkeypatch):
    calls = {}
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", lambda m, **p: calls.update({m: p}) or {})
    telegram.set_webhook("https://dtm.example")
    assert calls["setWebhook"]["allowed_updates"] == ["message", "edited_message", "callback_query", "my_chat_member", "poll", "poll_answer", "message_reaction_count", "chat_member"]


def test_teacher_channel_links_itself_when_bot_becomes_admin(client, main, S, T, monkeypatch):
    sent, _, _ = _bot(client, main, monkeypatch, lambda: "member")
    saminov, L = _setup(client, S, T)
    client.put("/api/staff/telegram/me", json={"channel": ""}, headers=L)
    client.put(f"/api/staff/telegram/center/{saminov}", json={"channel": ""}, headers=T)
    hook = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}

    def add(username="lola_yangi", who=77, old="left", new="administrator", kind="channel"):
        m = {"chat": {"id": -1001, "type": kind, "title": "Lola", "username": username}, "from": {"id": who},
             "old_chat_member": {"status": old}, "new_chat_member": {"status": new}}
        assert client.post("/api/telegram/webhook", headers=hook, json={"my_chat_member": m}).status_code == 200
        return client.get("/api/staff/telegram", headers=L).json()["channel"]

    assert add() == "" and "quizlaringizni shu kanalga" in sent[-1][1]["text"]      # oddiy odam majburiy kanallarga tegmaydi
    info = client.get("/api/staff/telegram", headers=L).json()["bot"]
    assert info["linked"] is False and info["add_url"] == "https://t.me/dtm_test_bot?startchannel&admin=invite_users"
    code = client.post("/api/me/telegram/link", headers=L).json()["url"].split("start=")[1]
    client.post("/api/telegram/webhook", headers=hook, json={"message": {"chat": {"type": "private", "id": 77}, "text": "/start " + code, "from": {"id": 77}}})
    assert "/kanal" in [b.get("callback_data") for row in sent[-1][1]["reply_markup"]["inline_keyboard"] for b in row]
    n = len(sent)
    assert add(new="left") == add(kind="supergroup") == add(old="administrator") == "" and len(sent) == n     # olib tashlash, guruh, huquq tahriri
    assert add(username="") == "" and "kanal ochiq bo‘lishi kerak" in sent[-1][1]["text"]
    assert add() == "@lola_yangi" and "majburiy obunaga ulandi" in sent[-1][1]["text"]
    assert "@lola_yangi" in [c["channel"] for c in client.get("/api/me/subscriptions", headers=S).json()["channels"]]
    assert add("boshqa_kanal") == "@lola_yangi @boshqa_kanal"                        # ikkinchi kanal qo‘shiladi, birinchisi qoladi
    assert {"@lola_yangi", "@boshqa_kanal"} <= {c["channel"] for c in client.get("/api/me/subscriptions", headers=S).json()["channels"]}
    assert add("Boshqa_Kanal") == "@lola_yangi @boshqa_kanal" and "ulangan" in sent[-1][1]["text"]       # takrorlanmaydi
    r = client.put("/api/staff/telegram/me", json={"channel": "@a_bir, t.me/a_ikki"}, headers=L).json()          # saytda ham bir nechta
    assert r["channel"] == "@a_bir @a_ikki" and "@a_ikki:" in r["status"]["message"]
    assert client.put("/api/staff/telegram/me", json={"channel": " ".join(f"@kanal_{i}" for i in range(11))}, headers=L).status_code == 422

    # markaz admini qo‘shsa — kanal markazniki
    with main.db() as c:
        c.execute("INSERT INTO users(username,password_hash,name,role,subject,center_id,tg_id,created_at) VALUES('m_admin','x','Admin','teacher','',?,88,'2026-01-01')", (saminov,))
    add("markaz_kanal", who=88)
    assert "Markazingiz" in sent[-1][1]["text"]
    assert client.get("/api/staff/telegram", headers=T).json()["centers"][0]["channel"] == "@markaz_kanal"
    # bot admini (ustoz akkaunti yo‘q): hammaga majburiy kanalni faqat o‘zi tasdiqlagach qo‘shadi
    def say(text, who):
        client.post("/api/telegram/webhook", headers=hook, json={"message": {"chat": {"type": "private", "id": who}, "text": text, "from": {"id": who}}})
        return sent[-1][1]
    platform = lambda: client.get("/api/staff/telegram", headers=T).json()["platform"]["channel"]  # noqa: E731
    with main.db() as c:
        c.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('bot_admin','89')")
    add("umumiy_kanal", who=89)
    assert platform() == main.BOT_CHANNEL and (ask := sent[-1][1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"]) == "/kanal hamma @umumiy_kanal"
    assert "/kanal hamma @uchinchi_k" in str(say("/kanal @uchinchi_k", 89)) and platform() == main.BOT_CHANNEL
    assert "@umumiy_kanal" in say(ask, 89)["text"] and platform() == f"{main.BOT_CHANNEL} @umumiy_kanal"
    assert len(client.get("/api/me/subscriptions", headers=S).json()["channels"]) >= 4
    say("/kanal hamma @begona_k", 77)                                       # oddiy ustoz hammanikiga qo‘sha olmaydi
    say("/kanal hamma olib @umumiy_kanal", 88)
    assert platform() == f"{main.BOT_CHANNEL} @umumiy_kanal" and "⚠️" in sent[-1][1]["text"]
    with main.db() as c:
        assert main.platform_channel(c) == main.BOT_CHANNEL                                 # postlar birinchisiga chiqadi
    say("/kanal hamma olib @umumiy_kanal", 89)
    assert platform() == main.BOT_CHANNEL
    with main.db() as c:
        c.execute("DELETE FROM meta WHERE key IN ('bot_admin','tg_platform')")
    client.put(f"/api/staff/telegram/center/{saminov}", json={"channel": ""}, headers=T)
    client.put("/api/staff/telegram/me", json={"channel": ""}, headers=L)
    telegram._me.clear()


def test_site_needs_bot_and_channel_for_everyone(client, main, S, T, monkeypatch):
    """Markazi va o‘qituvchisi yo‘q o‘quvchi ham saytda botga ulanib, asosiy kanalga obuna bo‘lgach ishlaydi."""
    member, admin, sent = set(), [True], []

    def fake_api(method, **p):
        if method == "getMe":
            return {"id": 999, "username": "dtm_test_bot"}
        if method == "getChatMember":
            if p["user_id"] == 999:
                return {"status": "administrator" if admin[0] else "left"}
            return {"status": "member" if p["user_id"] in member else "left"}
        if method == "getChat":
            return {"title": "Kanal"}
        sent.append(p)
        return {}
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", fake_api)
    telegram._me.clear()
    start = lambda: client.post("/api/attempts/start", json={"kind": "subject", "subject": "Biologiya"}, headers=S)  # noqa: E731
    st = client.get("/api/me/subscriptions", headers=S).json()
    assert not st["linked"] and not st["all_ok"] and [c["channel"] for c in st["channels"]] == [main.BOT_CHANNEL]
    assert start().status_code == 403
    code = client.post("/api/me/telegram/link", headers=S).json()["url"].split("start=")[1]
    say = lambda t: client.post("/api/telegram/webhook", headers={"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()},  # noqa: E731
                                json={"message": {"chat": {"type": "private", "id": 77}, "from": {"id": 77}, "text": t}})
    say("/start " + code)                                    # kanalga a’zo emas: bot avval kanalni so‘raydi
    assert not client.get("/api/me/subscriptions", headers=S).json()["linked"]
    member.add(77)
    say("/start " + code)
    st = client.post("/api/me/subscriptions/confirm", headers=S).json()
    assert st["linked"] and st["all_ok"] and start().status_code == 200
    member.clear()                                           # kanaldan chiqib ketsa, yana so‘raladi
    assert not client.get("/api/me/subscriptions?refresh=true", headers=S).json()["all_ok"]
    admin[0] = False                                         # bot kanalda admin emas: tekshirib bo‘lmaydi, hech kim to‘silmaydi
    assert client.get("/api/me/subscriptions?refresh=true", headers=S).json()["all_ok"]
    assert client.get("/api/me/subscriptions", headers=T).status_code == 403      # ustozlardan so‘ralmaydi
