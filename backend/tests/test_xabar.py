"""Bot o‘zi yuboradigan xabarlar: eslatma, natija e’loni, ota-ona hisoboti va ustozning guruhga xabari."""
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_bot_ustoz import text  # noqa: E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_guruh_paroli import teacher  # noqa: E402
from test_speaking import _init_data  # noqa: E402
import xabar  # noqa: E402

ONA, OTA, USTOZ, ALI = 9101, 9102, 9103, 9104
SUN = datetime(2031, 1, 5, 19, 0)      # yakshanba


def iso(d):
    return d.isoformat(timespec="seconds")


def attempt(c, uid, percent, at, mock_id=None, title="Kimyo testi"):
    return c.execute("INSERT INTO attempts(user_id,kind,subject,title,blocks,started_at,deadline,submitted_at,status,percent,mock_id) "
                     "VALUES(?,'dtm','Kimyo',?,'[]',?,?,?,'submitted',?,?)", (uid, title, iso(at), iso(at), iso(at), percent, mock_id)).lastrowid


def mock(c, starts, results, price=0):
    return c.execute("INSERT INTO mocks(title,kind,starts_at,ends_at,results_at,price) VALUES('Sinov mock','dtm',?,?,?,?)",
                     (iso(starts), iso(starts + timedelta(hours=2)), iso(results), price)).lastrowid


def test_parent_report(client, main, S, bot):
    uid = client.get("/api/auth/me", headers=S).json()["id"]
    url = client.get("/api/me/parents", headers=S).json()["url"]
    assert url == client.get("/api/me/parents", headers=S).json()["url"]             # havola har ochilganda almashmaydi
    code = url.split("start=")[1]
    bot.say("/ota")
    assert url in text(bot)
    bot.say("/start " + code)
    assert "ota-onangiz uchun" in text(bot)                                          # o‘quvchi o‘ziga ulanmaydi
    bot.say("/start p_" + "0" * 18, ONA)
    assert "eskirgan" in text(bot)
    bot.say("/farzandim", ONA)
    assert "ulanmagan" in text(bot)
    bot.say("/start " + code, ONA)
    assert bot.sent[-2][1]["chat_id"] == ONA and "Ulandi" in bot.sent[-2][1]["text"]
    assert bot.sent[-1][1]["chat_id"] == ME                                          # o‘quvchi kim ulanganini biladi
    n = len(bot.sent)
    bot.say("/start " + code, ONA)
    assert len(bot.sent) == n + 1 and len(client.get("/api/me/parents", headers=S).json()["parents"]) == 1
    for i in range(3):
        bot.say("/start " + code, OTA + 50 + i)
    bot.say("/start " + code, OTA)
    assert "ko‘pi bilan 4" in text(bot)

    with main.db() as c:
        c.execute("DELETE FROM parents WHERE tg_id>=?", (OTA + 50,))
        hidden = mock(c, SUN - timedelta(days=1), SUN + timedelta(days=1))
        ids = [attempt(c, uid, 60, SUN - timedelta(days=1)), attempt(c, uid, 80, SUN - timedelta(days=2)),
               attempt(c, uid, 40, SUN - timedelta(days=9)), attempt(c, uid, 11, SUN - timedelta(hours=20), hidden, "Yopiq mock")]
        r = xabar.report(c, uid, SUN)
        assert "2 ta test, o‘rtacha 70%, oldingi haftada 40%" in r and "Yopiq" not in r
        assert "ishlamadi" in xabar.report(c, uid, SUN + timedelta(days=60))
        week = lambda at: [x for x in xabar.claim(c, at) if x[0] == ONA]             # noqa: E731
        assert not week(SUN - timedelta(minutes=1)) and not week(SUN + timedelta(days=1))
        assert len(week(SUN)) == 1 and not week(SUN + timedelta(minutes=5))          # haftada bir marta
        assert len(week(SUN + timedelta(days=7))) == 1
        c.execute(f"DELETE FROM attempts WHERE id IN ({','.join(map(str, ids))})")
        c.execute("DELETE FROM mocks WHERE id=?", (hidden,))

    client.delete("/api/me/parents", headers=S)
    d = client.get("/api/me/parents", headers=S).json()
    assert d["parents"] == [] and d["url"] != url
    bot.say("/start " + code, ONA)
    assert "eskirgan" in text(bot)                                                   # to‘xtatilgach eski havola o‘ladi
    bot.say("/start " + d["url"].split("start=")[1], ONA)
    bot.say("/farzandim uzish", ONA)
    assert "to‘xtatildi" in text(bot) and client.get("/api/me/parents", headers=S).json()["parents"] == []
    assert client.get("/api/me/parents").status_code == 401


