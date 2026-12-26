"""Haqiqiy odamlar soni: saytda ro‘yxatdan o‘tganlar va botga kirganlar. Demo va sinov akkauntlari hisobga kirmaydi."""

SCHEMA = """
CREATE TABLE IF NOT EXISTS bot_odam(tg_id INTEGER PRIMARY KEY, first_day TEXT NOT NULL, last_day TEXT NOT NULL);
"""
SINOV = "('student','claude_sinov')"      # demo o‘quvchi va jonli saytni tekshiradigan akkaunt


def bot_seen(c, tg_id: int, day: str) -> None:
    c.execute("INSERT INTO bot_odam(tg_id,first_day,last_day) VALUES(?,?,?) "
              "ON CONFLICT(tg_id) DO UPDATE SET last_day=excluded.last_day WHERE last_day<>excluded.last_day", (tg_id, day, day))


def stats(c, day: str) -> dict:
    one = lambda sql, *a: c.execute(sql, a).fetchone()[0]
    real = f"FROM users WHERE role='student' AND username NOT IN {SINOV}"
    return {
        "web": one(f"SELECT COUNT(*) {real}"),
        "web_new": one(f"SELECT COUNT(*) {real} AND substr(created_at,1,10)=?", day),
        "web_today": one(f"SELECT COUNT(*) {real} AND seen=?", day),
        # hisob boshlanishidan oldin kelganlar ham: Telegram’i akkauntga yoki farzandiga ulanganlar
        "bot": one("SELECT COUNT(*) FROM (SELECT tg_id FROM bot_odam UNION SELECT tg_id FROM parents "
                   f"UNION SELECT tg_id FROM users WHERE tg_id IS NOT NULL AND username NOT IN {SINOV})"),
        "bot_new": one("SELECT COUNT(*) FROM bot_odam WHERE first_day=?", day),
        "bot_today": one("SELECT COUNT(*) FROM bot_odam WHERE last_day=?", day),
        "exams": one(f"SELECT COUNT(*) FROM attempts WHERE status='submitted' AND user_id IN (SELECT id {real})"),
    }


def bot_text(s: dict) -> str:
    return (f"📊 DTM PRO AI statistikasi\n\n👥 Saytda: {s['web']} o‘quvchi (bugun kirgan: {s['web_today']}, yangi: {s['web_new']})\n"
            f"🤖 Botda: {s['bot']} kishi (bugun kirgan: {s['bot_today']})\n📝 Yechilgan imtihonlar: {s['exams']}\n\nDemo va sinov akkauntlari hisoblanmagan.")
