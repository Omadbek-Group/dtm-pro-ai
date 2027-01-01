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


def bot_seen(c, tg_id: int, day: str, wrote: bool = True) -> bool:
    """True — birinchi marta keldi (oldin ma’lum bo‘lganlar yangi emas: ular jami songa allaqachon kirgan). wrote=False — faqat ilovani ochdi."""
    new = not c.execute("SELECT 1 FROM bot_odam WHERE tg_id=? UNION SELECT 1 FROM parents WHERE tg_id=? "
                        "UNION SELECT 1 FROM users WHERE tg_id=? AND IFNULL(created_at,'')<?", (tg_id, tg_id, tg_id, day)).fetchone()
    # oldin ma’lum odamning kelgan kuni bugun emas, aks holda «yangi» soni jamidan ko‘p chiqadi
    first = day if new else c.execute("SELECT IFNULL(MIN(substr(created_at,1,10)),'') FROM (SELECT created_at FROM users WHERE tg_id=? "
                                      "UNION ALL SELECT created_at FROM parents WHERE tg_id=?)", (tg_id, tg_id)).fetchone()[0]
    c.execute("INSERT INTO bot_odam(tg_id,first_day,last_day) VALUES(?,?,?) "
              "ON CONFLICT(tg_id) DO UPDATE SET last_day=excluded.last_day WHERE last_day<>excluded.last_day", (tg_id, first, day))
    if wrote:                    # yozayotgan odam botni bloklagan bo‘lishi mumkin emas
        c.execute("UPDATE bot_holat SET left_day='' WHERE tg_id=? AND left_day<>''", (tg_id,))
    return new


def active(c, tg_id: int, day: str) -> None:
    """Quizga ovoz berdi: ma’lum odamning faol kuni. Guruhda ovoz bergan begona odam bot foydalanuvchisi hisoblanmaydi."""
    c.execute("UPDATE bot_odam SET last_day=? WHERE tg_id=? AND last_day<?", (day, tg_id, day))


# hisob boshlanishidan oldin kelganlar ham: Telegram’i akkauntga yoki farzandiga ulanganlar
KNOWN = (f"SELECT tg_id FROM bot_odam UNION SELECT tg_id FROM parents UNION SELECT tg_id FROM bot_holat "
         f"UNION SELECT tg_id FROM users WHERE tg_id IS NOT NULL AND username NOT IN {SINOV}")
GONE = "SELECT tg_id FROM bot_holat WHERE left_day<>''"
# oxirgi faol kuni: botda yozgan yoki shu akkaunt bilan saytni ochgan
LAST = (f"SELECT tg_id, MAX(day) AS day FROM (SELECT tg_id, last_day AS day FROM bot_odam UNION ALL "
        f"SELECT tg_id, IFNULL(seen,'') FROM users WHERE tg_id IS NOT NULL AND username NOT IN {SINOV}) GROUP BY tg_id")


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
    idle = f"SELECT COUNT(*) FROM ({KNOWN}) WHERE tg_id NOT IN ({GONE}) AND tg_id NOT IN (SELECT tg_id FROM ({LAST}) WHERE day>=?)"
    return {"all": one(f"SELECT COUNT(*) FROM ({KNOWN})"), "idle": [one(idle, d) for d in (week, month)],      # all = now + left_all
            "now": one(f"SELECT COUNT(*) FROM ({KNOWN}) WHERE tg_id NOT IN ({GONE})"),
            "new": [one("SELECT COUNT(*) FROM bot_odam WHERE first_day>=?", d) for d in (day, week, month)],
            "active": [one(f"SELECT COUNT(*) FROM ({LAST}) WHERE day>=?", d) for d in (day, week, month)],
            "left": [one(left, d) for d in (day, week, month)], "left_all": one(left, ""),
            "sub": one(sub, 1), "unsub": one(sub, 0), "checked": checked["value"] if checked else None}


