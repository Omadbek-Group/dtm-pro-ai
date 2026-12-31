"""Do‘stni bellashuvga chorlash: do‘st aynan o‘sha savollarni ishlaydi, ikkala natija yonma-yon ko‘rinadi.

Havola bazada saqlanmaydi: urinish raqami imzolangan, shuning uchun begona natijani raqam terib ochib bo‘lmaydi.
"""
import hashlib
import hmac
import json
import re

import exams


def token(secret: str, attempt_id: int) -> str:
    return f"{attempt_id}_" + hmac.new(secret.encode(), f"duel:{attempt_id}".encode(), hashlib.sha256).hexdigest()[:16]


def shareable(a) -> bool:
    """Mock savollari e’longacha yopiq, faqat yozma ishda esa solishtiradigan ball yo‘q."""
    return a["status"] == "submitted" and not a["mock_id"] and bool(a["total"])


def find(c, secret: str, tok: str):
    """Havoladagi urinish va chorlagan odam; imzo noto‘g‘ri yoki test tugallanmagan bo‘lsa None."""
    m = re.fullmatch(r"([1-9][0-9]{0,14})_[0-9a-f]{16}", tok or "")
    if not m or not hmac.compare_digest(token(secret, int(m[1])), tok):
        return None
    a = c.execute("SELECT a.*, u.name AS owner, u.tg_id AS owner_tg FROM attempts a JOIN users u ON u.id=a.user_id "
                  "WHERE a.id=?", (int(m[1]),)).fetchone()
    return a if a and shareable(a) else None


def playable(c, a) -> bool:
    """Hamma savol hali bazada va shu o‘quvchiga ochiq. exams.center_scope ichida chaqiriladi: boshqa markaz savoli
    va tugamagan mock to‘plami havola orqali chiqib ketmasin."""
    ids = {q for b in json.loads(a["blocks"]) for q in b["question_ids"]}
    n = c.execute(f"SELECT COUNT(*) FROM questions WHERE id IN ({','.join('?' * len(ids))}) "
                  f"AND {exams.center_sql()} AND {exams.open_sql()}", [*ids]).fetchone()[0]
    return n == len(ids)


def rivals(c, a) -> list[dict]:
    """Shu testni ishlagan raqiblar: meni chorlagan odam, so‘ng men chorlaganlar."""
    return [{**dict(r), "challenger": bool(r["challenger"])} for r in c.execute(
        "SELECT u.name, x.correct, x.total, x.id=? AS challenger FROM attempts x JOIN users u ON u.id=x.user_id "
        "WHERE x.status='submitted' AND (x.id=? OR x.duel_of=?) ORDER BY challenger DESC, x.correct DESC LIMIT 50",
        (a["duel_of"], a["duel_of"], a["id"]))]


def share_text(a) -> str:
    return f"Men «{a['title']}» testida {a['correct']}/{a['total']} topdim. Sen-chi? Aynan shu savollarni ishlab ko‘r!"


def invite_text(a) -> str:
    return (f"⚔️ {a['owner']} sizni bellashuvga chorladi!\n\n{a['title']}: {a['correct']}/{a['total']} to‘g‘ri.\n"
            "Siz ham aynan shu savollarni ishlaysiz. Kim ko‘p topadi?")


def result_text(d, mine) -> str:
    """Do‘stining quizini tugatgan odamga: kim yutdi. d — chorlagan odamning urinishi."""
    end = "Siz yutdingiz 🏆" if mine["correct"] > d["correct"] else f"{d['owner']} yutdi 🔥" if mine["correct"] < d["correct"] else "Durang 🤝"
    return f"⚔️ Siz: {mine['correct']}/{mine['total']}\n{d['owner']}: {d['correct']}/{d['total']}\n{end}"


def news_text(a, friend: str, correct: int) -> str:
    end = "Siz oldindasiz 🏆" if a["correct"] > correct else "Do‘stingiz oldinda 🔥" if a["correct"] < correct else "Durang 🤝"
    return (f"⚔️ {friend} bellashuvingizni qabul qildi!\n\n{a['title']}\n"
            f"Siz: {a['correct']}/{a['total']}\n{friend}: {correct}/{a['total']}\n\n{end}")
