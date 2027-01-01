"""Bot DTM PRO AI ning o‘zi haqida javob beradi. Ma’lumot qo‘lda yozib qo‘yilmaydi: buyruqlar, narxlar, sanalar va yangilanishlar
kod va bazadan, kanal postlari kanalning ochiq sahifasidan olinadi, shuning uchun ular o‘zgarsa javob ham o‘zgaradi."""
import html
import json
import re
import urllib.request

import kanal
import telegram

MOST = 5400            # AI doskasi 6000 belgi, qolgani ko‘rsatmaga (boshi kesilib qolmasin)
POSTS = 12
# fan savollariga tushib qolmasin: «kanal», «platforma», «narx» fizika, geografiya va masalalarda ham uchraydi
ASK = re.compile(r"\bdtm\s*pro\b|\b(bu |shu )(sayt|bot|platforma|ilova)|\b(sayt|bot|ilova|platforma)(ingiz|da|ga|ni|ning|dan)\b|\b(veb|web)[ -]?sayt|telegram kanal|"
                 r"\bkanal(ingiz|da|dagi|ga)\b|\bhamyon|\bmock\b|\bobuna bo|\b(sen|siz)\s*(kim|nima)|nima(lar)?ni? qila ol|\bdtm\b.{0,40}\b(qachon|necha|nechta|ball)", re.I)
LINKS = (("imtihon|mock|sertifikat|ielts|dtm|sat", "📝 Imtihonlar", "/im"), ("quiz|test", "🧩 Quiz", "/quiz"), ("yarat|tuz", "➕ Quiz yaratish", "/yarat"),
         ("natija|ball", "📂 Natijalarim", "/natijalar"), ("narx|to.lov|pul|hamyon|bepul|qancha turadi", "💰 Hamyon", "/hamyon"), ("sana|qachon|ro.yxat", "📅 Sanalar", "/sanalar"),
         ("ustoz|o.qituvchi|guruh", "👨‍🏫 Ustozlar uchun", "/ustoz"), ("yangilik", "📰 Yangiliklar", "/yangiliklar"), ("kanal", "📡 Kanal va guruhlarim", "/chatlarim"))
HAQIDA = ("DTM PRO AI — DTM, milliy sertifikat, IELTS, Multilevel, SAT, olimpiada va boshqa imtihonlarga tayyorlaydigan o‘quv platforma: sayt va Telegram bot. "
          "Rasmiy davlat tashkiloti emas, natijalari taxminiy. Sayt va botda akkaunt va natijalar bitta. Saytga login-parol, Google yoki Telegram bilan kiriladi. "
          "AI ustoz mavzuni doskada ovoz bilan tushuntiradi, ovozli ustozlar jonli suhbatlashadi. Ustoz guruh ochadi, test beradi, natijani ko‘radi. "
          "Asoschilar: Saminov school, Omadbek Group; g‘oya muallifi Abduvohid Maxmudjonov.")


def about(text: str) -> bool:
    return len(text) <= 300 and bool(ASK.search(text))


def links(text: str, site: str, channel: str) -> dict:
    """Savolga mos bo‘limlar: ko‘pi bilan to‘rttasi, pastda sayt va kanal."""
    keys = [{"text": name, "callback_data": cmd} for rx, name, cmd in LINKS if re.search(rf"\b({rx})", text, re.I)][:4]
    web = [*([{"text": "🌐 Sayt", "url": site}] if site.startswith("https://") else []), *([{"text": "📢 Kanal", "url": telegram.link(channel)}] if channel else [])]
    return {"inline_keyboard": [*(keys[i:i + 2] for i in range(0, len(keys), 2)), *([web] if web else [])]}


def parse(page: str, channel: str) -> list[dict]:
    """Kanal sahifasidagi matnli postlar, yangisi oxirida. Tuzilishi o‘zgarsa ValueError: eski postlar o‘chib ketmasin."""
    parts, out = page.split("tgme_widget_message_wrap")[1:], []
    for m in parts:
        at = re.search(r'<time datetime="(\d{4}-\d\d-\d\d)', m)
        text = re.search(r'js-message_text"[^>]*>(.*?)</div>', m, re.S)
        clean = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text[1])).split()) if text else ""
        if at and len(clean) > 25:             # «Channel photo updated» kabi xizmat yozuvlari kerak emas
            out.append({"at": at[1], "text": clean[:600]})
    if not parts:
        raise ValueError(f"{channel}: postlar topilmadi")
    return out[-POSTS:]


def fetch(channel: str) -> str:
    """Kanalning ochiq sahifasi."""
    req = urllib.request.Request("https://t.me/s/" + channel.lstrip("@"), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(3_000_000).decode("utf-8", "replace")


def save(c, posts: list[dict]) -> None:
    c.execute("INSERT INTO meta(key,value) VALUES('kanal_matn',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (json.dumps(posts, ensure_ascii=False),))


def facts(c, site: str, channel: str, prices: str, dates: str) -> str:
    row = c.execute("SELECT value FROM meta WHERE key='kanal_matn'").fetchone()
    out = (f"{HAQIDA}\nSayt: {site}\nTelegram kanal: {channel}\nBot: @{telegram.bot().get('username', '')}\n\nNarx: {prices}\n\nBot buyruqlari:\n"
           + "\n".join(f"/{k} — {v}" for k, v in telegram.COMMANDS.items()) + "\n\nSo‘nggi yangilanishlar:\n" + "\n".join("- " + t for _, t in kanal.YANGILANISH[-6:])
           + f"\n\nImtihon sanalari:\n{dates[:900]}\n\nKanaldagi oxirgi postlar (yangisi birinchi):")
    for p in reversed(json.loads(row["value"]) if row else []):
        line = f"\n- {p['at']}: {p['text'][:350]}"
        if len(out) + len(line) > MOST:
            break
        out += line
    return out[:MOST]
