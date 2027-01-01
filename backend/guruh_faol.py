"""Guruh faolligi: kunlik savol, avtomatik quiz, haftalik bellashuv, reyting va qoidalar.

Hammasi boshida o‘chiq, guruh admini /faollik bilan yoqadi. Xabar matni saqlanmaydi: faqat kim nechta yozgani va nechta savol topgani,
SAQLASH kundan keyin o‘chadi. Hech narsa yoqilmagan guruhda hech narsa yozilmaydi.
"""
from datetime import datetime, timedelta

import kanal

SCHEMA = """
CREATE TABLE IF NOT EXISTS group_life(
    chat INTEGER PRIMARY KEY, title TEXT NOT NULL DEFAULT '', savol INTEGER NOT NULL DEFAULT 0, quiz INTEGER NOT NULL DEFAULT 0,
    hafta INTEGER NOT NULL DEFAULT 0, hisob INTEGER NOT NULL DEFAULT 0, fan TEXT NOT NULL DEFAULT '', qoida TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS group_day(
    chat INTEGER NOT NULL, day TEXT NOT NULL, tg INTEGER NOT NULL, name TEXT NOT NULL, msgs INTEGER NOT NULL DEFAULT 0,
    n INTEGER NOT NULL DEFAULT 0, ok INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(chat, day, tg));
CREATE TABLE IF NOT EXISTS group_savol(poll_id TEXT PRIMARY KEY, chat INTEGER NOT NULL, day TEXT NOT NULL, answer INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS group_savol_ovoz(poll_id TEXT NOT NULL, tg INTEGER NOT NULL, PRIMARY KEY(poll_id, tg));
"""
TABLES = ("group_life", "group_day", "group_savol", "chat_move")
SAQLASH = 35
TOGGLES = {"savol": "❓ Kunlik savol (10:00)", "quiz": "🧩 Kechki quiz (20:00)", "hafta": "🏆 Yakshanba bellashuvi (20:00)", "hisob": "📊 Xabarlar hisobi"}
HOURS = {"savol": range(10, 13), "quiz": range(20, 22), "hafta": range(20, 22)}      # server shu payt qisqa o‘chsa ham keyinroq chiqadi
QOIDA = 1500


def get(c, chat: int) -> dict:
    r = c.execute("SELECT * FROM group_life WHERE chat=?", (chat,)).fetchone()
    return dict(r) if r else {"chat": chat, "title": "", "savol": 0, "quiz": 0, "hafta": 0, "hisob": 0, "fan": "", "qoida": ""}


def save(c, chat: int, **kw) -> dict:
    c.execute("INSERT OR IGNORE INTO group_life(chat) VALUES(?)", (chat,))
    c.execute(f"UPDATE group_life SET {','.join(k + '=?' for k in kw)} WHERE chat=?", (*kw.values(), chat))
    return get(c, chat)


def on(g: dict) -> bool:
    return any(g[k] for k in TOGGLES)


def moved(c, old: int, new: int) -> None:
    for t in TABLES:
        c.execute(f"UPDATE OR REPLACE {t} SET chat=? WHERE chat=?", (new, old))


def left(c, chat: int) -> None:
    """Bot guruhdan chiqarildi: avtomatik ishlar to‘xtaydi, odamlar hisobi o‘chadi. Qoidalar qoladi, qaytsa kerak bo‘ladi."""
    c.execute("UPDATE group_life SET savol=0, quiz=0, hafta=0, hisob=0 WHERE chat=?", (chat,))
    c.execute("DELETE FROM group_day WHERE chat=?", (chat,))


def add(c, chat: int, day: str, tg: int, name: str, msgs: int = 0, n: int = 0, ok: int = 0) -> None:
    c.execute("INSERT INTO group_day(chat,day,tg,name,msgs,n,ok) VALUES(?,?,?,?,?,?,?) ON CONFLICT(chat,day,tg) DO UPDATE SET "
              "name=excluded.name, msgs=msgs+excluded.msgs, n=n+excluded.n, ok=ok+excluded.ok", (chat, day, tg, name[:40], msgs, n, ok))


def message(c, chat: int, day: str, who: dict) -> None:
    if c.execute("SELECT 1 FROM group_life WHERE chat=? AND hisob=1", (chat,)).fetchone():
        add(c, chat, day, who["id"], nom(who), msgs=1)


def nom(who: dict) -> str:
    return f"{who.get('first_name') or ''} {who.get('last_name') or ''}".strip() or who.get("username") or "Ishtirokchi"


def vote(c, poll_id: str, who: dict, option: int, day: str) -> bool:
    """Kunlik savolga ovoz. Telegram javobni ikki marta yuborsa ham bir marta sanaladi. Savol bizniki bo‘lmasa False."""
    q = c.execute("SELECT * FROM group_savol WHERE poll_id=?", (poll_id,)).fetchone()
    if q and c.execute("INSERT OR IGNORE INTO group_savol_ovoz(poll_id,tg) VALUES(?,?)", (poll_id, who["id"])).rowcount:
        add(c, q["chat"], day, who["id"], nom(who), n=1, ok=int(option == q["answer"]))
    return bool(q)


