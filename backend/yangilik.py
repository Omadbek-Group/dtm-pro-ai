"""Yangiliklar: gov.uz dagi rasmiy sahifalardan sarlavha, qisqa matn va havola olinadi. To‘liq matn manbaning o‘zida o‘qiladi."""
import html
import json
import re
import urllib.request

SCHEMA = """
CREATE TABLE IF NOT EXISTS yangilik(id INTEGER PRIMARY KEY, source TEXT NOT NULL, title TEXT NOT NULL, anons TEXT NOT NULL, at TEXT NOT NULL);
"""
# manba → (ko‘rinadigan nomi, faqat shu so‘zlar bor yangiliklar). Vazirlik hamma narsani yozadi, bizga imtihon va qabulga oidi kerak
SOURCES = {
    "uzbmb": ("Bilim va malakalarni baholash agentligi", None),
    "edu": ("Ta’lim va ilm-fan vazirligi", re.compile(
        r"imtihon|sertifikat|test sinov|qabul|abituriyent|bakalavr|magistr|oliy ta.lim|kvota|grant|stipendi|olimpiada|\bDTM\b", re.I)),
}
OLD = str.maketrans({"ö": "o‘", "ğ": "g‘", "ş": "sh", "ç": "ch", "Ö": "O‘", "Ğ": "G‘", "Ş": "Sh", "Ç": "Ch"})   # bazada eski alifbo, sayt o‘zi o‘giradi


def _clean(s, limit: int) -> str:
    s = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s if isinstance(s, str) else "")).split())
    if re.fullmatch(r"\$\w+", s):      # Next.js uzun matn o‘rniga qo‘ygan ishora
        return ""
    return (s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + "…").translate(OLD)


def parse(page: str, source: str) -> list[tuple]:
    """Sahifa ichidagi tayyor ro‘yxat (Next.js ma’lumoti). Tuzilishi o‘zgarsa ValueError: jim bo‘sh ro‘yxat qaytmaydi."""
    data = "".join(json.loads(m) for m in re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', page))
    mark = '"data":{"data":'
    if (i := data.find(mark)) < 0:
        raise ValueError(f"{source}: yangiliklar ro‘yxati topilmadi")
    only = SOURCES[source][1]
    out = []
    for r in json.JSONDecoder().raw_decode(data, i + len(mark))[0]:
        title, anons, at = _clean(r.get("title"), 200), _clean(r.get("anons"), 300), str(r.get("date") or "").replace(" ", "T")
        if title and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", at) and (not only or only.search(f"{title} {anons}")):
            out.append((int(r["id"]), source, title, "" if anons == title else anons, at))
    return out


def fetch(source: str) -> list[tuple]:
    req = urllib.request.Request(f"https://gov.uz/oz/{source}/news/news", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return parse(r.read(3_000_000).decode("utf-8", "replace"), source)


def save(c, rows: list[tuple]) -> None:
    c.executemany("INSERT INTO yangilik(id,source,title,anons,at) VALUES(?,?,?,?,?) "
                  "ON CONFLICT(id) DO UPDATE SET title=excluded.title, anons=excluded.anons, at=excluded.at", rows)


def latest(c, limit: int = 40) -> list[dict]:
    return [{"id": r["id"], "title": r["title"], "anons": r["anons"], "at": r["at"], "source": SOURCES[r["source"]][0],
             "url": f"https://gov.uz/oz/{r['source']}/news/view/{r['id']}"}
            for r in c.execute("SELECT * FROM yangilik ORDER BY at DESC, id DESC LIMIT ?", (limit,))]