# tugma: (nomi, kim va qaysi kun)
LISTS = {
    "kirgan": ("➕ Kirganlar", "SELECT tg_id, first_day AS day FROM bot_odam"),
    "faol": ("🟢 Faol odamlar", f"SELECT tg_id, day FROM ({LAST}) WHERE day<>'' AND tg_id NOT IN ({GONE})"),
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
    return {"inline_keyboard": [b[:2], b[2:], [{"text": "📣 Hammaga xabar yuborish", "callback_data": "/hammaga"}],
                                [{"text": "📢 Kanal nazorati", "callback_data": "/nazorat"}]]}


def stats(c, day: str) -> dict:
    one = lambda sql, *a: c.execute(sql, a).fetchone()[0]
    real = f"FROM users WHERE role='student' AND username NOT IN {SINOV}"
    return {
        "web": one(f"SELECT COUNT(*) {real}"),
        "web_new": one(f"SELECT COUNT(*) {real} AND substr(created_at,1,10)=?", day),
        "web_today": one(f"SELECT COUNT(*) {real} AND seen=?", day),
        "bot": one(f"SELECT COUNT(*) FROM ({KNOWN}) WHERE tg_id NOT IN ({GONE})"),
        "bot_all": one(f"SELECT COUNT(*) FROM ({KNOWN})"),
        "bot_new": one("SELECT COUNT(*) FROM bot_odam WHERE first_day=?", day),
        "bot_today": one(f"SELECT COUNT(*) FROM ({LAST}) WHERE day=?", day),
        "exams": one(f"SELECT COUNT(*) FROM attempts WHERE status='submitted' AND user_id IN (SELECT id {real})"),
    }


def new_text(c, tg_id: int, day: str) -> str:
    name = c.execute("SELECT name FROM bot_ism WHERE tg_id=?", (tg_id,)).fetchone()
    b = bot_stats(c, day)
    return f"🆕 Yangi obunachi qo‘shildi: {name[0] if name else 'Ismi noma’lum'}\n\n👤 Jami kirgan: {b['all']} kishi, bugun yangi: {b['new'][0]}, hozir botda: {b['now']}"


def site_text(c, day: str) -> str:
    """Faqat dasturchiga: saytning to‘liq hisobi. Demo va sinov akkauntlari kirmaydi."""
    one = lambda sql, *a: c.execute(sql, a).fetchone()[0]      # noqa: E731
    days = [(date.fromisoformat(day) - timedelta(days=n)).isoformat() for n in (0, 6, 29)]
    real = f"FROM users WHERE role='student' AND username NOT IN {SINOV}"
    done = f"FROM attempts WHERE status='submitted' AND user_id IN (SELECT id {real})"
    row = lambda name, sql: "{}: bugun {}, 7 kunda {}, 30 kunda {}".format(name, *(one(sql, d) for d in days))      # noqa: E731
    top = c.execute(f"SELECT study_subject, COUNT(*) AS n {real} AND IFNULL(study_subject,'')<>'' GROUP BY 1 ORDER BY n DESC, 1 LIMIT 5").fetchall()
    quiz = f"SELECT COUNT(*) {done} AND kind='quiz'"
    bank = "SELECT COUNT(*) FROM questions WHERE IFNULL(pool,'')<>'archive'"
    return "\n".join([
        "🌐 Sayt", f"👨‍🎓 O‘quvchilar: {one(f'SELECT COUNT(*) {real}')}", row("➕ Yangi o‘quvchi", f"SELECT COUNT(*) {real} AND substr(created_at,1,10)>=?"),
        row("🟢 Kirgan", f"SELECT COUNT(*) {real} AND seen>=?"), row("📝 Imtihon va quiz", f"SELECT COUNT(*) {done} AND substr(submitted_at,1,10)>=?"),
        f"🧩 Jami yechilgan: {one(f'SELECT COUNT(*) {done}')}, shundan botdagi quiz: {one(quiz)}",
        f"👥 Guruhda o‘tgan quizlar: {one('SELECT COUNT(*) FROM group_quiz WHERE done=1')}, ustoz testlari: {one('SELECT COUNT(*) FROM key_tests')}",
        "👨‍🏫 Ustozlar: {}, markazlar: {}, guruhlar: {}".format(one("SELECT COUNT(*) FROM users WHERE role='teacher' AND IFNULL(subject,'')<>''"),
                                                             one("SELECT COUNT(*) FROM centers"), one("SELECT COUNT(*) FROM study_groups")),
        f"📚 Savollar bazasi: {one(bank)}, IT va dasturlash: {one(bank + ' AND subject=?', 'IT va dasturlash')}",
        *(["⭐ Eng ko‘p tanlangan fanlar: " + ", ".join(f"{r[0]} {r[1]}" for r in top)] if top else [])])


def dev_text(b: dict) -> str:
    days = "\n\n".join(f"{name}\n➕ Yangi: {b['new'][i]}\n🟢 Faol: {b['active'][i]}\n🚪 Chiqib ketgan: {b['left'][i]}"
                       for i, name in enumerate(("📅 Bugun", "📆 Oxirgi 7 kun", "🗓 Oxirgi 30 kun")))
    return ("🔒 Faqat sizga ko‘rinadi\n\n" + f"👥 Botga jami kirgan: {b['all']} kishi\n👤 Hozir botda: {b['now']} kishi\n🚪 Botni bloklagan: {b['left_all']} kishi\n\n{days}\n\n"
            + f"😴 Nofaol: 7 kundan beri kirmagan {b['idle'][0]} kishi, 30 kundan beri {b['idle'][1]} kishi\n"
            + (f"📢 Kanalga obuna: {b['sub']}, obuna emas: {b['unsub']}" if b["sub"] or b["unsub"] else "📢 Kanal obunasi hali tekshirilmagan"))


def bot_text(s: dict) -> str:
    return (f"📊 DTM PRO AI statistikasi\n\n👥 Saytda: {s['web']} o‘quvchi (bugun kirgan: {s['web_today']}, yangi: {s['web_new']})\n"
            f"🤖 Botga jami kirgan: {s['bot_all']} kishi, hozir botda: {s['bot']} (bugun kirgan: {s['bot_today']}, yangi: {s['bot_new']})\n📝 Yechilgan imtihonlar: {s['exams']}\n\nDemo va sinov akkauntlari hisoblanmagan.")
