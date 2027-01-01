"""Haqiqiy odamlar soni: demo va sinov akkauntlari hisoblanmaydi, bot va saytga kirganlar bir martadan sanaladi."""
import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import odam  # noqa: E402
import telegram  # noqa: E402


def add(c, username, name="Ali", tg=None):
    return c.execute("INSERT INTO users(username,password_hash,name,role,tg_id,created_at) VALUES(?,'x',?,'student',?,'2026-01-01T10:00:00')",
                     (username, name, tg)).lastrowid


def test_only_real_people_are_counted(client, main, S, T, monkeypatch):
    sent = []
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", lambda method, **k: sent.append((method, k)) or {})
    monkeypatch.setattr(main, "bot_missing_channels", lambda tg_id: [])
    people = lambda: client.get("/api/public/overview").json()["stats"]["people"]
    was = people()
    client.get("/api/auth/me", headers=S)                    # demo o‘quvchi kirdi: son o‘zgarmaydi
    with main.db() as c:
        add(c, "claude_sinov", tg=900)
        real = add(c, "haqiqiy", tg=901)
        c.execute("INSERT INTO attempts(user_id,kind,status,started_at,blocks,deadline,title) VALUES(?,'dtm','submitted','2026-01-01T10:00:00','[]','2026-01-01T13:00:00','DTM')", (real,))
        tok = main.issue_token(c, real)
    now = people()
    assert (now["web"], now["bot"], now["exams"], now["web_today"]) == (was["web"] + 1, was["bot"] + 1, was["exams"] + 1, was["web_today"])
    for _ in range(2):
        assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + tok}).status_code == 200
    assert people()["web_today"] == was["web_today"] + 1

    def write(tg_id, text, kind="private"):
        main.telegram_update({"message": {"text": text, "chat": {"type": kind, "id": tg_id}, "from": {"id": tg_id}}})
    write(901, "/start")                                     # Telegram’i ulangan odam ikki marta sanalmaydi
    write(902, "/start"), write(902, "/statistika"), write(903, "salom", "group")
    now = people()
    assert now["bot"] == was["bot"] + 2 and now["bot_today"] == was["bot_today"] + 2
    stat = [p["text"] for m, p in sent if m == "sendMessage"][-1]
    assert f"Botga jami kirgan: {now['bot_all']} kishi, hozir botda: {now['bot']} " in stat and f"Saytda: {now['web']} o‘quvchi" in stat
    assert client.get("/api/admin/system", headers=T).json()["people"] == now


def test_demo_student_is_removed_when_demo_is_off(main, monkeypatch):
    main.init_db()
    with main.db() as c:
        demo = c.execute("SELECT id FROM users WHERE username='student'").fetchone()[0]
        c.execute("INSERT INTO attempts(user_id,kind,status,started_at,blocks,deadline,title) VALUES(?,'dtm','submitted','2026-01-01T10:00:00','[]','2026-01-01T13:00:00','DTM')", (demo,))
        real = add(c, "qoladigan", "Demo O‘quvchi")            # ismi o‘xshash haqiqiy odamga tegilmaydi
    monkeypatch.setenv("DEMO_ACCOUNTS", "0")
    monkeypatch.setenv("ADMIN_PASSWORD", "Maxfiy-Admin-77")
    with TestClient(main.app):
        with main.db() as c:
            assert c.execute("SELECT COUNT(*) FROM users WHERE id=?", (demo,)).fetchone()[0] == 0
            assert c.execute("SELECT COUNT(*) FROM attempts WHERE user_id=?", (demo,)).fetchone()[0] == 0
            assert c.execute("SELECT COUNT(*) FROM users WHERE id=? OR username='teacher'", (real,)).fetchone()[0] == 2


