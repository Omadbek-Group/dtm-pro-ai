"""AI ustoz: doska darslari. Matnlar lessons/<til>-<nn>.json da turadi (qo‘lda tuzatsa bo‘ladi)."""
import hashlib
import hmac
import json
import os
import re

import speaking

PASS_PERCENT = 70      # keyingi dars shundan keyin ochiladi
DAILY_ASKS = 20        # bitta o‘quvchining bir kunlik savollari (AI xarajati)
MAX_QUESTION_AUDIO = 3_000_000   # base64, taxminan 1 daqiqalik savol
_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lessons")


def _load() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {lang: [] for lang in speaking.LANGS}
    for name in sorted(os.listdir(_DIR)):
        m = re.fullmatch(r"([a-z]{2})-(\d{2})\.json", name)
        if m and m[1] in out:
            with open(os.path.join(_DIR, name), encoding="utf-8") as f:
                out[m[1]].append(json.load(f))
    return out


COURSES = _load()


def get(lang: str, n: int) -> dict | None:
    course = COURSES.get(lang, [])
    return course[n - 1] if 1 <= n <= len(course) else None


def path(lang: str, done: dict[int, float]) -> list[dict]:
    """Darslar yo‘li: oldingisi topshirilsa, keyingisi ochiladi."""
    return [{"n": n, "unit": x["unit"], "level": x["level"], "title": x["title"], "goal": x["goal"],
             "percent": done.get(n), "open": n == 1 or done.get(n - 1, 0) >= PASS_PERCENT or n in done}
            for n, x in enumerate(COURSES[lang], 1)]


def public(lesson: dict) -> dict:
    """O‘quvchiga: test javoblarisiz."""
    return {**{k: lesson[k] for k in ("level", "unit", "title", "goal", "steps", "words")},
            "quiz": [{"q": q["q"], "options": q["options"]} for q in lesson["quiz"]]}


def grade(lesson: dict, answers: list[int]) -> dict:
    items = [{"ok": a == q["answer"], "correct": q["answer"], "why": q["why"]} for q, a in zip(lesson["quiz"], answers)]
    percent = round(sum(i["ok"] for i in items) / len(items) * 100)
    return {"percent": percent, "passed": percent >= PASS_PERCENT, "items": items}


def sign(lang: str, text: str) -> str:
    """AI javobini ovozga aylantirish so‘rovi: faqat shu server bergan matn o‘qiladi."""
    return hmac.new(speaking.SECRET.encode(), f"say:{lang}:{text}".encode(), hashlib.sha256).hexdigest()


def signed(lang: str, text: str, sig: str) -> bool:
    return hmac.compare_digest(sign(lang, text).encode(), sig.encode())


def ask(lang: str, lesson: dict, step: int, text: str, mime: str, audio: str) -> dict:
    board = "\n".join(f"- {b['text']} {b['uz']}".strip() for s in lesson["steps"][:step + 1] for b in s["board"])
    body = {"lang": lang, "title": lesson["title"], "level": lesson["level"], "board": board[-6000:],
            **({"mime": mime, "audio": audio} if audio else {"text": text})}
    try:
        r = json.loads(speaking.api("/api/ask", body, timeout=65))
        return {"question": str(r["question"]) or text, "say": str(r["say"]), "sig": sign(lang, str(r["say"])),
                "board": [{k: str(b[k]) for k in ("kind", "text", "uz")} for b in r["board"]]}
    except (ValueError, KeyError, TypeError) as e:
        print("Ustoz javobi noto‘g‘ri:", repr(e))
        raise speaking.GapirError("Ustoz javobini o‘qib bo‘lmadi, qayta so‘rab ko‘ring")
