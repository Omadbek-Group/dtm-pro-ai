"""Odam botni admin qilgan kanallar va qo‘shgan guruhlar: quizini shu yerga chiqaradi. Majburiy obunaga aloqasi yo‘q (u users va centers da)."""

SCHEMA = """
CREATE TABLE IF NOT EXISTS bot_chat(chat INTEGER NOT NULL, owner INTEGER NOT NULL, title TEXT NOT NULL, kind TEXT NOT NULL, PRIMARY KEY(chat, owner));
CREATE INDEX IF NOT EXISTS idx_bot_chat_owner ON bot_chat(owner);
"""
SHOW = 20


def changed(c, m: dict) -> None:
    """my_chat_member: bot kanal yoki guruhga qo‘shildi, yoki undan olindi."""
    chat, who = m.get("chat") or {}, (m.get("from") or {}).get("id")
    status, kind = (m.get("new_chat_member") or {}).get("status"), "kanal" if chat.get("type") == "channel" else "guruh"
    if status == "administrator" or (kind == "guruh" and status == "member"):
        if who:
            c.execute("INSERT INTO bot_chat(chat,owner,title,kind) VALUES(?,?,?,?) ON CONFLICT(chat,owner) DO UPDATE SET title=excluded.title",
                      (chat["id"], who, (chat.get("title") or kind)[:60], kind))
    else:
        c.execute("DELETE FROM bot_chat WHERE chat=?", (chat["id"],))


def moved(c, old: int, new: int) -> None:
    """Guruh superguruhga aylandi: Telegram unga yangi raqam beradi."""
    c.execute("UPDATE OR REPLACE bot_chat SET chat=? WHERE chat=?", (new, old))


def mine(c, who: int) -> list[dict]:
    return [dict(r) for r in c.execute("SELECT * FROM bot_chat WHERE owner=? ORDER BY kind, title LIMIT ?", (who, SHOW))]