def test_who_came_left_and_is_active(client, main, S, T, monkeypatch):
    sent, blocked, outside = [], {802}, {803}

    def api(method, **p):
        if method == "sendChatAction" and p["chat_id"] in blocked:
            raise telegram.TgError("Forbidden: bot was blocked by the user")
        if method == "getMe":
            return {"id": 999, "username": "dtm_test_bot"}
        if method == "getChatMember":
            return {"status": "administrator" if p["user_id"] == 999 else "left" if p["user_id"] in outside else "member"}
        sent.append((method, p))
        return {"title": "DTM"} if method == "getChat" else {}

    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", api)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)
    telegram._me.clear()
    day = main.ts(main.now())[:10]
    old = (main.now() - main.timedelta(days=10)).date().isoformat()
    with main.db() as c:
        c.execute("DELETE FROM bot_odam"), c.execute("DELETE FROM bot_holat"), c.execute("DELETE FROM meta WHERE key='bot_check'")
        c.execute("UPDATE users SET tg_id=NULL"), c.execute("DELETE FROM parents")
        for who, d in ((801, day), (802, old), (803, old), (804, day)):
            odam.bot_seen(c, who, d)
    stats = lambda: client.get("/api/admin/system", headers=T).json()["bot_people"]      # noqa: E731
    s = stats()
    assert (s["now"], s["new"], s["active"], s["left_all"], s["checked"]) == (4, [2, 2, 4], [2, 2, 4], 0, None)

    main.check_bot_people()
    s = stats()                                              # 802 oldin bloklagan: qachonligi noma’lum, faqat jamida
    assert (s["now"], s["left"], s["left_all"], s["sub"], s["unsub"]) == (3, [0, 0, 0], 1, 2, 1) and s["checked"]
    assert s["all"] == 4 and s["idle"] == [1, 0]            # jami kamaymaydi: 803 bir haftadan beri kirmagan
    n = len(sent)
    main.check_bot_people()                                  # kuniga bir marta
    assert len(sent) == n

    def member(who, status):
        main.telegram_update({"my_chat_member": {"chat": {"type": "private", "id": who}, "from": {"id": who}, "new_chat_member": {"status": status}}})
    member(801, "kicked")
    s = stats()
    assert (s["now"], s["left"], s["left_all"], s["sub"]) == (2, [1, 1, 1], 2, 1)
    member(801, "member")
    assert (stats()["now"], stats()["left_all"], stats()["sub"]) == (3, 1, 2)

    # chiqib ketganlar sonini faqat dasturchi ko‘radi
    def write(who):
        main.telegram_update({"message": {"text": "/statistika", "chat": {"type": "private", "id": who}, "from": {"id": who}}})
        return sent[-1][1]["text"]
    assert "Chiqib ketgan" not in write(804)
    with main.db() as c:
        c.execute("UPDATE users SET tg_id=804 WHERE username='teacher'")
    assert "Hozir botda: 3 kishi" in write(804) and "obuna emas: 1" in write(804)
    # ro‘yxat: ismi bilan, faqat dasturchiga
    kb = [b["callback_data"] for row in sent[-1][1]["reply_markup"]["inline_keyboard"] for b in row]
    assert kb == [*("/odamlar " + k for k in odam.LISTS), "/hammaga", "/nazorat"]

    def people(who, kind):
        main.telegram_update({"message": {"text": "/odamlar " + kind, "chat": {"type": "private", "id": who}, "from": {"id": who, "first_name": "Bosh"}}})
        return sent[-1][1]["text"]
    main.telegram_update({"my_chat_member": {"chat": {"type": "private", "id": 801, "first_name": "Vali", "username": "vali_1"}, "from": {"id": 801},
                                             "new_chat_member": {"status": "kicked"}}})
    d = f"{day[8:]}.{day[5:7]}.{day[:4]}"
    full = write(804)
    assert "🌐 Sayt" in full and "Savollar bazasi" in full and "ustoz testlari" in full and len(full) < 4096
    left = people(804, "chiqqan")
    assert "2 kishi" in left
    assert f"Vali (@vali_1) — {d}" in left and "Ismi noma’lum — sanasi noma’lum" in left
    assert "4 kishi" in people(804, "kirgan") and f"Bosh — {d}" in people(804, "faol") and "Vali" not in people(804, "faol")
    assert "1 kishi" in people(804, "obunasiz")
    assert "Vali" not in people(801, "chiqqan") and "reply_markup" not in sent[-1][1]
    with main.db() as c:
        for i in range(odam.SHOW + 5):
            odam.save_name(c, {"id": 70000 + i, "first_name": "I" * 64, "last_name": "F" * 64, "username": "u" * 32})
            odam.bot_seen(c, 70000 + i, day)
    full = people(804, "kirgan")
    assert "Yana 9 kishi" in full and len(full) < 4096         # Telegram xabari 4096 belgigacha
    assert "bot_people" not in client.get("/api/public/overview").text and client.get("/api/admin/system", headers=S).status_code == 403
    telegram._me.clear()


