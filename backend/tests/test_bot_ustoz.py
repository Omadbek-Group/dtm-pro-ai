"""Botda ustoz: login-parol bilan kirish, guruh ochish, taklif havolasi va reyting."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import bot, buttons  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_guruh_paroli import PW, teacher  # noqa: E402
from test_speaking import _init_data  # noqa: E402
import telegram  # noqa: E402

USTOZ, ALI, VALI = 9001, 9002, 9003


def text(bot):
    return bot.sent[-1][1]["text"]


def attempt(main, uid, percent, mock_id=None):
    with main.db() as c:
        c.execute("INSERT INTO attempts(user_id,kind,subject,title,blocks,started_at,deadline,submitted_at,status,percent,mock_id) VALUES(?,'subject',"
                  "'Kimyo','t','[{\"subject\": \"Kimyo\", \"question_ids\": []}]','2026-01-01T00:00:00','2026-01-01T00:00:00','2026-01-01T00:00:00','submitted',?,?)", (uid, percent, mock_id))


def test_teacher_signs_in_opens_group_and_sees_rating(client, main, T, bot):
    _, A = center(client, T, "Bot markazi", "botm_admin")
    K, B = teacher(client, A, "Kimyogar_b", "Kimyo"), teacher(client, A, "Biolog_b", "Biologiya")

    # kirish: parol chatda emas, ilova oynasida kiritiladi
    bot.say("/yana", USTOZ)
    assert {"text": "👨‍🏫 O‘qituvchiman", "callback_data": "/ustoz"} in buttons(bot.sent[-1][1])
    for cmd in ("/ustoz", "/guruh 11-A", "/guruhlar", "/test"):
        bot.say(cmd, USTOZ)
        assert buttons(bot.sent[-1][1])[0]["web_app"]["url"] == "https://dtm.example/?kirish=ustoz"
    me = _init_data({"id": USTOZ, "first_name": "Kimyogar"})
    assert client.post("/api/me/telegram/app", json=_init_data({"id": USTOZ}, token="1:evil"), headers=K).status_code == 401
    assert "ulandi" in client.post("/api/me/telegram/app", json=me, headers=K).json()["message"]
    assert "ulandi" in text(bot)
    n = len(bot.sent)
    client.post("/api/me/telegram/app", json=me, headers=K)
    assert len(bot.sent) == n                                            # qayta kirsa xabar takrorlanmaydi
    # Telegram ustozga parolsiz kirish bermaydi: ilova shu odamga o‘quvchi akkaunti ochadi
    assert client.post("/api/auth/telegram", json=me).json()["user"]["role"] == "student"
    bot.say("/start", USTOZ)
    assert "Assalomu alaykum, Kimyogar_b" in text(bot)

    # guruh: nom so‘raladi, javob qilib yoziladi
    bot.say("/guruhlar", USTOZ)
    assert "Hali guruhingiz yo‘q" in text(bot)
    bot.say("/guruh", USTOZ)
    assert bot.sent[-1][1]["reply_markup"]["force_reply"] is True
    bot.update(message={"chat": {"type": "private", "id": USTOZ}, "from": {"id": USTOZ}, "text": "11 - a", "reply_to_message": {"text": text(bot)}})
    g = client.get("/api/teacher/study-groups", headers=K).json()["groups"][0]
    link = f"https://t.me/dtm_test_bot?start=g_{g['code']}"
    assert g["name"] == "11-A" and link in text(bot) and g["code"] in bot.sent[-2][1]["text"]
    bot.say("/guruh 11-A", USTOZ)
    assert "allaqachon bor" in text(bot)

    # o‘quvchi havola bilan qo‘shiladi, akkaunt o‘zi ochiladi
    ids = {}
    for who, name in ((ALI, "Ali"), (VALI, "Vali")):
        bot.update(message={"chat": {"type": "private", "id": who}, "from": {"id": who, "first_name": name}, "text": "/start g_" + g["code"]})
        assert "«11-A» guruhiga qo‘shildingiz. Ustozingiz: Kimyogar_b" in text(bot)
        with main.db() as c:
            r = c.execute("SELECT id, tg_login FROM users WHERE tg_id=? AND role='student'", (who,)).fetchone()
        assert r["tg_login"] == who
        ids[name] = r["id"]
    bot.say("/start g_ZZZZZZ", ALI)
    assert "eskirgan" in text(bot)

    # boshqa guruhga adashib o‘tib ketmaydi
    g2 = client.post("/api/teacher/study-groups", json={"name": "10-B"}, headers=B).json()["code"]
    bot.say("/start g_" + g2, VALI)
    ask = buttons(bot.sent[-1][1])[0]["callback_data"]
    assert "10-B" in text(bot) and client.get("/api/teacher/study-groups", headers=B).json()["groups"][0]["students"] == 0
    assert ask == f"/start g_{g2} ok"

    # reyting: ustoz guruhini, o‘quvchi o‘z o‘rnini ko‘radi; e’lon qilinmagan mock natijasi o‘quvchiga bilinmaydi
    with main.db() as c:
        mock = c.execute("INSERT INTO mocks(title,kind,subject,starts_at,ends_at,results_at,created_at) VALUES('m','subject','Kimyo','2026-01-01T00:00:00','2026-01-02T00:00:00','2999-01-01T00:00:00','2026-01-01')").lastrowid
    attempt(main, ids["Ali"], 60)
    attempt(main, ids["Vali"], 80)
    attempt(main, ids["Ali"], 100, mock)
    bot.say("/guruhlar", USTOZ)
    bot.update(callback_query={"id": "q", "from": {"id": USTOZ}, "data": buttons(bot.sent[-1][1])[0]["callback_data"],
                               "message": {"chat": {"type": "private", "id": USTOZ}, "text": "menyu"}})
    assert "🏆 Reyting: 11-A" in text(bot) and "🥇 Ali: 80% (2 ta test)\n" in text(bot) + "\n" and "Vali: 80%" in text(bot)
    bot.say("/reyting", ALI)
    assert "🥇 Vali: 80% (1 ta test)\n🥈 Ali: 60% (1 ta test) 👈 siz" in text(bot) and "Saytdagi o‘rningiz" in text(bot)
    bot.say("/reyting g" + str(g["id"]), ALI)
    assert "👈 siz" in text(bot)                                         # o‘quvchi buyruq bilan ustoz reytingiga kira olmaydi
    client.post("/api/me/telegram/app", json=_init_data({"id": 9004}), headers=B)
    bot.say("/reyting g" + str(g["id"]), 9004)
    assert "Guruh topilmadi" in text(bot)                                # begona guruh
    with main.db() as c:
        c.execute("DELETE FROM mocks WHERE id=?", (mock,))
        c.execute("DELETE FROM attempts WHERE user_id IN (?,?)", tuple(ids.values()))


def test_long_rating_keeps_own_row(main):
    rows = [{"id": i, "name": f"O{i}", "avg": 100 - i, "attempts": 1} for i in range(50)] + [{"id": 99, "name": "Yangi", "avg": None, "attempts": 0}]
    out = main.rating_lines(rows, 44)
    assert out.count("ta test") == 31 and "45. O44: 56% (1 ta test) 👈 siz" in out and out.endswith("Test topshirmagan: 1 kishi")
    assert "Hali hech kim" in main.rating_lines(rows[-1:])


def test_key_file_channel_and_choosing_teacher(client, main, T, bot, monkeypatch):
    cid, A = center(client, T, "Kanal markazi", "kanal_admin")
    K = teacher(client, A, "Kimyogar_k", "Kimyo")
    teacher(client, A, "Tarixchi_k", "Tarix")
    client.post("/api/me/telegram/app", json=_init_data({"id": 9101}), headers=K)

    # kalit fayldan o‘qiladi, javobli fayl o‘quvchilarga berilmaydi
    files = {"kalit": "1-A 2-B 3-C 4-D".encode(), "bosh": "Kimyo fanidan savollar ro‘yxati".encode()}
    monkeypatch.setattr(telegram, "download", lambda fid: files[fid])

    def send_file(fid, caption="", who=9101):
        bot.update(message={"chat": {"type": "private", "id": who}, "from": {"id": who}, "caption": caption, "document": {"file_id": fid, "file_name": fid + ".txt"}})

    send_file("kalit", "Kimyo 11-A")
    with main.db() as c:
        t = c.execute("SELECT * FROM key_tests ORDER BY id DESC LIMIT 1").fetchone()
    assert (t["title"], t["key"], t["files"]) == ("Kimyo 11-A", "ABCD", "[]") and t["code"] in text(bot)
    send_file("bosh")
    assert "Javoblar topilmadi" in text(bot)
    send_file("kalit", "Nomi\n1a2")
    assert "⚠️" in text(bot)                                             # izohdagi xato kalit fayldagisi bilan almashtirilmaydi
    with main.db() as c:
        assert c.execute("SELECT MAX(id) AS m FROM key_tests").fetchone()["m"] == t["id"]

    # kanal: qo‘shish, almashtirish, olib tashlash
    bot.say("/kanal", 9101)
    assert "yo‘q" in text(bot) and "startchannel" in buttons(bot.sent[-1][1])[0]["url"] and len(buttons(bot.sent[-1][1])) == 1

    def made_admin(name):
        bot.update(my_chat_member={"chat": {"type": "channel", "id": -1, "title": name, "username": name}, "from": {"id": 9101},
                                   "old_chat_member": {"status": "left"}, "new_chat_member": {"status": "administrator"}})

    channel = lambda: client.get("/api/staff/telegram", headers=K).json()["channel"]  # noqa: E731
    made_admin("kimyo_bir")
    made_admin("kimyo_ikki")
    assert channel() == "@kimyo_bir @kimyo_ikki"
    bot.say("/kanal", 9101)
    bot.say(next(b["callback_data"] for b in buttons(bot.sent[-1][1]) if b["text"] == "❌ @kimyo_bir"), 9101)
    assert channel() == "@kimyo_ikki" and "@kimyo_bir olib tashlandi" in text(bot)

    # o‘quvchi ustozini tanlaydi, shundan keyin faqat o‘sha ustozning kanali so‘raladi
    bot.say("/ustozim", 9102)
    assert "guruh havolasini" in text(bot)
    client.post("/api/auth/telegram", json=_init_data({"id": 9102, "first_name": "Sardor"}))
    with main.db() as c:
        c.execute("UPDATE users SET center_id=?, study_subject='Kimyo' WHERE tg_id=9102 AND role='student'", (cid,))
    bot.left.add("@kimyo_ikki")
    bot.say("/ustozim", 9102)
    pick, = buttons(bot.sent[-1][1])                                     # faqat o‘z fanidagi ustoz
    assert pick["text"] == "Kimyogar_k, Kimyo"
    bot.say(pick["callback_data"], 9102)
    assert "Ustozingiz: Kimyogar_k" in bot.sent[-2][1]["text"] and "kimyo_ikki" in str(bot.sent[-1][1])
    bot.say("/ustozim 1", 9102)                                          # begona id tanlanmaydi
    with main.db() as c:
        assert c.execute("SELECT t.name FROM users u JOIN users t ON t.id=u.teacher_id WHERE u.tg_id=9102").fetchone()["name"] == "Kimyogar_k"

    bot.say("/kanal olib", 9102)
    assert channel() == "@kimyo_ikki"                                    # o‘quvchi kanalni o‘chira olmaydi
    bot.say("/kanal olib", 9101)
    assert channel() == "" and "olib tashlandi" in text(bot)
