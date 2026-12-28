"""Haqiqiy odamlar soni: saytda ro‘yxatdan o‘tganlar va botga kirganlar. Demo va sinov akkauntlari hisobga kirmaydi."""
from datetime import date, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS bot_odam(tg_id INTEGER PRIMARY KEY, first_day TEXT NOT NULL, last_day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bot_holat(tg_id INTEGER PRIMARY KEY, left_day TEXT NOT NULL DEFAULT '', sub INTEGER);
CREATE TABLE IF NOT EXISTS bot_ism(tg_id INTEGER PRIMARY KEY, name TEXT NOT NULL);
"""
SINOV = "('student','claude_sinov')"      # demo o‘quvchi va jonli saytni tekshiradigan akkaunt


def save_name(c, who: dict) -> None:
    """Telegram’dagi ism va @username: dasturchi ro‘yxatda kimligini ko‘rsin."""
    name = f"{who.get('first_name') or ''} {who.get('last_name') or ''}".strip()[:30] + (f" (@{who['username']})" if who.get("username") else "")
    if name.strip():
        c.execute("INSERT INTO bot_ism(tg_id,name) VALUES(?,?) ON CONFLICT(tg_id) DO UPDATE SET name=excluded.name WHERE name<>excluded.name",
                  (who["id"], name.strip()))


def bot_seen(c, tg_id: int, day: str) -> None:
    c.execute("INSERT INTO bot_odam(tg_id,first_day,last_day) VALUES(?,?,?) "
              "ON CONFLICT(tg_id) DO UPDATE SET last_day=excluded.last_day WHERE last_day<>excluded.last_day", (tg_id, day, day))


# hisob boshlanishidan oldin kelganlar ham: Telegram’i akkauntga yoki farzandiga ulanganlar
KNOWN = f"SELECT tg_id FROM bot_odam UNION SELECT tg_id FROM parents UNION SELECT tg_id FROM users WHERE tg_id IS NOT NULL AND username NOT IN {SINOV}"
GONE = "SELECT tg_id FROM bot_holat WHERE left_day<>''"


def bot_left(c, tg_id: int, day: str) -> None:
    """day — botni bloklagan kuni («-» — qachonligi noma’lum), '' — qaytib keldi."""
    c.execute("INSERT INTO bot_holat(tg_id,left_day) VALUES(?,?) ON CONFLICT(tg_id) DO UPDATE SET left_day=excluded.left_day", (tg_id, day))


def save_check(c, rows: list[tuple]) -> None:
    """Kunlik tekshiruv: (tg_id, bloklaganmi, obunami). Obuna None — tekshirib bo‘lmadi, eski javob qoladi."""
    for tg_id, gone, sub in rows:
        c.execute("INSERT INTO bot_holat(tg_id,left_day,sub) VALUES(?,?,?) ON CONFLICT(tg_id) DO UPDATE SET sub=IFNULL(excluded.sub, sub), "
                  "left_day=CASE WHEN excluded.left_day<>'' AND left_day<>'' THEN left_day ELSE excluded.left_day END", (tg_id, "-" if gone else "", sub))


def bot_stats(c, day: str) -> dict:
    """Faqat dasturchiga: botga kirgan, chiqib ketgan, faol odamlar va asosiy kanalga obuna."""
    one = lambda sql, *a: c.execute(sql, a).fetchone()[0]      # noqa: E731
    week, month = ((date.fromisoformat(day) - timedelta(days=n)).isoformat() for n in (6, 29))
    left = "SELECT COUNT(*) FROM bot_holat WHERE left_day<>'' AND left_day>=?"
    sub = f"SELECT COUNT(*) FROM bot_holat WHERE sub=? AND left_day='' AND tg_id IN ({KNOWN})"
    checked = c.execute("SELECT value FROM meta WHERE key='bot_check'").fetchone()
    return {"now": one(f"SELECT COUNT(*) FROM ({KNOWN}) WHERE tg_id NOT IN ({GONE})"),
            "new": [one("SELECT COUNT(*) FROM bot_odam WHERE first_day>=?", d) for d in (day, week, month)],
            "active": [one("SELECT COUNT(*) FROM bot_odam WHERE last_day>=?", d) for d in (day, week, month)],
            "left": [one(left, d) for d in (day, week, month)], "left_all": one(left, ""),
            "sub": one(sub, 1), "unsub": one(sub, 0), "checked": checked["value"] if checked else None}


# tugma: (nomi, kim va qaysi kun)
LISTS = {
    "kirgan": ("➕ Kirganlar", "SELECT tg_id, first_day AS day FROM bot_odam"),
    "faol": ("🟢 Faol odamlar", f"SELECT tg_id, last_day AS day FROM bot_odam WHERE tg_id NOT IN ({GONE})"),
    "chiqqan": ("🚪 Chiqib ketganlar", "SELECT tg_id, left_day AS day FROM bot_holat WHERE left_day<>''"),
    "obunasiz": ("📢 Obuna emas", f"SELECT tg_id, '' AS day FROM bot_holat WHERE sub=0 AND left_day='' AND tg_id IN ({KNOWN})"),
}
SHOW = 40       # shortcut: ro‘yxatda oxirgi 40 kishi (bitta xabarga sig‘adi), ko‘prog‘i kerak bo‘lsa sahifalash qo‘shilsin


def people_text(c, kind: str) -> str:
    title, sql = LISTS[kind]
    total = c.execute(f"SELECT COUNT(*) FROM ({sql})").fetchone()[0]
    rows = c.execute(
        "SELECT p.day, COALESCE((SELECT name FROM bot_ism WHERE tg_id=p.tg_id), "
        "(SELECT substr(name,1,30) || CASE WHEN IFNULL(tg_username,'')<>'' THEN ' (@' || ltrim(tg_username,'@') || ')' ELSE '' END "
        f"FROM users WHERE tg_id=p.tg_id ORDER BY id DESC LIMIT 1), 'Ismi noma’lum') AS name FROM ({sql}) p ORDER BY p.day DESC, p.tg_id DESC LIMIT {SHOW}").fetchall()
    when = lambda d: f" — {d[8:]}.{d[5:7]}.{d[:4]}" if len(d) == 10 else " — sanasi noma’lum" if d else ""      # noqa: E731
    out = [f"{i}. {r['name']}{when(r['day'])}" for i, r in enumerate(rows, 1)]
    return "\n".join([f"🔒 {title}: {total} kishi", "", *(out or ["Hozircha hech kim yo‘q"]), *([f"\nYana {total - SHOW} kishi bor"] if total > SHOW else [])])


def people_buttons() -> dict:
    b = [{"text": title, "callback_data": "/odamlar " + kind} for kind, (title, _) in LISTS.items()]
    return {"inline_keyboard": [b[:2], b[2:], [{"text": "📣 Hammaga xabar yuborish", "callback_data": "/hammaga"}]]}


def stats(c, day: str) -> dict:
    one = lambda sql, *a: c.execute(sql, a).fetchone()[0]
    real = f"FROM users WHERE role='student' AND username NOT IN {SINOV}"
    return {
        "web": one(f"SELECT COUNT(*) {real}"),
        "web_new": one(f"SELECT COUNT(*) {real} AND substr(created_at,1,10)=?", day),
        "web_today": one(f"SELECT COUNT(*) {real} AND seen=?", day),
        "bot": one(f"SELECT COUNT(*) FROM ({KNOWN}) WHERE tg_id NOT IN ({GONE})"),
        "bot_new": one("SELECT COUNT(*) FROM bot_odam WHERE first_day=?", day),
        "bot_today": one("SELECT COUNT(*) FROM bot_odam WHERE last_day=?", day),
        "exams": one(f"SELECT COUNT(*) FROM attempts WHERE status='submitted' AND user_id IN (SELECT id {real})"),
    }


def dev_text(b: dict) -> str:
    row = lambda name, v: f"{name}: bugun {v[0]}, 7 kunda {v[1]}, 30 kunda {v[2]}"      # noqa: E731
    return ("🔒 Faqat sizga ko‘rinadi\n\n" + f"👤 Hozir botda: {b['now']} kishi\n" + row("➕ Yangi kirgan", b["new"]) + "\n" + row("🟢 Faol", b["active"]) + "\n"
            + row("🚪 Chiqib ketgan", b["left"]) + f" (jami {b['left_all']})\n"
            + (f"📢 Kanalga obuna: {b['sub']}, obuna emas: {b['unsub']}" if b["sub"] or b["unsub"] else "📢 Kanal obunasi hali tekshirilmagan"))


def bot_text(s: dict) -> str:
    return (f"📊 DTM PRO AI statistikasi\n\n👥 Saytda: {s['web']} o‘quvchi (bugun kirgan: {s['web_today']}, yangi: {s['web_new']})\n"
            f"🤖 Botda: {s['bot']} kishi (bugun kirgan: {s['bot_today']})\n📝 Yechilgan imtihonlar: {s['exams']}\n\nDemo va sinov akkauntlari hisoblanmagan.")
