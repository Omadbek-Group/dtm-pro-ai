"""Guruh himoyasi: bot begona havola va reklamani o‘chiradi, guruh admini yoqsa, yozish uchun odam qo‘shishni ham so‘raydi.

Ikkalasi alohida yoqiladi va boshida o‘chiq turadi. Guruhdagi odamlarning ismi va xabari saqlanmaydi, faqat kim kimni qo‘shgani (raqamlar).
"""
import re

SCHEMA = """
CREATE TABLE IF NOT EXISTS group_rules(chat INTEGER PRIMARY KEY, links INTEGER NOT NULL DEFAULT 0, need INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS group_adds(chat INTEGER NOT NULL, added INTEGER NOT NULL, who INTEGER NOT NULL, PRIMARY KEY(chat, added));
CREATE INDEX IF NOT EXISTS idx_group_adds ON group_adds(chat, who);
"""
COLUMNS = (("group_rules", "mute", "INTEGER NOT NULL DEFAULT 0"),)
MUTE_AFTER, MUTE_HOURS = 3, 24      # shuncha reklamadan keyin shuncha soat yoza olmaydi
NEED = (0, 1, 3, 5, 10)       # yozish uchun nechta odam qo‘shish kerak; 0 — shart emas
WARN_SECONDS = 30             # ogohlantirish shundan keyin o‘chadi, guruh to‘lib ketmaydi
# odam yozgan xabar turlari. Qolgani («guruhga qo‘shildi», «rasm almashdi») Telegram’ning o‘z xabari
CONTENT = {"text", "caption", "photo", "video", "animation", "document", "audio", "voice", "video_note", "sticker", "poll", "contact", "location",
           "venue", "dice", "game", "story"}


def rules(c, chat: int) -> dict:
    r = c.execute("SELECT links, need, mute FROM group_rules WHERE chat=?", (chat,)).fetchone()
    return dict(r) if r else {"links": 0, "need": 0, "mute": 0}


def save(c, chat: int, **new) -> dict:
    r = {**rules(c, chat), **new}
    c.execute("INSERT INTO group_rules(chat,links,need,mute) VALUES(?,?,?,?) ON CONFLICT(chat) DO UPDATE SET links=excluded.links, need=excluded.need, mute=excluded.mute",
              (chat, r["links"], r["need"], r["mute"]))
    return r


def moved(c, old: int, new: int) -> None:
    """Guruh superguruhga aylansa Telegram raqamini almashtiradi (botni admin qilganda ham shunday bo‘ladi)."""
    for table in ("group_rules", "group_adds"):
        c.execute(f"UPDATE OR REPLACE {table} SET chat=? WHERE chat=?", (new, old))


def add(c, chat: int, who: int, people: list[dict]) -> int:
    """Odam qo‘shildi. Bot va o‘zi kirgan odam sanalmaydi, chiqib qayta kirgan ham bir marta sanaladi. Nechta yangi odam ekani."""
    return sum(c.execute("INSERT OR IGNORE INTO group_adds(chat,added,who) VALUES(?,?,?)", (chat, p["id"], who)).rowcount
               for p in people if not p.get("is_bot") and p["id"] != who)


def added(c, chat: int, who: int) -> int:
    return c.execute("SELECT COUNT(*) FROM group_adds WHERE chat=? AND who=?", (chat, who)).fetchone()[0]


def _entities(msg: dict) -> list[tuple[str, str]]:
    """(turi, matni yoki havolasi). Telegram o‘rinni UTF-16 da sanaydi: smaylik ikki birlik."""
    out = []
    for text, ents in ((msg.get("text"), msg.get("entities")), (msg.get("caption"), msg.get("caption_entities"))):
        raw = (text or "").encode("utf-16-le")
        for e in ents or []:
            out.append((e["type"], e.get("url") or raw[2 * e["offset"]:2 * (e["offset"] + e["length"])].decode("utf-16-le", "ignore")))
    return out


def is_ad(msg: dict, bot: str, site: str) -> bool:
    """Aniq reklama: havola, kanaldan uzatilgan xabar, tugmali xabar, hikoya. Shu bot va sayt havolasi mumkin."""
    origin = (msg.get("forward_origin") or {}).get("type") or (msg.get("forward_from_chat") or {}).get("type")
    keys = (msg.get("reply_markup") or {}).get("inline_keyboard") or []
    if origin == "channel" or "story" in msg or any(b.get("url") for row in keys for b in row):
        return True
    ours = re.compile(rf"(https?://)?t\.me/{re.escape(bot)}(\?\S*)?|{re.escape(site)}(/\S*)?", re.I)
    return any(kind in ("url", "text_link") and not (bot and ours.fullmatch(link)) for kind, link in _entities(msg))


def mentions(msg: dict, bot: str) -> list[str]:
    """Matndagi @nomlar (birinchi 3 tasi): kanal yoki guruh nomi ekanini main Telegram’dan so‘raydi, odam nomi reklama emas."""
    return [t for kind, t in _entities(msg) if kind == "mention" and t.lower() != "@" + bot.lower()][:3]


def text(title: str, r: dict) -> str:
    return (f"🛡 Guruh himoyasi: {title}\n\n"
            + ("✅ Reklama va havolalar o‘chiriladi" if r["links"] else "▫️ Reklama va havolalarga tegilmaydi") + "\n"
            + (f"✅ {MUTE_AFTER} marta reklama tashlagan odam {MUTE_HOURS} soat yoza olmaydi\n" if r["mute"] else "")
            + (f"✅ Yozish uchun {r['need']} ta odam qo‘shish kerak" if r["need"] else "▫️ Yozish uchun odam qo‘shish shart emas")
            + "\n\nQoidalar guruh adminlariga tegishli emas. Odam qo‘shish sharti yoqilgandan keyin qo‘shilganlar sanaladi. Sozlamani faqat guruh admini o‘zgartiradi.")


def keys(r: dict) -> dict:
    return {"inline_keyboard": [
        [{"text": "🚫 Reklamani o‘chirish: " + ("yoqilgan" if r["links"] else "o‘chiq"), "callback_data": "/himoya havola"}],
        [{"text": f"🔇 {MUTE_AFTER} ta reklamaga {MUTE_HOURS} soat jim: " + ("yoqilgan" if r["mute"] else "o‘chiq"), "callback_data": "/himoya jim"}],
        [{"text": "👥 Odam qo‘shish sharti:", "callback_data": "/himoya"}],
        [{"text": ("✅ " if n == r["need"] else "") + (str(n) if n else "Shart emas"), "callback_data": f"/himoya odam {n}"} for n in NEED]]}