def test_owner_hears_about_new_people(client, main, monkeypatch):
    sent = []
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", lambda method, **p: sent.append((method, p)) or {})
    monkeypatch.setattr(main, "bot_missing_channels", lambda tg_id: [])
    day = main.ts(main.now())[:10]
    with main.db() as c:
        c.execute("DELETE FROM bot_odam"), c.execute("DELETE FROM bot_holat"), c.execute("DELETE FROM parents"), c.execute("UPDATE users SET tg_id=NULL")
        c.execute("UPDATE users SET tg_id=901 WHERE username='teacher'")
        add(c, "eski_odam", tg=905)
        c.execute("UPDATE users SET created_at=? WHERE id=?", (day + "T08:00:00", add(c, "bugungi", tg=906)))

    def notes(who, **frm):
        sent.clear()
        main.telegram_update({"message": {"text": "/start", "chat": {"type": "private", "id": who}, "from": {"id": who, **frm}}})
        return [p["text"] for _, p in sent if p.get("chat_id") == 901 and "Yangi obunachi" in p.get("text", "")]
    note, = notes(904, first_name="Vali", username="vali_1")
    assert "Vali (@vali_1)" in note and "Jami kirgan: 4 kishi, bugun yangi: 1, hozir botda: 4" in note
    assert notes(904, first_name="Vali") == []                 # ikkinchi xabar yangi odam emas
    assert notes(905) == [] and len(notes(906)) == 1           # hisobdan oldin ulangan odam yangi emas, bugun ilovadan kirgan — yangi
    assert notes(901) == []                                    # bosh adminning o‘zi haqida xabar kelmaydi


def test_bot_admin_is_remembered_by_id(client, main, monkeypatch):
    sent = []
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", lambda method, **p: sent.append((method, p)) or {})
    monkeypatch.setattr(main, "bot_missing_channels", lambda tg_id: [])
    monkeypatch.setattr(main, "later", lambda s, fn, *a: sent.append(("later", a)))
    with main.db() as c:
        c.execute("DELETE FROM meta WHERE key='bot_admin'"), c.execute("UPDATE users SET tg_id=NULL"), c.execute("DELETE FROM bot_odam")

    def write(who, text, name="", cb=False):
        sent.clear()
        m = {"message_id": 9, "date": int(main.time.time()), "text": text, "chat": {"type": "private", "id": who}, "from": {"id": who, "username": name}}
        main.telegram_update({"callback_query": {"id": "q", "from": m["from"], "data": text, "message": m}} if cb else {"message": m})
        return [p["text"] for k, p in sent if k == "sendMessage" and p["chat_id"] == who][-1]
    assert "Faqat sizga" not in write(910, "/statistika", "Teacher_texn0")
    assert "Faqat sizga" in write(911, "/statistika", "teacher_TEXNO")
    assert write(911, "/hammaga") == main.ALL_ASK and "Yuborilyapti" in write(911, "/hammaga 55", cb=True)      # saytda akkaunti yo‘q bo‘lsa ham
    assert "Faqat sizga" not in write(912, "/statistika", "Teacher_texno")      # @nom boshqaga o‘tdi: adminlik o‘tmaydi
    write(913, "/start")
    assert [p["chat_id"] for k, p in sent if k == "sendMessage" and "Yangi obunachi" in p["text"]] == [911]      # faqat adminga
    assert "@Teacher_texno" in write(913, "/help")


