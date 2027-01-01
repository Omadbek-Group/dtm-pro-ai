"""Botni unutib qo‘yganlarga eslatma: oxirgi kirganidan 1, 3, 7, 14 va 30 kun o‘tgach kechqurun bittadan xabar.

Odam qaytib kirsa hisob yangidan boshlanadi. Eslatma o‘quvchilarga boradi: ustoz va faqat ota-ona bo‘lib ulanganlarga bormaydi.
"""
from datetime import date, datetime, timedelta

import exams
import odam
import telegram
import xato

SCHEMA = """
CREATE TABLE IF NOT EXISTS eslatma_yoq(tg_id INTEGER PRIMARY KEY);
"""
HOURS = range(18, 21)
FORGET = 60        # `sent` yozuvi 30 kundan keyin o‘chadi: undan keyin oxirgi eslatma qayta ketmasin
# necha kundan keyin: (matn, tugma, ilova sahifasi yoki «/» bilan bot buyrug‘i; bo‘sh bo‘lsa botdagi quiz)
STEPS = {
    1: ("Bugun 10 ta savol ishlaymizmi? Eng ko‘pi 10 daqiqa ketadi 👇", "🧩 10 ta savol", ""),
    3: ("Tushunmay qolgan mavzuingiz bormi? AI ustoz uni doskada yozib, ovoz bilan tushuntiradi. "
        "Istalgan joyda to‘xtatib savol berasiz 👇", "👨‍🏫 Darsni boshlash", "page=speaking"),
    7: ("Bitta imtihon ishlab ko‘ring: hozirgi balingizni va qaysi mavzu oqsayotganini ko‘rasiz. Natija taxminiy 👇", "📝 Imtihonni boshlash", "/im"),
    14: ("Ovozli ustozlar sizni kutyapti: mikrofonda savol beradi, xatoingizni darrov tuzatadi 👇", "🎙 Ustoz bilan gaplashish", "page=speaking&talk=1"),
    30: ("Anchadan beri ko‘rinmadingiz. Tayyorgarlikni davom ettirsangiz, biz shu yerdamiz. "
         "Bu oxirgi eslatma, ortiq bezovta qilmaymiz 👇", "📲 Davom etish", "/im"),
}
STUDENT = f"FROM users WHERE tg_id IS NOT NULL AND role='student' AND username NOT IN {odam.SINOV}"


def switch(c, tg_id: int, on: bool) -> None:
    c.execute("DELETE FROM eslatma_yoq WHERE tg_id=?" if on else "INSERT OR IGNORE INTO eslatma_yoq(tg_id) VALUES(?)", (tg_id,))


def text(c, tg_id: int, step: int, today: date) -> str:
    u = c.execute(f"SELECT id, name, study_subject {STUDENT} AND tg_id=? ORDER BY seen DESC, id DESC", (tg_id,)).fetchone()
    out = f"👋 Salom, {u['name']}!" if u else "👋 Salom!"
    days = xato.streak(c, u["id"], today)["days"] if u and step == 1 else 0
    if days > 1:
        out += f"\n\n🔥 {days} kun ketma-ket mashq qildingiz, bugun uzilib qolmasin."
    if u and u["study_subject"]:
        out += f"\n\n📚 Faningiz: {exams.label(u['study_subject'])}"
    return f"{out}\n\n{STEPS[step][0]}"


def keyboard(public_url: str, step: int) -> dict:
    _, name, page = STEPS[step]
    app = telegram.app_buttons(public_url, [(name, page)]) if page and not page.startswith("/") else None
    return {"inline_keyboard": [*(app["inline_keyboard"] if app else [[{"text": name, "callback_data": page if page.startswith("/") else "/quiz"}]]),
                                [{"text": "🔕 Eslatma kerak emas", "callback_data": "/eslatma uzish"}]]}


def claim(c, now: datetime) -> list[tuple[int, str, int]]:
    """Hozir yuboriladiganlar (chat, matn, bosqich). Har biri `sent`da band qilinadi, shuning uchun takrorlanmaydi."""
    if now.hour not in HOURS:
        return []
    out = []
    for r in c.execute(
            "SELECT tg_id, MAX(day) AS day FROM (SELECT tg_id, last_day AS day FROM bot_odam UNION ALL "
            "SELECT tg_id, MAX(IFNULL(seen,''), substr(IFNULL(created_at,''),1,10), "
            f"IFNULL((SELECT substr(MAX(started_at),1,10) FROM attempts WHERE user_id=users.id),'')) {STUDENT}) "
            f"WHERE tg_id NOT IN (SELECT tg_id FROM eslatma_yoq) AND tg_id NOT IN ({odam.GONE}) "
            "AND tg_id NOT IN (SELECT tg_id FROM users WHERE tg_id IS NOT NULL AND role<>'student') "
            f"AND (tg_id NOT IN (SELECT tg_id FROM parents) OR tg_id IN (SELECT tg_id {STUDENT})) "
            "GROUP BY tg_id HAVING day>? AND day<?",
            ((now - timedelta(days=FORGET)).date().isoformat(), now.date().isoformat())).fetchall():
        step = max(s for s in STEPS if s <= (now.date() - date.fromisoformat(r["day"])).days)
        if c.execute("INSERT OR IGNORE INTO sent(key,at) VALUES(?,?)",
                     (f"esla:{r['tg_id']}:{r['day']}:{step}", now.isoformat(timespec="seconds"))).rowcount:
            out.append((r["tg_id"], text(c, r["tg_id"], step, now.date()), step))
    return out
