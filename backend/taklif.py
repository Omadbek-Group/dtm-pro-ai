"""«Taklif va xatolar»: o‘quvchi va o‘qituvchi yozadi (saytda yoki botda /taklif), dasturchi o‘z oynasida ko‘radi va hal bo‘lganini belgilaydi."""

SCHEMA = """
CREATE TABLE IF NOT EXISTS takliflar(
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL, text TEXT NOT NULL, done INTEGER DEFAULT 0, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_takliflar_done ON takliflar(done, id);
"""
KUNIGA = 10
MIN, MAX = 5, 1000
RAHMAT = "Rahmat! Xabaringiz dasturchiga yetdi. Holatini saytdagi «Taklif va xatolar» bo‘limida ko‘rasiz"


def add(c, uid: int, kind: str, text: str, now: str) -> str | None:
    """Xabarni yozadi. Yozib bo‘lmasa sababini qaytaradi. now — ISO vaqt."""
    text = text.strip()
    if not MIN <= len(text) <= MAX:
        return f"Xabar {MIN} dan {MAX} belgigacha bo‘lsin"
    if c.execute("SELECT COUNT(*) FROM takliflar WHERE user_id=? AND substr(created_at,1,10)=?", (uid, now[:10])).fetchone()[0] >= KUNIGA:
        return f"Bir kunda {KUNIGA} tagacha xabar yuborsa bo‘ladi. Ertaga davom eting"
    c.execute("INSERT INTO takliflar(user_id,kind,text,created_at) VALUES(?,?,?,?)", (uid, kind, text, now))
    return None


def rows(c, uid: int | None) -> list[dict]:
    """uid — faqat shu odamniki, None — dasturchi uchun hammasi. Hal bo‘lmaganlari tepada."""
    # shortcut: sahifalash yo‘q, oxirgi 200 tasi ko‘rinadi; xabar ko‘paysa qo‘shilsin
    return [dict(r) for r in c.execute(
        "SELECT t.id, t.kind, t.text, t.done, t.created_at, u.name, u.role, (SELECT name FROM centers WHERE id=u.center_id) AS center "
        "FROM takliflar t JOIN users u ON u.id=t.user_id WHERE ? IS NULL OR t.user_id=? ORDER BY t.done, t.id DESC LIMIT 200", (uid, uid))]