def test_mock_reminder_and_results(client, main, S, bot):
    uid = client.get("/api/auth/me", headers=S).json()["id"]
    at = datetime(2031, 3, 3, 10, 0)
    with main.db() as c:
        free, paid = mock(c, at, at + timedelta(hours=5)), mock(c, at, at + timedelta(hours=5), price=1000)
        for m in (free, paid):
            c.execute("INSERT INTO registrations(mock_id,user_id,paid,created_at) VALUES(?,?,0,'')", (m, uid))
        assert xabar.claim(c, at - timedelta(minutes=61)) == []
        got = xabar.claim(c, at - timedelta(minutes=60))
        assert len(got) == 1 and got[0][0] == ME and "10:00" in got[0][1]            # to‘lanmagan mockka eslatma yo‘q
        assert xabar.claim(c, at - timedelta(minutes=30)) == [] == xabar.claim(c, at)
        a = attempt(c, uid, 50, at + timedelta(hours=1), free)
        assert xabar.claim(c, at + timedelta(hours=4, minutes=59)) == []             # e’longacha hech narsa aytilmaydi
        assert [x[2] for x in xabar.claim(c, at + timedelta(hours=5))] == ["results"]
        assert xabar.claim(c, at + timedelta(hours=5, minutes=1)) == []
        c.execute("DELETE FROM sent")
        assert xabar.claim(c, at + timedelta(hours=8)) == []                         # eski natijalar yog‘ilmaydi
        c.execute("DELETE FROM attempts WHERE id=?", (a,))
        c.execute("DELETE FROM mocks WHERE id IN (?,?)", (free, paid))


def test_teacher_message_and_event_notices(client, main, S, T, bot, monkeypatch):
    monkeypatch.setattr(main, "later", lambda _s, fn, *a: fn(*a))
    monkeypatch.setattr(main.time, "sleep", lambda *_: None)
    main.GROUP_MESSAGE.clear()
    _, A = center(client, T, "Xabar markazi", "xabar_admin")
    K, B = teacher(client, A, "Kimyogar_x", "Kimyo"), teacher(client, A, "Biolog_x", "Biologiya")
    client.post("/api/me/telegram/app", json=_init_data({"id": USTOZ, "first_name": "K"}), headers=K)
    g = client.post("/api/teacher/study-groups", json={"name": "9-X"}, headers=K).json()
    path = f"/api/teacher/study-groups/{g['id']}/message"
    assert client.post(path, json={"text": "salom"}, headers=K).status_code == 422   # guruh bo‘sh
    bot.update(message={"chat": {"type": "private", "id": ALI}, "from": {"id": ALI, "first_name": "Ali"}, "text": "/start g_" + g["code"]})
    assert client.post(path, json={"text": "salom"}, headers=B).status_code == 404   # begona guruh
    assert client.post(path, json={"text": "salom"}, headers=S).status_code == 403
    assert client.post(path, json={"text": "  "}, headers=K).status_code == 422
    assert "1 o‘quvchiga" in client.post(path, json={"text": "Read chapter 5"}, headers=K).json()["message"]
    p = bot.sent[-1][1]
    assert p["chat_id"] == ALI and p["text"].endswith("Read chapter 5") and p["_asis"]   # inglizcha so‘z buzilmaydi

    bot.say("/guruhlar", USTOZ)
    assert any(b.get("callback_data") == f"/xabar {g['id']}" for b in buttons(bot.sent[-1][1]))
    bot.say(f"/xabar {g['id']}", USTOZ)
    ask = text(bot)
    bot.update(message={"chat": {"type": "private", "id": USTOZ}, "from": {"id": USTOZ}, "text": "Ertaga dars 9 da\n12345", "reply_to_message": {"text": ask}})
    assert bot.sent[-2][1]["chat_id"] == ALI and bot.sent[-2][1]["text"].endswith("Ertaga dars 9 da\n12345") and bot.sent[-1][1]["chat_id"] == USTOZ
    n = len(bot.sent)
    bot.update(message={"chat": {"type": "private", "id": ALI}, "from": {"id": ALI}, "text": "spam", "reply_to_message": {"text": ask}})
    assert all(x["chat_id"] == ALI and "spam" not in x["text"] for _, x in bot.sent[n:])   # o‘quvchi guruhga yoza olmaydi
    for _ in range(18):
        client.post(path, json={"text": "x"}, headers=K)
    assert client.post(path, json={"text": "x"}, headers=K).status_code == 429

    # to‘lov va yozma ish natijasi o‘quvchining botiga boradi; qayta baholansa takrorlanmaydi
    uid = client.get("/api/auth/me", headers=S).json()["id"]
    with main.db() as c:
        tid = c.execute("INSERT INTO topups(user_id,amount,status,created_at) VALUES(?,5000,'pending','2026-01-01T00:00:00')", (uid,)).lastrowid
        wid = c.execute("INSERT INTO writings(user_id,subject,title,body,created_at) VALUES(?,'Kimyo','Insho','matn','2026-01-01T00:00:00')", (uid,)).lastrowid
    assert client.post(f"/api/teacher/topups/{tid}/decide", json={"approve": False, "reason": "Chek o‘qilmadi"}, headers=T).status_code == 200
    assert bot.sent[-1][1]["chat_id"] == ME and "Chek o‘qilmadi" in text(bot)
    assert client.post(f"/api/writings/{wid}/grade", json={"score": 77}, headers=T).status_code == 200
    assert bot.sent[-1][1]["chat_id"] == ME and "Insho" in text(bot) and "77" not in text(bot)
    n = len(bot.sent)
    client.post(f"/api/writings/{wid}/grade", json={"score": 78}, headers=T)
    assert len(bot.sent) == n
    with main.db() as c:
        c.execute("DELETE FROM topups WHERE id=?", (tid,))
        c.execute("DELETE FROM writings WHERE id=?", (wid,))
