"""Botdagi quiz: saytning savollar bazasidan 10 ta savol Telegram’ning o‘z viktorinasi bo‘lib birma-bir keladi.

Natija oddiy urinish (attempts, kind='quiz') bo‘lib saqlanadi: saytdagi «Natijalarim», xatolar tahlili va bellashuv o‘zi ishlaydi.
Guruhda savolga hamma birga javob beradi, keyingi savol vaqt tugagach keladi, oxirida reyting chiqadi.
"""
import json

import alifbo
import bank_it
import bank_olimp
import exams
import importer

SCHEMA = """
CREATE TABLE IF NOT EXISTS bot_quiz(
    attempt_id INTEGER PRIMARY KEY REFERENCES attempts(id) ON DELETE CASCADE,
    chat INTEGER NOT NULL, poll_id TEXT DEFAULT '', n INTEGER DEFAULT 0, misses INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_bot_quiz_poll ON bot_quiz(poll_id);
CREATE TABLE IF NOT EXISTS group_quiz(
    id INTEGER PRIMARY KEY, chat INTEGER NOT NULL, starter INTEGER, subject TEXT NOT NULL, blocks TEXT NOT NULL, variant TEXT NOT NULL,
    poll_id TEXT DEFAULT '', n INTEGER DEFAULT 0, misses INTEGER DEFAULT 0, asked_at REAL, created_at TEXT, done INTEGER DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS idx_group_quiz_open ON group_quiz(chat) WHERE done=0;
CREATE TABLE IF NOT EXISTS group_votes(
    quiz_id INTEGER NOT NULL REFERENCES group_quiz(id) ON DELETE CASCADE, qid INTEGER NOT NULL, tg_id INTEGER NOT NULL,
    name TEXT, option TEXT, ok INTEGER, secs REAL, PRIMARY KEY(quiz_id, qid, tg_id));
"""
COUNT = 10
SECONDS = 60          # bitta savolga: hisob-kitobli fanlarda ham o‘qib, yechib ulgursin
MINUTES = 120         # tashlab ketilgan quiz shuncha vaqtdan keyin yakunlanadi
PAUSE_AFTER = 2       # ketma-ket shuncha savol javobsiz qolsa, bot kutib turadi (guruhda tugatadi)
OLIMP = "Olimpiada: "      # menyuda alohida qator: maktab fanidan olimpiada savollari
MAKTAB = "Maktabga tayyorlov: "      # Prezident va al-Xorazmiy maktabiga kiradiganlarga
DASTUR = "Dasturlash: "      # til nomi savolning mavzusi: «Dasturlash: Python»
LANGS = "Dasturlash tillari"      # menyuda bitta tugma, ichida hamma til
PREFIX = {"olimp": OLIMP, "maktab": MAKTAB}      # savol havzasi -> menyudagi nomi
OLIMP_SECONDS = 120
HARD = ("Matematika", "Fizika", "Kimyo", *bank_olimp.GENERAL)
GROUP_SECONDS = 30    # guruhda hamma vaqt tugashini kutadi, shuning uchun hisob-kitobsiz fanlarda qisqaroq


def fits(prompt: str, options: list[str]) -> bool:
    """Telegram chegarasi: savol 300, variant 100 belgi (savol raqami uchun 10 belgi qoldiriladi). Rasm va indeksli savol o‘tmaydi."""
    return (len(prompt) <= 290 and 2 <= len(options) <= 10 and all(0 < len(o) <= 100 for o in options)
            and not any(mark in text for text in (prompt, *options) for mark in ("[[", "^{", "_{")))


def base(subject: str) -> str:
    """Menyudagi nomdan fanning o‘zi: «Olimpiada: Kimyo» -> «Kimyo»."""
    return bank_it.SUBJECT if subject.startswith(DASTUR) else subject.removeprefix(OLIMP).removeprefix(MAKTAB)


def pool(c) -> dict[str, list[int]]:
    """Quiz tuzsa bo‘ladigan fanlar va savollari. exams.center_scope ichida chaqiriladi: begona markaz savoli chiqmasin."""
    out: dict[str, list[int]] = {}
    for r in c.execute("SELECT id, subject, topic, prompt, options, pool FROM questions WHERE passage_id IS NULL AND IFNULL(qtype,'mcq')='mcq' "
                       f"AND ({exams.pool_sql(None)} OR pool IN ('olimp','maktab','dastur','prava')) AND {exams.center_sql()} AND {exams.open_sql()}"):
        if fits(r["prompt"], json.loads(r["options"])):
            name = DASTUR + r["topic"] if r["pool"] == "dastur" else PREFIX.get(r["pool"], "") + r["subject"]
            out.setdefault(name, []).append(r["id"])
    return {s: out[s] for s in sorted(out, key=lambda s: (s != base(s), s)) if len(out[s]) >= COUNT}


