"""Bot o‘zi yuboradigan xabarlar: mock eslatmasi, natija e’loni va ota-onaga haftalik hisobot.

Har xabar `sent` jadvaliga bir marta yoziladi, shuning uchun server qayta yursa ham takrorlanmaydi.
"""
import secrets
from datetime import datetime, timedelta

import exams

SCHEMA = """
CREATE TABLE IF NOT EXISTS parents(
    student_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, tg_id INTEGER NOT NULL,
    name TEXT DEFAULT '', created_at TEXT, PRIMARY KEY(student_id, tg_id));
CREATE TABLE IF NOT EXISTS sent(key TEXT PRIMARY KEY, at TEXT NOT NULL);
"""
MAX_PARENTS = 4
WEEK_DAY, WEEK_HOURS = 6, range(19, 22)      # yakshanba 19:00–21:59: server shu payt qisqa o‘chsa ham hisobot ketadi


def _iso(d: datetime) -> str:
    return d.isoformat(timespec="seconds")


def parent_code(c, uid: int) -> str:
    """Ota-ona havolasi kodi. O‘quvchi ulanishni uzsa, kod ham almashadi va eski havola ishlamaydi."""
    c.execute("UPDATE users SET parent_code=? WHERE id=? AND IFNULL(parent_code,'')=''", (secrets.token_hex(9), uid))
    return c.execute("SELECT parent_code FROM users WHERE id=?", (uid,)).fetchone()["parent_code"]


def children(c, tg_id: int) -> list:
    return c.execute("SELECT u.id, u.name FROM parents p JOIN users u ON u.id=p.student_id WHERE p.tg_id=? ORDER BY u.name", (tg_id,)).fetchall()


def report(c, sid: int, now: datetime) -> str:
    """Oxirgi 7 kun. E’lon qilinmagan mock natijasi ota-onaga ham aytilmaydi."""
    def week(a: datetime, b: datetime) -> list:
        return [(r["title"], exams.foiz(r["kind"], r["percent"]), r["submitted_at"]) for r in c.execute(
            "SELECT title, kind, percent, submitted_at FROM attempts a WHERE user_id=? AND status='submitted' AND percent IS NOT NULL "
            "AND submitted_at>? AND submitted_at<=? AND NOT EXISTS(SELECT 1 FROM mocks m WHERE m.id=a.mock_id AND m.results_at>?) "
            "ORDER BY submitted_at DESC, id DESC", (sid, _iso(a), _iso(b), _iso(now)))]
    name = c.execute("SELECT name FROM users WHERE id=?", (sid,)).fetchone()["name"]
    tests, before = week(now - timedelta(days=7), now), week(now - timedelta(days=14), now - timedelta(days=7))
    lessons = c.execute("SELECT COUNT(*) FROM lesson_done WHERE user_id=? AND done_at>?", (sid, _iso(now - timedelta(days=7)))).fetchone()[0]
    out = [f"👤 {name}: oxirgi 7 kun"]
    if tests:
        avg = round(sum(t[1] for t in tests) / len(tests))
        old = f", oldingi haftada {round(sum(t[1] for t in before) / len(before))}%" if before else ""
        out.append(f"📝 {len(tests)} ta test, o‘rtacha {avg}%{old}")
    else:
        out.append("📝 Bu hafta test ishlamadi")
    if lessons:
        out.append(f"🎓 AI ustoz bilan {lessons} ta dars")
    if tests:
        out.append("\nOxirgi testlar:\n" + "\n".join(f"• {t[0]}: {round(t[1])}% ({t[2][8:10]}.{t[2][5:7]})" for t in tests[:5]))
    return "\n".join(out)


def due(c, now: datetime) -> list[tuple[str, int, str, str]]:
    """Hozir yuborilishi kerak bo‘lgan xabarlar: (kalit, chat, matn, ilova sahifasi)."""
    out = [(f"soon:{r['id']}:{r['starts_at']}:{r['uid']}", r["tg_id"],
            f"⏰ «{r['title']}» bugun soat {r['starts_at'][11:16]} da boshlanadi. Internet va quvvatni tekshirib qo‘ying.", "exams")
           for r in c.execute(
               "SELECT m.id, m.title, m.starts_at, u.id AS uid, u.tg_id FROM mocks m JOIN registrations g ON g.mock_id=m.id JOIN users u ON u.id=g.user_id "
               "WHERE m.starts_at>? AND m.starts_at<=? AND u.tg_id IS NOT NULL AND (g.paid=1 OR m.price=0)", (_iso(now), _iso(now + timedelta(hours=1))))]
    # faqat oxirgi 2 soatda e’lon qilinganlari: yangi versiya chiqqanda eski natijalar bo‘yicha xabar yog‘ilib ketmasin
    out += [(f"result:{r['id']}", r["tg_id"], f"🏁 «{r['title']}» natijalari e’lon qilindi. Natijangiz va xatolar tahlilini oching 👇", "results")
            for r in c.execute(
                "SELECT a.id, m.title, u.tg_id FROM mocks m JOIN attempts a ON a.mock_id=m.id JOIN users u ON u.id=a.user_id "
                "WHERE m.results_at>? AND m.results_at<=? AND a.status='submitted' AND a.submitted_at<m.results_at AND u.tg_id IS NOT NULL",
                (_iso(now - timedelta(hours=2)), _iso(now)))]
    if now.weekday() == WEEK_DAY and now.hour in WEEK_HOURS:
        # yuborilganlari oldindan chiqarib tashlanadi: har daqiqa hamma uchun hisobot tuzilmasin
        day = now.date().isoformat()
        out += [(f"week:{day}:{r['student_id']}:{r['tg_id']}", r["tg_id"], report(c, r["student_id"], now), "") for r in c.execute(
            "SELECT * FROM parents WHERE NOT EXISTS(SELECT 1 FROM sent WHERE key='week:'||?||':'||student_id||':'||tg_id)", (day,)).fetchall()]
    return out


def claim(c, now: datetime) -> list[tuple[int, str, str]]:
    """Yuboriladigan xabarlarni band qiladi. shortcut: yuborish vaqtida server o‘chsa, o‘sha xabar ketmaydi; muhim bo‘lsa qayta urinish kerak."""
    todo = due(c, now)           # hisobotlar yozuv qulfidan oldin tuziladi, sayt kutib qolmaydi
    c.execute("DELETE FROM sent WHERE at<?", (_iso(now - timedelta(days=30)),))
    return [(chat, text, page) for key, chat, text, page in todo
            if c.execute("INSERT OR IGNORE INTO sent(key,at) VALUES(?,?)", (key, _iso(now))).rowcount]
