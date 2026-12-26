"""Haqiqiy odamlar soni: demo va sinov akkauntlari hisoblanmaydi, bot va saytga kirganlar bir martadan sanaladi."""
import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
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
    assert f"Botda: {now['bot']} kishi" in sent[-1][1]["text"] and f"Saytda: {now['web']} o‘quvchi" in sent[-1][1]["text"]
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
