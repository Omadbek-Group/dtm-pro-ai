"""Yangiliklar: rasmiy Telegram kanallarning ochiq sahifasidan sarlavha, qisqa matn va havola olinadi. To‘liq matn kanalning o‘zida o‘qiladi.

gov.uz chet eldagi serverlarga 403 qaytaradi (Railway — chet elda), kanallar esa gov.uz/oz/uzbmb va gov.uz/oz/edu sahifalarida ko‘rsatilganlari.
"""
import html
import re
import urllib.request
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS yangilik(id INTEGER PRIMARY KEY, source TEXT NOT NULL, title TEXT NOT NULL, anons TEXT NOT NULL, at TEXT NOT NULL);
"""
SOURCES = {"BaholashUz": "Bilim va malakalarni baholash agentligi", "eduuz": "Ta’lim va ilm-fan vazirligi"}   # kanal → ko‘rinadigan nomi
PAGES = 3                             # bitta sahifada 20 tagacha xabar
# Kanallar hamma narsani yozadi, bizga imtihon, sertifikat va qabulga oidi kerak
ONLY = re.compile(r"imtihon|sertifikat|test sinov|test topshiri|qabul(?! qil)|abituri?y?ent|bakalavr|magistr|kvota|davlat grant|grant o.rin|stipendi|oliy ta.lim|\bOT[MT]\b|o.quv markaz|texnikum|litsey|olimpiada|nostrifika|\bDTM\b", re.I)
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2190-\u21FF\u2300-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]")
OLD = str.maketrans({"ö": "o‘", "ğ": "g‘", "ş": "sh", "ç": "ch", "Ö": "O‘", "Ğ": "G‘", "Ş": "Sh", "Ç": "Ch", "ʻ": "‘", "ʼ": "’"})   # bazada eski alifbo, sayt o‘zi o‘giradi


def _lines(text: str) -> list[str]:
    """Xabar qatorlari: belgi, teg, #heshteg va kanalga obuna taklifisiz."""
    text = re.sub(r"<br\s*/?>|</?blockquote[^>]*>", "\n", text)
    text = EMOJI.sub("", html.unescape(re.sub(r"<[^>]+>", "", text)))
    lines = (" ".join(re.sub(r"#\w+", "", x).split()) for x in text.split("\n"))
    return [x.translate(OLD) for x in lines if re.search(r"\w", x) and not re.search(r"obuna bo|(telegram|facebook|instagram|youtube) ?\|", x, re.I)]


def _cut(s: str, limit: int) -> str:
    return s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + "…"


def parse(page: str, source: str) -> tuple[list[tuple], int]:
    """Yangiliklar va sahifadagi eng eski xabar raqami. Tuzilishi o‘zgarsa ValueError: jim bo‘sh ro‘yxat qaytmaydi."""
    out, posts = [], []
    for m in page.split("tgme_widget_message_wrap")[1:]:
        post = re.search(rf'data-post="{source}/(\d+)"', m)
        at = re.search(r'<time datetime="([^"]+)" class="time"', m)
        if not (post and at):
            continue
        posts.append(int(post[1]))
        text = re.search(r'js-message_text"[^>]*>(.*?)</div>', m, re.S)
        lines = _lines(text[1]) if text else []
        title, anons = (_cut(lines[0], 200), _cut(" ".join(lines[1:]), 300)) if lines else ("", "")
        if ONLY.search(f"{title} {anons}"):
            local = datetime.fromisoformat(at[1]).replace(tzinfo=None) + timedelta(hours=5)      # manba UTC da beradi
            # ikki kanal raqami to‘qnashmasin: oxirgi raqam — kanal
            out.append((posts[-1] * 10 + list(SOURCES).index(source), source, title, anons,
                        local.isoformat(timespec="seconds")))
    if not posts:
        raise ValueError(f"{source}: xabarlar topilmadi")
    return out, min(posts)


def fetch(source: str) -> list[tuple]:
    out, before = [], ""
    for _ in range(PAGES):
        req = urllib.request.Request(f"https://t.me/s/{source}{before}", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            rows, oldest = parse(r.read(3_000_000).decode("utf-8", "replace"), source)
        out += rows
        before = f"?before={oldest}"
    return out


def save(c, rows: list[tuple]) -> None:
    c.executemany("INSERT INTO yangilik(id,source,title,anons,at) VALUES(?,?,?,?,?) "
                  "ON CONFLICT(id) DO UPDATE SET title=excluded.title, anons=excluded.anons, at=excluded.at", rows)


def latest(c, limit: int = 40) -> list[dict]:
    return [{"id": r["id"], "title": r["title"], "anons": r["anons"], "at": r["at"], "source": SOURCES[r["source"]],
             "url": f"https://t.me/{r['source']}/{r['id'] // 10}"}
            for r in c.execute("SELECT * FROM yangilik ORDER BY at DESC, id DESC LIMIT ?", (limit,))]
