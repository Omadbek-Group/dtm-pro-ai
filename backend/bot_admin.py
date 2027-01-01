"""Botdagi admin paneli (/admin): matnlar, tugmalar va qidiruv. Amallarning o‘zi main.py da, saytdagi bilan bir xil huquq va audit orqali.

Dasturchi hamma markazni, markaz admini faqat o‘z markazini ko‘radi. cid — markaz raqami, None — hammasi.
"""
import json

import exams

ASK_NEW = "➕ Yangi o‘qituvchini shu xabarga javob qilib yozing: ism familiya, fan"
ASK_FIND = "🔎 Kimni qidiramiz? Shu xabarga javob qilib ism, login, telefon yoki @telegram nomini yozing"
ASK_ADMIN = "👮 Yangi bot adminining @nomini shu xabarga javob qilib yozing. U avval botga kirib /start bosgan bo‘lsin"
ASK_CENTER = "🏫 Yangi markaz adminini shu xabarga javob qilib yozing: ism familiya, markaz raqami"
REASONS = ("Chek o‘qilmayapti, aniq rasmini yuboring", "Pul kartaga tushmagan", "Summa chekdagiga mos emas")
PAYOUT_REASONS = ("Karta raqami xato", "Karta egasining ismi mos emas")
ROLE = {"dev": "Dasturchi", "center": "Markaz admini", "teacher": "O‘qituvchi", "student": "O‘quvchi"}


def key(text: str, act: str) -> dict:
    return {"text": text, "callback_data": f"/admin {act}".strip()}


BACK = [key("⬅️ Admin paneli", "")]


def som(n) -> str:
    return f"{int(n or 0):,}".replace(",", " ") + " so‘m"


def _in(cid, col: str = "center_id") -> str:
    return "" if cid is None else f" AND {col}={int(cid)}"


def menu(c, u: dict | None, cid, day: str) -> tuple[str, dict]:
    """u None — bot admini, lekin sayt akkaunti ulanmagan: faqat bot ishlari."""
    if not u:
        return ("🛠 Bot admini\n\nO‘qituvchilar, to‘lovlar va parollarni boshqarish uchun admin akkauntingizga kiring: /ustoz",
                {"inline_keyboard": _bot_keys()})
    one = lambda sql, *a: c.execute(sql, a).fetchone()[0]      # noqa: E731
    pend = one("SELECT COUNT(*) FROM topups t JOIN users s ON s.id=t.user_id WHERE t.status='pending'" + _in(cid, "s.center_id"))
    text = (f"🛠 Admin paneli: {u['name']}\n\n👨‍🎓 O‘quvchilar: {one('SELECT COUNT(*) FROM users WHERE role=?' + _in(cid), 'student')}, "
            f"bugun kirgan: {one('SELECT COUNT(*) FROM users WHERE role=? AND seen=?' + _in(cid), 'student', day)}\n"
            f"👨‍🏫 O‘qituvchilar: {one('SELECT COUNT(*) FROM users WHERE role=? AND IFNULL(subject,?)<>?' + _in(cid), 'teacher', '', '')}\n💳 Tekshirilmagan to‘lov: {pend}")
    rows = [[key("🔎 Odam topish", "top"), key("👨‍🏫 O‘qituvchilar", "ustoz")],
            [key("➕ O‘qituvchi qo‘shish", "yangi"), key(f"💳 To‘lovlar ({pend})", "tolov")]]
    if u["is_dev"]:
        opened = one("SELECT COUNT(*) FROM takliflar WHERE done=0")
        text += f"\n📝 Ochiq taklif va xatolar: {opened}"
        rows += [[key(f"📝 Takliflar ({opened})", "taklif"), key("🤖 AI sarfi", "ai")], [key("💾 Zaxira nusxa olish", "nusxa"), key("🏫 Markaz admini qo‘shish", "markaz")], *_bot_keys()]
    return text, {"inline_keyboard": rows}