def test_message_to_everyone(client, main, T, monkeypatch):
    calls, fail, jobs = [], {902: "Forbidden: bot was blocked by the user", 903: "Bad Gateway"}, []

    def api(method, **p):
        calls.append((method, p))
        if method == "copyMessage" and p["chat_id"] in fail:
            raise telegram.TgError(fail[p["chat_id"]])
        return {}
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", api)
    monkeypatch.setattr(main, "bot_missing_channels", lambda tg_id: [])
    waits = []
    monkeypatch.setattr(main.time, "sleep", waits.append)
    monkeypatch.setattr(main, "later", lambda s, fn, *a: jobs.append((fn, a)))
    with main.db() as c:
        c.execute("DELETE FROM bot_odam"), c.execute("DELETE FROM bot_holat"), c.execute("DELETE FROM parents"), c.execute("UPDATE users SET tg_id=NULL")
        c.execute("UPDATE users SET tg_id=901 WHERE username='teacher'")
        for who in (901, 902, 903, 904, 905):
            odam.bot_seen(c, who, "2026-01-01")
        odam.bot_left(c, 905, "2026-01-02")                   # chiqib ketganga yuborilmaydi
    copies = lambda: [p["chat_id"] for m, p in calls if m == "copyMessage"]      # noqa: E731
    said = lambda: [p["text"] for m, p in calls if m == "sendMessage"][-1]       # noqa: E731

    def write(who, **m):
        main.telegram_update({"message": {"message_id": 55, "chat": {"type": "private", "id": who}, "from": {"id": who}, **m}})

    def press(who, data, age=0):
        main.telegram_update({"callback_query": {"id": "q", "from": {"id": who}, "data": data, "message": {
            "message_id": 60, "date": int(main.time.time()) - age, "chat": {"type": "private", "id": who}, "text": "?"}}})

    write(904, text="/hammaga")                                # begona odam yubora olmaydi
    assert "faqat bosh admin" in said()
    write(904, reply_to_message={"text": main.ALL_ASK}, text="Reklama")
    press(904, "/hammaga 55")
    write(901, text="/hammaga 55")                             # tasdiqlash faqat tugma bilan
    assert not jobs and "eskirgan" in said()
    write(901, text="/hammaga")
    assert said() == main.ALL_ASK
    write(901, reply_to_message={"text": main.ALL_ASK}, photo=[{"file_id": "x"}], caption="Yangi test 1a2b")
    assert "4 kishiga" in said() and not jobs and not copies()      # tasdiqsiz hech kimga ketmaydi
    press(901, "/hammaga 55", age=90000)
    assert not jobs and "eskirgan" in said()

    press(901, "/hammaga 55")
    fn, args = jobs.pop()
    fn(*args)
    assert sorted(copies()) == [901, 902, 903, 904] and calls[-2][1]["message_id"] == 55 and calls[-2][1]["from_chat_id"] == 901
    assert "2 kishiga yetdi" in said() and "bloklagan: 1" in said() and "Yuborilmadi: 1" in said()
    calls.clear(), fail.clear()
    main.announce(901, 55)                                     # qayta bosilsa faqat yetmay qolganga boradi
    assert copies() == [903] and "1 kishiga yetdi" in said()

    fail[904] = "Too Many Requests: retry after 7"
    waits.clear(), calls.clear()
    main.announce(901, 56)
    assert 8 in waits and copies().count(904) == 2             # Telegram so‘ragan vaqt kutib, yana bir marta uriniladi


def test_total_grows_with_every_new_person(client, main, monkeypatch):
    """Xato shunday edi: bugun yangi 5 deb turib, umumiy son o‘zgarmasdi."""
    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", lambda method, **p: {})
    monkeypatch.setattr(main, "bot_missing_channels", lambda tg_id: [])
    day = main.ts(main.now())[:10]
    with main.db() as c:
        c.execute("DELETE FROM bot_odam"), c.execute("DELETE FROM bot_holat"), c.execute("DELETE FROM parents"), c.execute("UPDATE users SET tg_id=NULL")
        add(c, "ilova_eski", tg=921)                           # oldin ilovadan kirgan, botga hali yozmagan

    def b():
        with main.db() as c:
            return odam.bot_stats(c, day)

    def write(who, text="/help"):
        main.telegram_update({"message": {"text": text, "chat": {"type": "private", "id": who}, "from": {"id": who, "first_name": "A"}}})
    assert (b()["all"], b()["new"][0]) == (1, 0)
    write(921)                                                # eski odam: jami ham, yangi ham o‘zgarmaydi
    assert (b()["all"], b()["new"], b()["active"][0]) == (1, [0, 0, 0], 1)      # akkaunti 2026-01-01 da ochilgan, 30 kundan eski
    for who in (922, 923, 922):
        write(who)
    assert (b()["all"], b()["new"][0], b()["now"]) == (3, 2, 3)      # qayta yozgan ikki marta sanalmaydi
    main.bot_visit({"id": 924, "first_name": "B"}, wrote=False)      # faqat ilovani ochdi, keyin botga yozdi
    write(924)
    assert (b()["all"], b()["new"][0]) == (4, 3)
    main.telegram_update({"my_chat_member": {"chat": {"type": "private", "id": 922}, "from": {"id": 922}, "new_chat_member": {"status": "kicked"}}})
    s = b()
    assert (s["all"], s["now"], s["left_all"]) == (4, 3, 1) and s["all"] == s["now"] + s["left_all"]
    write(922)
    assert b()["now"] == 4
    with main.db() as c:
        c.execute("UPDATE bot_odam SET last_day='2026-01-02' WHERE tg_id=923")
    assert b()["idle"] == [1, 1]
    main.telegram_update({"poll_answer": {"poll_id": "yo‘q", "user": {"id": 923}, "option_ids": [0]}})
    main.telegram_update({"poll_answer": {"poll_id": "yo‘q", "user": {"id": 999}, "option_ids": [0]}})      # guruhdagi begona: botga kirmagan
    assert b()["idle"] == [0, 0] and b()["all"] == 4
    with main.db() as c:
        text = odam.dev_text(odam.bot_stats(c, day))
    assert "Botga jami kirgan: 4" in text and all(x in text for x in ("Bugun", "7 kun", "30 kun", "Nofaol"))