def due(c, now: datetime) -> list[tuple[dict, str]]:
    """(guruh, ish): har biri kuniga bir marta. Yakshanba quiz o‘rniga bellashuv bo‘ladi."""
    out, day = [], now.date().isoformat()
    for r in c.execute("SELECT * FROM group_life WHERE savol=1 OR quiz=1 OR hafta=1").fetchall():
        sunday = now.weekday() == 6 and r["hafta"]
        for what in ("savol", "hafta" if sunday else "quiz"):
            if r[what] and now.hour in HOURS[what] and c.execute("INSERT OR IGNORE INTO sent(key,at) VALUES(?,?)", (f"guruh:{r['chat']}:{what}:{day}", now.isoformat(timespec="seconds"))).rowcount:
                out.append((dict(r), what))
    return out


def clean(c, now: datetime) -> None:
    old = (now.date() - timedelta(days=SAQLASH)).isoformat()
    c.execute("DELETE FROM group_day WHERE day<?", (old,))
    c.execute("DELETE FROM group_savol_ovoz WHERE poll_id IN (SELECT poll_id FROM group_savol WHERE day<?)", (old,))
    c.execute("DELETE FROM group_savol WHERE day<?", (old,))


def week(now: datetime) -> str:
    """Shu haftaning dushanbasi."""
    return (now.date() - timedelta(days=now.weekday())).isoformat()


def rating(c, chat: int, since: str, limit: int = 10) -> list:
    return c.execute("SELECT MAX(name) AS name, SUM(ok) AS ok, SUM(n) AS n, SUM(msgs) AS msgs FROM group_day WHERE chat=? AND day>=? GROUP BY tg "
                     "HAVING SUM(n)+SUM(msgs)>0 ORDER BY SUM(ok) DESC, SUM(n), SUM(msgs) DESC, tg LIMIT ?", (chat, since, limit)).fetchall()


def rating_text(c, chat: int, now: datetime) -> str:
    def part(title: str, since: str) -> str:
        rows = rating(c, chat, since)
        return title + "\n" + ("\n".join(f"{'🥇🥈🥉'[i] if i < 3 else f'{i + 1}.'} {r['name']}: " + (f"{r['ok']}/{r['n']} to‘g‘ri" if r["n"] else "")
                                         + (", " if r["n"] and r["msgs"] else "") + (f"{r['msgs']} xabar" if r["msgs"] else "") for i, r in enumerate(rows)) or "Hali hech kim yo‘q")
    return ("🏆 Guruh reytingi\n\n" + part("📆 Shu hafta", week(now)) + "\n\n" + part("🗓 30 kun", (now.date() - timedelta(days=29)).isoformat())
            + "\n\nTartib: to‘g‘ri javoblar soni, so‘ng xabarlar.")


def stats(c, chat: int, now: datetime) -> tuple[str, bytes]:
    day = lambda n: (now.date() - timedelta(days=n)).isoformat()      # noqa: E731
    row = lambda n: c.execute("SELECT IFNULL(SUM(msgs),0), COUNT(DISTINCT tg), IFNULL(SUM(n),0), IFNULL(SUM(ok),0) FROM group_day WHERE chat=? AND day>=?", (chat, day(n))).fetchone()      # noqa: E731
    out = []
    for name, n in (("📅 Bugun", 0), ("📆 7 kun", 6), ("🗓 30 kun", 29)):
        msgs, people, votes, ok = row(n)
        out.append(f"{name}: {msgs} xabar, {people} faol odam, savollarga {votes} javob" + (f" ({round(100 * ok / votes)}% to‘g‘ri)" if votes else ""))
    by = {r["day"]: r for r in c.execute("SELECT day, SUM(msgs) AS msgs, COUNT(*) AS people FROM group_day WHERE chat=? AND day>=? GROUP BY day", (chat, day(29)))}
    series = lambda key, n: [(day(i)[8:10] + "." + day(i)[5:7], by[day(i)][key] if day(i) in by else 0) for i in range(n, -1, -1)]      # noqa: E731
    g = get(c, chat)
    text = (f"📊 {g['title'] or 'Guruh'}\n\n" + "\n".join(out) + "\n\n" + kanal.moves(c, chat, now)
            + ("" if g["hisob"] else "\n\n⚠️ Xabarlar hisobi o‘chiq. Guruhda /faollik yozib yoqing."))
    return text, kanal.grafik("Guruh faolligi", [("Xabarlar, 30 kun", series("msgs", 29)), ("Faol odamlar, 7 kun", series("people", 6))])


def menu(g: dict, title: str, fan: str) -> tuple[str, dict]:
    return (f"⚡️ Guruh faolligi: {title}\n\nKerakligini yoqing, qolganini bot o‘zi qiladi.\n\n📚 Fan: {fan or 'har kuni boshqasi'}\n📜 Qoidalar: {'yozilgan' if g['qoida'] else 'yo‘q'}\n\n"
            "Xabarlar hisobi yoqilsa, bot kim nechta yozganini sanaydi, matnini saqlamaydi.\n"
            "Guruhda hamma uchun: /reyting, /savol, /qoidalar, /quiz. Sozlamani faqat guruh admini o‘zgartiradi.",
            {"inline_keyboard": [*([{"text": ("✅ " if g[k] else "▫️ ") + name, "callback_data": f"/faollik {k}"}] for k, name in TOGGLES.items()),
                                 [{"text": "📚 Fanni tanlash", "callback_data": "/faollik fan"}, {"text": "📈 Statistika", "callback_data": "/faollik stat"}],
                                 [{"text": "🛡 Himoya", "callback_data": "/himoya"}]]})
