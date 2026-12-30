"""Android ilova va Play Market talablari: akkauntni o‘zi o‘chirish, sayt va ilova bog‘lanishi, maxfiylik sahifasi."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_mustaqil import fresh  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def read(*p):
    return open(os.path.join(ROOT, *p), encoding="utf-8").read()


def test_student_deletes_own_account(client, main, T):
    h, u = fresh(client, "Ketuvchi")
    other, o = fresh(client, "Qoluvchi")
    mine, shared = main.save_media(b"faqat meniki", "png", private=True), main.save_media(b"ikkalamizniki", "png", private=True)
    with main.db() as c:
        c.execute("UPDATE users SET balance=7000, tg_id=909090 WHERE id=?", (u["id"],))
        c.execute("INSERT INTO bot_ism(tg_id,name) VALUES(909090,'Ketuvchi')")
        for uid, f in ((u["id"], mine), (u["id"], shared), (o["id"], shared)):
            c.execute("INSERT INTO topups(user_id,amount,receipt,created_at) VALUES(?,1000,?,'2026-12-30')", (uid, f))
    a = client.post("/api/attempts/start", json={"kind": "prava", "subject": "Tezlik"}, headers=h).json()
    assert a["status"] == "in_progress"
    assert client.post("/api/me/delete", json={"username": "boshqa"}, headers=h).status_code == 400
    assert client.post("/api/me/delete", json={"username": "teacher"}, headers=T).status_code == 403
    assert client.post("/api/me/delete", json={"username": " " + u["username"].upper()}, headers=h).status_code == 200
    assert client.get("/api/auth/me", headers=h).status_code == 401 and client.get("/api/auth/me", headers=other).status_code == 200
    with main.db() as c:
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        left = {t for t in tables if t != "audit_log" for col in ("user_id", "student_id")
                if col in [r[1] for r in c.execute(f"PRAGMA table_info({t})")] and c.execute(f"SELECT 1 FROM {t} WHERE {col}=?", (u["id"],)).fetchone()}
        assert not left and not c.execute("SELECT 1 FROM bot_ism WHERE tg_id=909090").fetchone()
        log = c.execute("SELECT detail FROM audit_log WHERE action='student.self_delete' AND target=?", (str(u["id"]),)).fetchone()[0]
        assert "7" in log and u["username"] not in log
    assert not os.path.exists(os.path.join(main.media_dir(), mine)) and os.path.exists(os.path.join(main.media_dir(), shared))


def test_app_and_site_point_at_each_other(client, main, monkeypatch):
    link = client.get("/.well-known/assetlinks.json").json()[0]["target"]
    gradle, strings, manifest = read("android", "app", "build.gradle"), read("android", "app", "src", "main", "res", "values", "strings.xml"), read("frontend", "public", "manifest.json")
    assert f"applicationId '{link['package_name']}'" in gradle and link["sha256_cert_fingerprints"] == [main.ANDROID_CERT]
    host = re.search(r'name="host"[^>]*>([^<]+)', strings)[1]
    assert f"https://{host}/?ilova=play" in strings and f'https://{host}\\"' in strings and "belgi-maska.png" in manifest
    monkeypatch.setenv("ANDROID_CERTS", "aa:bb, cc:dd")
    assert client.get("/.well-known/assetlinks.json").json()[0]["target"]["sha256_cert_fingerprints"] == ["AA:BB", "CC:DD"]


def test_key_is_never_in_the_repo():
    assert "keystore.properties" in read(".gitignore") and "storePassword key.storePassword" in read("android", "app", "build.gradle")
    assert "/akkaunt-ochirish.html" in read("frontend", "public", "maxfiylik.html")