def menu(subjects: list[str], langs: bool = False) -> dict:
    """Fanlar tugmalari; langs — dasturlash tillari ro‘yxati, asosiy menyuda ular bitta tugma."""
    keys = [{"text": s.removeprefix(DASTUR), "callback_data": "/quiz " + s} for s in subjects
            if s.startswith(DASTUR) == langs and len(("/quiz " + s).encode()) <= 64]
    if not langs and any(s.startswith(DASTUR) for s in subjects):
        keys.append({"text": "💻 " + LANGS, "callback_data": "/quiz " + LANGS})
    return {"inline_keyboard": [keys[i:i + 2] for i in range(0, len(keys), 2)]}


def resume(subject: str) -> dict:
    return {"inline_keyboard": [[{"text": "▶️ Davom etish", "callback_data": "/quiz " + subject}]]}


def seconds(subject: str) -> int:
    return OLIMP_SECONDS if subject.startswith(OLIMP) else SECONDS


def group_seconds(subject: str) -> int:
    return seconds(subject) if base(subject) in HARD or subject.startswith(OLIMP) else GROUP_SECONDS


def board(c, quiz_id: int) -> list:
    """Guruh reytingi: ko‘p topgan, teng bo‘lsa tezroq javob bergan yuqorida."""
    return c.execute("SELECT tg_id, MAX(name) AS name, SUM(ok) AS ok, SUM(secs) AS secs FROM group_votes WHERE quiz_id=? "
                     "GROUP BY tg_id ORDER BY ok DESC, secs, tg_id", (quiz_id,)).fetchall()


def board_text(rows, subject: str, total: int) -> str:
    if not rows:
        return f"🏁 {subject}: hech kim javob bermadi, quiz to‘xtatildi."
    lines = [f"{'🥇🥈🥉'[i] if i < 3 else f'{i + 1}.'} {r['name']}: {r['ok']}/{total} ({round(r['secs'])} soniya)" for i, r in enumerate(rows[:30])]
    return f"🏁 {subject} quizi tugadi! Qatnashdi: {len(rows)} kishi\n\n" + "\n".join(lines) + ("\n…" if len(rows) > 30 else "")


def poll(q: dict, no: int, total: int, subject: str, seconds: int = SECONDS) -> dict:
    """sendPoll maydonlari. q — main.load_questions bergan savol: variantlar aralashgan, javob shunga mos harf."""
    say = alifbo.to_new if alifbo.convertible(base(subject), " ".join([q["prompt"], *q["options"]])) else str
    return {"question": f"{no}/{total}. {say(q['prompt'])}", "options": [{"text": say(o)} for o in q["options"]], "type": "quiz",
            "correct_option_ids": [ord(q["answer"]) - 65], "is_anonymous": False, "open_period": seconds}


def code_poll(q: dict, no: int, total: int, seconds: int, reveal: bool) -> tuple[str, list[str], dict]:
    """Ustoz testining savoli: (oldindan yuboriladigan matn, rasmlar, sendPoll maydonlari). So‘rovnomaga sig‘magan savolning
    matni alohida xabar bo‘ladi, so‘rovnomada faqat harflar qoladi. reveal=False — to‘g‘ri javob ko‘rsatilmaydi: kalit tarqalmasin."""
    prompt, options, before, images = q["prompt"], q["options"], "", []
    if not fits(prompt, options) or len({o.lower() for o in options}) < len(options):
        images = importer.IMG_RE.findall("\n".join([prompt, *options]))
        clean = lambda s: importer.IMG_RE.sub("🖼", s)      # noqa: E731
        before = f"{no}/{total}. {clean(prompt)}\n\n" + "\n".join(f"{chr(65 + i)}) {clean(o)}" for i, o in enumerate(options))
        prompt, options = "Savol yuqorida. Javobni tanlang", [chr(65 + i) for i in range(len(options))]
    return before, images, {"question": f"{no}/{total}. {prompt}", "options": [{"text": o} for o in options], "is_anonymous": False,
                            "open_period": seconds, **({"type": "quiz", "correct_option_ids": [ord(q["answer"]) - 65]} if reveal else {"type": "regular"})}