def _bot_keys() -> list:
    return [[{"text": "📊 Statistika", "callback_data": "/statistika"}, {"text": "📢 Kanal", "callback_data": "/nazorat"}],
            [{"text": "📣 Hammaga xabar", "callback_data": "/hammaga"}, {"text": "✍️ Kanalga post", "callback_data": "/post"}]]


# ── Bot adminlari: bosh admin botda qo‘shadi ──
def extra(c) -> list[int]:
    r = c.execute("SELECT value FROM meta WHERE key='bot_admins'").fetchone()
    return json.loads(r["value"]) if r else []


def save_extra(c, ids: list[int]) -> None:
    c.execute("INSERT INTO meta(key,value) VALUES('bot_admins',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (json.dumps(ids),))


def by_username(c, nom: str) -> list:
    like = nom.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    return c.execute("SELECT tg_id, name FROM bot_ism WHERE name LIKE ? ESCAPE '!' ORDER BY tg_id LIMIT 5", (f"%(@{like})",)).fetchall() if nom else []


def name_of(c, tg_id: int) -> str:
    r = c.execute("SELECT name FROM bot_ism WHERE tg_id=?", (tg_id,)).fetchone()
    return r["name"] if r else f"Raqami {tg_id}"


def confirm_admin(tg_id: int, name: str) -> tuple[str, dict]:
    return (f"👮 {name} bot admini bo‘lsinmi?\n\nU statistikani va odamlar ro‘yxatini ko‘radi, kanalga post yozadi, hammaga xabar yuboradi. "
            "To‘lov va parollarga tega olmaydi, yangi admin qo‘sha olmaydi.",
            {"inline_keyboard": [[key("✅ Ha, admin qilish", f"a{tg_id} ha")], [key("⬅️ Orqaga", "adminlar")]]})


def admins(c, ids: list[int]) -> tuple[str, dict]:
    return ("👮 Bot adminlari\n\n" + ("\n".join(f"{i}. {name_of(c, a)}" for i, a in enumerate(ids, 1)) or "Hali qo‘shimcha admin yo‘q"),
            {"inline_keyboard": [*([key("❌ Olib tashlash: " + name_of(c, a)[:40], f"a{a} yoq")] for a in ids), [key("➕ Admin qo‘shish", "qosh")], BACK]})


def role(r) -> str:
    return "student" if r["role"] == "student" else "teacher" if r["subject"] else "center" if r["center_id"] else "dev"


def find(c, cid, text: str) -> list:
    q = text.strip().lstrip("@").replace("!", "!!").replace("%", "!%").replace("_", "!_")
    like, digits = f"%{q}%", "".join(x for x in text if x.isdigit())
    phone = f"%{digits[-9:]}%" if len(digits) >= 7 else "-"
    return c.execute("SELECT id, name, username, role, IFNULL(subject,'') AS subject, center_id FROM users WHERE (name LIKE ? ESCAPE '!' OR username LIKE ? ESCAPE '!' "
                     "OR tg_username LIKE ? ESCAPE '!' OR username LIKE ? OR replace(replace(phone,' ',''),'-','') LIKE ?)" + _in(cid) + " ORDER BY role DESC, name LIMIT 11",
                     (like, like, like, phone, phone)).fetchall() if len(q) > 1 else []


def people(rows: list, title: str) -> tuple[str, dict]:
    keys = [[key(f"{r['name']} ({exams.label(r['subject']) if r['subject'] else ROLE[role(r)]})"[:60], f"o{r['id']}")] for r in rows]
    return title, {"inline_keyboard": keys + [BACK]}


def card(c, cid, uid: int) -> tuple[str, dict] | None:
    r = c.execute("SELECT u.*, (SELECT name FROM centers WHERE id=u.center_id) AS center FROM users u WHERE u.id=?" + _in(cid, "u.center_id"), (uid,)).fetchone()
    if not r:
        return None
    kind = role(r)
    out = [f"👤 {r['name']}", f"{ROLE[kind]}" + (f", {exams.label(r['subject'])}" if r["subject"] else ""), f"Login: {r['username']}"]
    out += [f"{name}: {val}" for name, val in (("Telefon", r["phone"]), ("Markaz", r["center"]), ("Guruh", r["group_name"]),
                                               ("Telegram", f"@{r['tg_username']}" if r["tg_username"] else "ulangan" if r["tg_id"] else ""), ("Oxirgi kirgan kuni", r["seen"])) if val]
    if kind == "student":
        n, avg = c.execute("SELECT COUNT(*), ROUND(AVG(percent)) FROM attempts WHERE user_id=? AND status='submitted'", (uid,)).fetchone()
        out += [f"Fanlari: {', '.join(exams.label(s) for s in (r['study_subject'], r['study_subject2']) if s) or 'tanlamagan'}",
                f"Testlar: {n} ta" + (f", o‘rtacha {int(avg)}%" if avg is not None else ""), f"Hamyon: {som(r['balance'])}"]
    elif kind == "teacher":
        out.append(f"O‘quvchilari: {c.execute('SELECT COUNT(*) FROM users WHERE ? IN (teacher_id, teacher2_id)', (uid,)).fetchone()[0]}")
    keys = [] if kind == "dev" else [[key("🔑 Yangi parol berish", f"p{uid}")]]
    return "\n".join(out), {"inline_keyboard": keys + [BACK]}


def teachers(c, cid) -> tuple[str, dict]:
    rows = c.execute("SELECT id, name, username, role, IFNULL(subject,'') AS subject, center_id FROM users WHERE role='teacher' AND IFNULL(subject,'')<>''"
                     + _in(cid) + " ORDER BY subject, name LIMIT 60").fetchall()
    text, kb = people(rows, f"👨‍🏫 O‘qituvchilar: {len(rows)}" if rows else "Hali o‘qituvchi yo‘q")
    return text, {"inline_keyboard": [[key("➕ O‘qituvchi qo‘shish", "yangi")], *kb["inline_keyboard"]]}


def topups(rows: list[dict]) -> tuple[str, dict]:
    keys = [[key(f"{r['student_name']}: {som(r['amount'])}"[:60], f"t{r['id']}")] for r in rows[:20]]
    return (f"💳 Tekshirilmagan to‘lovlar: {len(rows)}" if rows else "✅ Tekshirilmagan to‘lov yo‘q"), {"inline_keyboard": keys + [BACK]}


def topup(r: dict) -> tuple[str, dict]:
    text = (f"💳 {r['student_name']} ({r['username']})\nSumma: {som(r['amount'])}\nYuborgan: {(r['created_at'] or '')[:16].replace('T', ', ')}"
            + (f"\nIzoh: {r['note']}" if r["note"] else "") + f"\nHamyonida: {som(r['balance'])}\n\nChekni va kartaga pul tushganini tekshirib, tasdiqlang.")
    return text, {"inline_keyboard": [[key(f"✅ Tasdiqlash: {som(r['amount'])}", f"t{r['id']} ha")],
                                      *([key("❌ " + why, f"t{r['id']} r{i}")] for i, why in enumerate(REASONS)), BACK]}


def feedback(rows: list[dict]) -> tuple[str, dict]:
    rows = [r for r in rows if not r["done"]][:8]
    if not rows:
        return "✅ Ochiq taklif yoki xato yo‘q", {"inline_keyboard": [BACK]}
    text = "\n\n".join(f"{i}. {'🐞' if r['kind'] == 'xato' else '💡'} {r['name']}: {r['text'][:350]}" for i, r in enumerate(rows, 1))
    b = [key(f"✅ {i} hal bo‘ldi", f"f{r['id']}") for i, r in enumerate(rows, 1)]
    return f"📝 Taklif va xatolar\n\n{text}", {"inline_keyboard": [b[i:i + 2] for i in range(0, len(b), 2)] + [BACK]}


def ai(rows: list[dict]) -> str:
    return "🤖 AI sarfi, bugun\n\n" + "\n".join(f"{r['name']}: {r['used']}" + (f"/{r['limit']}, {r['left']}% qoldi" if r["limit"] else " so‘rov") for r in rows)
