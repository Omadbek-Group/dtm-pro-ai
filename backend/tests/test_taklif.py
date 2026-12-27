"""Taklif va xatolar: kim nimani ko‘radi, chegaralar, bot buyrug‘i; savollar banki kengayganda eski savollar takrorlanmaydi."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import bot  # noqa: F401,E402
import bank_olimp  # noqa: E402
import taklif  # noqa: E402


def send(client, h, text="Kimyo testida xato bor", kind="xato"):
    return client.post("/api/feedback", json={"kind": kind, "text": text}, headers=h)


def test_developer_sees_all_and_others_only_their_own(client, S, T):
    assert client.get("/api/feedback").status_code == 401 and send(client, {}).status_code == 401
    r = client.post("/api/admin/teachers", json={"name": "Lola Karimova", "subject": "Biologiya",
                    "center_id": client.get("/api/choices", headers=S).json()["centers"][0]["id"]}, headers=T).json()
    L = login(client, r["username"], r["password"])
    assert send(client, S).status_code == 200 and send(client, L, "Xarita mashqi bo‘lsin", "taklif").status_code == 200
    assert [x["text"] for x in client.get("/api/feedback", headers=S).json()] == ["Kimyo testida xato bor"]
    assert [x["text"] for x in client.get("/api/feedback", headers=L).json()] == ["Xarita mashqi bo‘lsin"]
    rows = client.get("/api/feedback", headers=T).json()
    assert [(x["kind"], x["role"], x["done"]) for x in rows] == [("taklif", "teacher", 0), ("xato", "student", 0)]
    # faqat dasturchi yopadi; yopilgani pastga tushadi va yuborgan odam holatini ko‘radi
    for h in (S, L):
        assert client.put(f"/api/feedback/{rows[0]['id']}", json={"done": True}, headers=h).status_code == 403
    assert client.put(f"/api/feedback/{rows[0]['id']}", json={"done": True}, headers=T).status_code == 200
    assert [x["done"] for x in client.get("/api/feedback", headers=T).json()] == [0, 1]
    assert client.get("/api/feedback", headers=L).json()[0]["done"] == 1
    assert client.put("/api/feedback/9999", json={"done": True}, headers=T).status_code == 404


def test_limits(client, S):
    assert send(client, S, "   ab   ").status_code == 400 and send(client, S, "a" * 1001).status_code == 422
    assert send(client, S, kind="boshqa").status_code == 422
    assert [send(client, S, f"xabar raqami {i}").status_code for i in range(taklif.KUNIGA + 1)] == [200] * taklif.KUNIGA + [400]


def test_messages_go_away_with_the_account(client, main, S, T):
    send(client, S)
    with main.db() as c:
        sid = c.execute("SELECT id FROM users WHERE username='student'").fetchone()[0]
    assert client.delete(f"/api/teacher/students/{sid}", headers=T).status_code == 200
    assert client.get("/api/feedback", headers=T).json() == []


def test_bot(main, bot):
    bot.say("/taklif")
    assert "buyruqdan keyin" in bot.sent[-1][1]["text"]
    bot.say("/xato Quizda ikkita to‘g‘ri javob bor")
    assert "yetdi" in bot.sent[-1][1]["text"]
    with main.db() as c:
        assert [(r["kind"], r["text"]) for r in taklif.rows(c, None)] == [("xato", "Quizda ikkita to‘g‘ri javob bor")]


def test_bigger_bank_adds_only_new_questions(client, main):
    count = lambda c: c.execute("SELECT COUNT(*) FROM questions WHERE source=?", (bank_olimp.SOURCE,)).fetchone()[0]
    with main.db() as c:
        full = count(c)
        assert full == len(bank_olimp.rows())
        c.execute("DELETE FROM meta WHERE key='bank_olimp_v2'")
        c.execute("DELETE FROM questions WHERE source=? AND subject='Tanqidiy fikrlash'", (bank_olimp.SOURCE,))
        main.migrate_pool_bank(c, "bank_olimp_v2", bank_olimp)
        assert count(c) == full
