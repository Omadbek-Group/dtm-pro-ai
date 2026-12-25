"""Botdagi quiz: saytning savollar bazasidan 10 ta savol Telegram’ning o‘z viktorinasi bo‘lib birma-bir keladi.

Natija oddiy urinish (attempts, kind='quiz') bo‘lib saqlanadi: saytdagi «Natijalarim», xatolar tahlili va bellashuv o‘zi ishlaydi.
"""
import json

import exams

SCHEMA = """
CREATE TABLE IF NOT EXISTS bot_quiz(
    attempt_id INTEGER PRIMARY KEY REFERENCES attempts(id) ON DELETE CASCADE,
    chat INTEGER NOT NULL, poll_id TEXT DEFAULT '', n INTEGER DEFAULT 0, misses INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_bot_quiz_poll ON bot_quiz(poll_id);
"""
COUNT = 10
SECONDS = 60          # bitta savolga: hisob-kitobli fanlarda ham o‘qib, yechib ulgursin
MINUTES = 120         # tashlab ketilgan quiz shuncha vaqtdan keyin yakunlanadi
PAUSE_AFTER = 2       # ketma-ket shuncha savol javobsiz qolsa, bot kutib turadi


def fits(prompt: str, options: list[str]) -> bool:
    """Telegram chegarasi: savol 300, variant 100 belgi (savol raqami uchun 10 belgi qoldiriladi). Rasm va indeksli savol o‘tmaydi."""
    return (len(prompt) <= 290 and 2 <= len(options) <= 10 and all(0 < len(o) <= 100 for o in options)
            and not any(mark in text for text in (prompt, *options) for mark in ("[[img:", "^{", "_{")))


def pool(c) -> dict[str, list[int]]:
    """Quiz tuzsa bo‘ladigan fanlar va savollari. exams.center_scope ichida chaqiriladi: begona markaz savoli chiqmasin."""
    out: dict[str, list[int]] = {}
    for r in c.execute("SELECT id, subject, prompt, options FROM questions WHERE passage_id IS NULL AND IFNULL(qtype,'mcq')='mcq' "
                       f"AND {exams.pool_sql(None)} AND {exams.center_sql()} AND {exams.open_sql()}"):
        if fits(r["prompt"], json.loads(r["options"])):
            out.setdefault(r["subject"], []).append(r["id"])
    return {s: ids for s, ids in sorted(out.items()) if len(ids) >= COUNT}


def menu(subjects: list[str]) -> dict:
    keys = [{"text": s, "callback_data": "/quiz " + s} for s in subjects if len(("/quiz " + s).encode()) <= 64]
    return {"inline_keyboard": [keys[i:i + 2] for i in range(0, len(keys), 2)]}


def resume(subject: str) -> dict:
    return {"inline_keyboard": [[{"text": "▶️ Davom etish", "callback_data": "/quiz " + subject}]]}


def poll(q: dict, no: int, total: int) -> dict:
    """sendPoll maydonlari. q — main.load_questions bergan savol: variantlar aralashgan, javob shunga mos harf."""
    return {"question": f"{no}/{total}. {q['prompt']}", "options": [{"text": o} for o in q["options"]], "type": "quiz",
            "correct_option_ids": [ord(q["answer"]) - 65], "is_anonymous": False, "open_period": SECONDS}
