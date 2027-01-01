"""Kanal postlari navbati: admin yozgani, AI tayyorlagani va kunlik reja bitta jadvalda turadi.

Har qator — bitta post (matn yoki rasm, xohlasa bir necha test bilan). Holati: qoralama → kutmoqda (vaqti bor) → chiqdi.
«taklif» — AI kunlik rejasi: admin tasdiqlamaguncha kanalga chiqmaydi.
"""
import html
import json
import re
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS kanal_reja(
    id INTEGER PRIMARY KEY AUTOINCREMENT, owner INTEGER NOT NULL, status TEXT NOT NULL, at TEXT NOT NULL DEFAULT '', posts TEXT NOT NULL,
    raw TEXT NOT NULL DEFAULT '', rasm TEXT NOT NULL DEFAULT '', plan TEXT NOT NULL DEFAULT '', ch TEXT NOT NULL DEFAULT '',
    ids TEXT NOT NULL DEFAULT '[]', error TEXT NOT NULL DEFAULT '', changed TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_kanal_reja ON kanal_reja(status, at);
"""
HOLAT = {"qoralama": "📝 qoralama", "taklif": "🗓 tasdiq kutyapti", "kutmoqda": "🕘 navbatda", "chiqmoqda": "📤 chiqyapti", "chiqdi": "✅ kanalda", "xato": "⚠️ chiqmadi", "yoq": "🗑 o‘chirilgan"}
OPEN = ("qoralama", "taklif", "kutmoqda", "xato")
KUNLIK = 6             # kanalga bir kunda shuncha post: obunachi bezib ketmasin
KECH_QOLDI = 3         # server shuncha soat o‘chiq turgan bo‘lsa, eski post kechasi chiqib qolmasin
KUNLAR = 60            # shundan uzoqqa rejalanmaydi
CAPTION = 1024         # Telegram: rasm izohi
MEDIA = {"photo": "sendPhoto", "animation": "sendAnimation", "video": "sendVideo", "document": "sendDocument"}      # animation ichida document ham keladi: avval tekshiriladi
ASK = {"matn": "✏️ Post №{}. Yangi matnni shu xabarga javob qilib yuboring",
       "rasm": "🖼 Post №{}. Rasmni shu xabarga javob qilib yuboring",
       "tugma": "🔗 Post №{}. Tugmalarni shu xabarga javob qilib yozing, har biri yangi qatorda:\n\nRo‘yxatdan o‘tish - https://example.uz\n\nOlib tashlash uchun: yo‘q",
       "vaqt": "🕘 Post №{}. Qachon chiqsin? Shu xabarga javob qilib yozing.\n\nMasalan: 18:30 yoki 25.01 18:30"}
REPLY = re.compile(r"(✏️|🖼|🔗|🕘) Post №(\d{1,9})\.")
SIGN = {"✏️": "matn", "🖼": "rasm", "🔗": "tugma", "🕘": "vaqt"}


def make(c, owner: int, posts: list[dict], now: datetime, **kw) -> int:
    row = {"owner": owner, "status": "qoralama", "posts": json.dumps(posts, ensure_ascii=False), "changed": now.isoformat(timespec="seconds"), **kw}
    return c.execute(f"INSERT INTO kanal_reja({','.join(row)}) VALUES({','.join('?' * len(row))})", list(row.values())).lastrowid


def get(c, rid: int) -> dict | None:
    r = c.execute("SELECT * FROM kanal_reja WHERE id=?", (rid,)).fetchone()
    return {**dict(r), "posts": json.loads(r["posts"]), "ids": json.loads(r["ids"])} if r else None


def put(c, rid: int, now: datetime, **kw) -> None:
    kw = {k: json.dumps(v, ensure_ascii=False) if k in ("posts", "ids") else v for k, v in kw.items()} | {"changed": now.isoformat(timespec="seconds")}
    c.execute(f"UPDATE kanal_reja SET {','.join(k + '=?' for k in kw)} WHERE id=?", (*kw.values(), rid))


def claim(c, rid: int, now: datetime) -> bool:
    """Post bir marta chiqadi: tugma va navbat birdan kelsa ham faqat bittasi oladi."""
    return bool(c.execute(f"UPDATE kanal_reja SET status='chiqmoqda', at=?, changed=? WHERE id=? AND status IN ({','.join('?' * len(OPEN))})",
                          (*[now.isoformat(timespec="seconds")] * 2, rid, *OPEN)).rowcount)


def due(c, now: datetime) -> tuple[list[int], list[int]]:
    """(hozir chiqadiganlar, kechikib qolganlar). Chiqayotganda server o‘chib qolgani ham kechikkan hisoblanadi: takror chiqmasin."""
    t = lambda **kw: (now - timedelta(**kw)).isoformat(timespec="seconds")      # noqa: E731
    late = [r[0] for r in c.execute("SELECT id FROM kanal_reja WHERE (status='kutmoqda' AND at<?) OR (status='chiqmoqda' AND changed<?)", (t(hours=KECH_QOLDI), t(minutes=10)))]
    for rid in late:
        put(c, rid, now, status="xato", error="vaqtida chiqmadi: server to‘xtab qolgan edi. Kanalni ko‘rib, kerak bo‘lsa qayta joylang")
    return [r[0] for r in c.execute("SELECT id FROM kanal_reja WHERE status='kutmoqda' AND at<=? ORDER BY at, id", (now.isoformat(timespec="seconds"),))], late


def day_full(c, day: str, but: int = 0) -> bool:
    return c.execute("SELECT COUNT(*) FROM kanal_reja WHERE id<>? AND status IN ('kutmoqda','chiqmoqda','chiqdi') AND substr(at,1,10)=?",
                     (but, day)).fetchone()[0] >= KUNLIK


def plan(c, day: str) -> list[dict]:
    return [get(c, r[0]) for r in c.execute("SELECT id FROM kanal_reja WHERE plan=? ORDER BY id", (day,)).fetchall()]


def approve(c, rows: list[dict], now: datetime) -> int:
    """Tasdiqlangan reja navbatga tushadi. Vaqti o‘tib ketgani hozirdan boshlab soatiga bittadan chiqadi."""
    nxt, n = now + timedelta(minutes=2), 0
    for r in rows:
        if r["status"] != "taklif":
            continue
        at = datetime.fromisoformat(r["at"])
        if at < nxt:
            at = nxt
        nxt = at + timedelta(hours=1)
        put(c, r["id"], now, status="kutmoqda", at=at.isoformat(timespec="seconds"))
        n += 1
    return n


def own(msg: dict) -> dict | None:
    """Adminning o‘z xabari post bo‘ladi: matni, qalin va havolalari o‘zgarmaydi."""
    base = {"start": "s_kanal", "kind": "admin", "asis": True}
    if msg.get("text"):
        return {**base, "method": "sendMessage", "title": head(msg["text"]), "params": {"text": msg["text"], **({"entities": msg["entities"]} if msg.get("entities") else {})}}
    for key, method in MEDIA.items():
        if f := msg.get(key):
            cap = msg.get("caption") or ""
            return {**base, "method": method, "title": head(cap) or "Rasm yoki video", "params": {
                key: (f[-1] if key == "photo" else f)["file_id"], **({"caption": cap} if cap else {}), **({"caption_entities": msg["caption_entities"]} if msg.get("caption_entities") else {})}}
    return None


def head(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text).strip().split("\n")[0][:60]


def bold(text: str) -> str:
    """AI matni: birinchi qator qalin sarlavha."""
    first, _, rest = html.escape(text, quote=False).partition("\n")
    return f"<b>{first}</b>\n{rest}" if rest else first


def set_text(post: dict, text: str, entities: list | None = None, ai: bool = False) -> dict:
    """Matnni almashtiradi, rasm va tugmalar joyida qoladi. Rasm izohi uzun bo‘lsa ValueError."""
    field = "text" if post["method"] == "sendMessage" else "caption"
    if post["method"] == "sendPoll":
        raise ValueError("Test savolining matni o‘zgartirilmaydi, uni o‘chirib, yangisini tuzing")
    if len(text) > (4000 if field == "text" else CAPTION):
        raise ValueError(f"Rasmli post matni {CAPTION} belgidan oshmasin, hozir {len(text)}" if field == "caption" else "Post 4000 belgidan oshmasin")
    drop = ("parse_mode", "entities", "caption_entities", field)
    params = {k: v for k, v in post["params"].items() if k not in drop} | {field: bold(text) if ai else text}
    params |= {"parse_mode": "HTML"} if ai else {("entities" if field == "text" else "caption_entities"): entities} if entities else {}
    return {**{k: v for k, v in post.items() if k not in ("asis", "dyn")}, "params": params, "title": head(text), **({} if ai else {"asis": True})}


def set_photo(post: dict, file_id: str) -> dict:
    """Matnli postga rasm qo‘shadi yoki rasmni almashtiradi."""
    p = post["params"]
    if post["method"] == "sendPoll":
        raise ValueError("Test postiga rasm qo‘shib bo‘lmaydi")
    text = p.get("text") or p.get("caption") or ""
    if len(html.unescape(re.sub(r"<[^>]+>", "", text)) if p.get("parse_mode") else text) > CAPTION:
        raise ValueError(f"Rasmli post matni {CAPTION} belgidan oshmasin. Avval matnni qisqartiring")
    ents = p.get("entities") or p.get("caption_entities")
    return {**{k: v for k, v in post.items() if k != "dyn"}, "method": "sendPhoto", "params": {
        "photo": file_id, **({"caption": text} if text else {}), **({"caption_entities": ents} if ents else {}), **({"parse_mode": p["parse_mode"]} if p.get("parse_mode") else {})}}


def parse_keys(text: str) -> list[list[dict]]:
    """«Nomi - havola» qatorlari. Xato qator bo‘lsa ValueError."""
    if re.fullmatch(r"yo.?q|olib tashla", text.strip(), re.I):
        return []
    out = []
    for line in filter(None, map(str.strip, text.split("\n"))):
        m = re.fullmatch(r"(.{1,60}?)\s*[-–—|]\s*(https://\S+|@\w{5,32}|t\.me/\S+)", line)
        if not m:
            raise ValueError(f"«{line[:60]}» tushunarsiz. Mana bunday yozing: Nomi - https://havola")
        url = "https://t.me/" + m[2][1:] if m[2][0] == "@" else m[2] if m[2].startswith("https") else "https://" + m[2]
        out.append([{"text": m[1].strip(), "url": url}])
    if not 1 <= len(out) <= 6:
        raise ValueError("Tugmalar 1 tadan 6 tagacha bo‘lsin")
    return out


def parse_time(text: str, now: datetime) -> datetime:
    m = re.fullmatch(r"(?:(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?\s+)?(\d{1,2})[:.](\d{2})", text.strip())
    try:
        at = now.replace(hour=int(m[4]), minute=int(m[5]), second=0, microsecond=0)
        if m[1]:
            at = at.replace(day=1).replace(year=int(m[3] or now.year), month=int(m[2])).replace(day=int(m[1]))
            if not m[3] and at < now - timedelta(days=30):      # dekabrda «5.01» deyilsa, kelasi yil
                at = at.replace(year=now.year + 1)
        elif at <= now:
            at += timedelta(days=1)
    except (TypeError, ValueError):
        raise ValueError("Vaqt tushunarsiz. Mana bunday yozing: 18:30 yoki 25.01 18:30")
    if not now < at <= now + timedelta(days=KUNLAR):
        raise ValueError(f"Vaqt kelajakda va {KUNLAR} kundan yaqin bo‘lsin")
    return at


def times(rid: int, now: datetime) -> dict:
    day = now.replace(minute=0, second=0, microsecond=0)
    options = [("1 soatdan keyin", now + timedelta(hours=1)), *((f"Bugun {h}:00", day.replace(hour=h)) for h in (14, 19)),
               *((f"Ertaga {h:02}:00", day.replace(hour=h) + timedelta(days=1)) for h in (9, 14, 19))]
    keys = [{"text": name, "callback_data": f"/post {rid} vaqt {at:%Y%m%d%H%M}"} for name, at in options if at > now + timedelta(minutes=5)]
    return {"inline_keyboard": [*(keys[i:i + 2] for i in range(0, len(keys), 2)), [{"text": "⌨️ Boshqa vaqt", "callback_data": f"/post {rid} vaqt"}],
                                [{"text": "⬅️ Orqaga", "callback_data": f"/post {rid}"}]]}


def when(at: str) -> str:
    return f"{at[8:10]}.{at[5:7]} {at[11:16]}" if at else ""


def title(r: dict) -> str:
    return r["posts"][0]["title"] or "Post"


def card(r: dict) -> str:
    """Ko‘rinish ostidagi boshqaruv xabari."""
    polls = sum(p["method"] == "sendPoll" for p in r["posts"])
    out = [f"📌 Post №{r['id']}: {title(r)}", HOLAT[r["status"]] + (f", {when(r['at'])}" if r["at"] and r["status"] in ("kutmoqda", "taklif") else "")]
    if polls:
        out.append(f"🧩 {polls} ta test savoli" + (". Javoblarni AI belgilagan, joylashdan oldin tekshiring" if any(p.get("ai") for p in r["posts"]) and r["status"] != "chiqdi" else ""))
    if r["error"]:
        out.append("⚠️ " + r["error"])
    if r["rasm"] and r["status"] != "chiqdi":
        out.append(f"\n🎨 Rasm uchun tavsif: {r['rasm']}\n\nRasmni shu tavsif bilan tayyorlab, «🖼 Rasm» tugmasi bilan qo‘shing.")
    return "\n".join(out)


def keys(r: dict, ai: bool) -> dict:
    k = lambda text, act: {"text": text, "callback_data": f"/post {r['id']} {act}"}      # noqa: E731
    rows, words = [], r["posts"][0]["method"] != "sendPoll"
    if r["status"] in OPEN:
        if r["status"] == "taklif":
            rows.append([k(f"✅ Tasdiqlash ({r['at'][11:16]})", "ha")])
        rows.append([k("📤 Hozir joylash", "joyla"), k("🕘 Vaqt belgilash", "qachon")])
        if words:
            rows.append([k("✏️ Matn", "matn"), k("🖼 Rasm", "rasm"), k("🔗 Tugma", "tugma")])
        if r["raw"] and ai:
            rows.append([k("🤖 AI boshqacha yozsin", "yana"), k("📝 O‘z matnim", "asl")])
        rows.append([k("🗑 Bekor qilish", "yoq")])
    elif r["status"] == "chiqdi" and r["ids"]:
        if words:
            rows.append([k("✏️ Matn", "matn"), k("🔗 Tugma", "tugma")])
        rows.append([k("🗑 Kanaldan o‘chirish", "ochir")])
    return {"inline_keyboard": [*rows, [{"text": "🗂 Hamma postlar", "callback_data": "/post royxat"}]]}


def listing(c) -> tuple[str, dict]:
    wait = [get(c, r[0]) for r in c.execute("SELECT id FROM kanal_reja WHERE status IN ('kutmoqda','taklif') ORDER BY at, id LIMIT 15").fetchall()]
    done = [get(c, r[0]) for r in c.execute("SELECT id FROM kanal_reja WHERE status IN ('chiqdi','xato','qoralama') ORDER BY id DESC LIMIT 10").fetchall()]
    rows = [[{"text": f"{HOLAT[r['status']].split()[0]} {when(r['at']) + ' ' if r['status'] in ('kutmoqda', 'taklif') else ''}{title(r)}"[:60], "callback_data": f"/post {r['id']}"}] for r in wait + done]
    return ("🗂 Kanal postlari\n\n" + (f"Navbatda: {len(wait)} ta. Ko‘rish yoki o‘zgartirish uchun bosing 👇" if rows else "Hali post yo‘q."),
            {"inline_keyboard": [*rows, [{"text": "✍️ Yangi post", "callback_data": "/post"}, {"text": "⬅️ Orqaga", "callback_data": "/nazorat"}]]})


def plan_text(rows: list[dict]) -> str:
    return ("🗓 Bugungi kontent rejasi\n\n" + "\n".join(f"{r['at'][11:16]} {name}: {title(r)} ({HOLAT[r['status']]})" for r, name in zip(rows, ("☀️ Bilim va yangilik", "🧩 Test", "🌙 Natija va muhokama")))
            + "\n\nTasdiqlamasangiz, rejadagi post chiqmaydi. Ko‘rish yoki tahrirlash uchun postni bosing.")


def plan_keys(rows: list[dict]) -> dict:
    return {"inline_keyboard": [*([[{"text": "✅ Hammasini tasdiqlash", "callback_data": "/post reja ha"}]] if any(r["status"] == "taklif" for r in rows) else []),
                                *([{"text": f"👁 {r['at'][11:16]} {title(r)}"[:60], "callback_data": f"/post {r['id']}"}] for r in rows),
                                [{"text": "⬅️ Orqaga", "callback_data": "/nazorat"}]]}
