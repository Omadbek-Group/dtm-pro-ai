"""Saytga bot orqali kirish: sayt ikki xonali raqam ko‘rsatadi, odam botda aynan shu raqamni bosadi, sayt o‘zi ochiladi.

Raqam tanlash shart: begona odam boshlagan kirishni egasi bilmasdan bitta «Ha» bilan tasdiqlab yubormasin. So‘rov 5 daqiqa yashaydi,
bir marta ishlatiladi, bazada brauzer kalitining o‘zi emas, xeshi turadi.
"""
import random
import re
import secrets
from datetime import datetime, timedelta

import security

SCHEMA = """
CREATE TABLE IF NOT EXISTS bot_kirish(
    id TEXT PRIMARY KEY, key_hash TEXT NOT NULL, number INTEGER NOT NULL, tg_id INTEGER, user_id INTEGER, status TEXT NOT NULL DEFAULT 'wait',
    agent TEXT DEFAULT '', source TEXT DEFAULT '', created_at TEXT NOT NULL);
"""
MINUTES = 5


def device(agent: str) -> str:
    """Brauzer satridan odamga tushunarli nom."""
    find = lambda names: next((show for mark, show in names if mark in agent), "")      # noqa: E731
    os_ = find((("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"), ("Mac OS", "Mac"), ("Linux", "Linux")))
    app = find((("Edg", "Edge"), ("OPR", "Opera"), ("YaBrowser", "Yandex"), ("Firefox", "Firefox"), ("Chrome", "Chrome"), ("Safari", "Safari")))
    return ", ".join(x for x in (os_, app) if x) or "noma’lum qurilma"


def start(c, tg_id: int | None, agent: str, source: str, now: datetime) -> dict:
    c.execute("DELETE FROM bot_kirish WHERE created_at<?", ((now - timedelta(days=1)).isoformat(timespec="seconds"),))
    rid, key, number = secrets.token_hex(8), secrets.token_urlsafe(24), secrets.randbelow(90) + 10
    c.execute("INSERT INTO bot_kirish(id,key_hash,number,tg_id,agent,source,created_at) VALUES(?,?,?,?,?,?,?)",
              (rid, security.token_hash(key), number, tg_id, device(agent), source, now.isoformat(timespec="seconds")))
    return {"id": rid, "key": key, "number": number}


def find(c, rid: str, now: datetime):
    """Hali kutayotgan so‘rov; muddati o‘tgan yoki ishlatilgan bo‘lsa None."""
    return c.execute("SELECT * FROM bot_kirish WHERE id=? AND status='wait' AND created_at>?",
                     (rid, (now - timedelta(minutes=MINUTES)).isoformat(timespec="seconds"))).fetchone()


def finish(c, rid: str, status: str, user_id: int | None = None) -> bool:
    return bool(c.execute("UPDATE bot_kirish SET status=?, user_id=? WHERE id=? AND status='wait'", (status, user_id, rid)).rowcount)


def take(c, rid: str, key: str, now: datetime) -> tuple[str, int | None]:
    """Sayt so‘rayapti: (holat, kim). «ok» faqat bir marta qaytadi."""
    r = c.execute("SELECT * FROM bot_kirish WHERE id=? AND key_hash=?", (rid, security.token_hash(key))).fetchone()
    if not r or r["created_at"] <= (now - timedelta(minutes=MINUTES)).isoformat(timespec="seconds"):
        return "old", None
    if r["status"] == "ok":
        return ("ok", r["user_id"]) if c.execute("UPDATE bot_kirish SET status='used' WHERE id=? AND status='ok'", (rid,)).rowcount else ("old", None)
    return ("old" if r["status"] == "used" else r["status"]), None


def person(c, name: str) -> int | None:
    """Yozilgan nom kimning Telegram’i: @username yoki saytdagi login. Botga hech yozmagan odamga xabar yuborib bo‘lmaydi."""
    name = name.strip().lstrip("@").lower()
    if re.fullmatch(r"[a-z0-9_]{4,32}", name):
        r = c.execute("SELECT tg_id FROM bot_ism WHERE lower(name) LIKE ? ESCAPE '!'", ("%(@" + name.replace("_", "!_") + ")",)).fetchone()
        if r:
            return r["tg_id"]
    r = c.execute("SELECT tg_id, tg_login, role, tg_kirish FROM users WHERE username=?", (name,)).fetchone()
    if not r:
        return None
    return r["tg_login"] if r["role"] == "student" else r["tg_id"] if r["tg_kirish"] != 0 else None


def staff(c, tg_id: int) -> list:
    """Shu Telegram bilan kira oladigan ustoz va admin akkauntlari. Parol almashsa huquq o‘chadi, botni qayta ulash kerak."""
    return c.execute("SELECT id, name, username, subject FROM users WHERE role='teacher' AND tg_id=? AND IFNULL(tg_kirish,1)=1 ORDER BY id", (tg_id,)).fetchall()


def question(r) -> tuple[str, dict]:
    """Botdagi savol: uchta raqamdan saytdagisini tanlash."""
    nums = random.sample([n for n in range(10, 100) if n != r["number"]], 2) + [r["number"]]
    random.shuffle(nums)
    return (f"🔐 Saytga kirish\nQurilma: {r['agent']}\n\nSaytda ko‘rinib turgan raqamni bosing. Uni hech kimga aytmang.\n"
            "Kirishni siz boshlamagan bo‘lsangiz, «Men emas»ni bosing.",
            {"inline_keyboard": [[{"text": str(n), "callback_data": f"/kirish {r['id']} {n}"} for n in nums],
                                 [{"text": "🚫 Men emas", "callback_data": f"/kirish {r['id']} yoq"}]]})
