"""AI ustoz: doska darslari. Har bir fan uchun tayyor boshlang‘ich darslar lessons/<kod>-<nn>.json da (qo‘lda tuzatsa bo‘ladi);
qolgan istalgan mavzuni AI bir marta tayyorlaydi va u bazada (topic_lessons) saqlanadi.
"""
import hashlib
import hmac
import json
import os
import re

import exams
import speaking

PASS_PERCENT = 70      # keyingi dars shundan keyin ochiladi
DAILY_ASKS = 20        # bitta o‘quvchining bir kunlik savollari (AI xarajati)
DAILY_TOPICS = 5       # bitta o‘quvchi bir kunda yangi tayyorlatadigan mavzular (AI xarajati)
MAX_QUESTION_AUDIO = 3_000_000   # base64, taxminan 1 daqiqalik savol
CODES = {"Ingliz tili": "en", "Nemis tili": "de", "Xitoy tili": "zh", "Biologiya": "bio", "Kimyo": "kim", "Fizika": "fiz",
         "Matematika": "mat", "Tarix": "tar", "Ona tili": "ona", "Rus tili": "ru", "Koreys tili": "ko", "Arab tili": "ar", "Turk tili": "tr", "Geografiya": "geo", "Huquqshunoslik": "huq",
         "IT va dasturlash": "das"}
SUBJECTS = {code: name for name, code in CODES.items()}
_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lessons")


def _load() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {code: [] for code in SUBJECTS}
    for name in sorted(os.listdir(_DIR)):
        m = re.fullmatch(r"([a-z]{2,3})-(\d{2})\.json", name)
        if m and m[1] in out:
            with open(os.path.join(_DIR, name), encoding="utf-8") as f:
                out[m[1]].append({**json.load(f), "subject": SUBJECTS[m[1]]})
    return out


COURSES = _load()


def get(code: str, n: int) -> dict | None:
    course = COURSES.get(code, [])
    return course[n - 1] if 1 <= n <= len(course) else None


def path(code: str, done: dict[int, float]) -> list[dict]:
    """Darslar yo‘li: oldingisi topshirilsa, keyingisi ochiladi. Maqsadga oid darslar (purpose) yo‘ldan tashqarida, doim ochiq."""
    return [{"n": n, "unit": x["unit"], "title": x["title"], "goal": x["goal"], "level": x["level"],
             "purpose": x.get("purpose", ""), "percent": done.get(n), "open": n == 1 or bool(x.get("purpose")) or done.get(n - 1, 0) >= PASS_PERCENT or n in done}
            for n, x in enumerate(COURSES.get(code, []), 1)]


def public(lesson: dict) -> dict:
    """O‘quvchiga: test javoblarisiz."""
    return {**{k: lesson[k] for k in ("subject", "title", "goal", "steps", "words")},
            "quiz": [{"q": q["q"], "options": q["options"]} for q in lesson["quiz"]]}


def grade(lesson: dict, answers: list[int]) -> dict:
    items = [{"ok": a == q["answer"], "correct": q["answer"], "why": q["why"]} for q, a in zip(lesson["quiz"], answers)]
    percent = round(sum(i["ok"] for i in items) / len(items) * 100)
    return {"percent": percent, "passed": percent >= PASS_PERCENT, "items": items}


def course(subject: str) -> str:
    """Gapirga beriladigan nom: til kursida til kodi, boshqa fanda fan nomi."""
    code = CODES.get(subject)
    return code if code in speaking.TALK else exams.label(subject)


def sign(subject: str, text: str) -> str:
    """AI javobini ovozga aylantirish so‘rovi: faqat shu server bergan matn o‘qiladi."""
    return hmac.new(speaking.SECRET.encode(), f"say:{subject}:{text}".encode(), hashlib.sha256).hexdigest()


def signed(subject: str, text: str, sig: str) -> bool:
    return hmac.compare_digest(sign(subject, text).encode(), sig.encode())


def _board(rows: list) -> list[dict]:
    return [{k: str(b[k]) for k in ("kind", "text", "uz")} for b in rows]


def _read(raw: bytes, build):
    """AI javobi — tashqi ma’lumot: shakli buzuq bo‘lsa o‘quvchiga ham, bazaga ham o‘tmaydi."""
    try:
        return build(json.loads(raw))
    except (ValueError, KeyError, TypeError) as e:
        print("Ustoz javobi noto‘g‘ri:", repr(e))
        raise speaking.GapirError("Ustoz javobini o‘qib bo‘lmadi, qayta urinib ko‘ring")


def notes(lesson: dict, steps: int | None = None) -> str:
    """Doskaga yozilganlar, matn ko‘rinishida."""
    return "\n".join(f"- {b['text']} {b['uz']}".strip() for s in lesson["steps"][:steps] for b in s["board"])


def ask_key(lesson: dict, step: int, text: str) -> str:
    """Bir xil savolning kaliti. Katta-kichik harf farqi saqlanadi (CO va Co), faqat birinchi harf va oxiridagi belgi e’tiborsiz."""
    q = " ".join(re.sub(r"[‘’ʻʼ`]", "'", text).split()).rstrip("?. ")
    q = q[:1].lower() + q[1:]
    parts = [lesson["subject"], lesson["title"], lesson.get("level") or "", notes(lesson, step + 1), q]
    return "ask:" + hashlib.sha1(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def ask(lesson: dict, step: int, text: str, mime: str, audio: str) -> dict:
    board = notes(lesson, step + 1)
    body = {**speaking.course(course(lesson["subject"])), "title": lesson["title"], "level": lesson.get("level") or "DTM", "board": board[-6000:],
            **({"mime": mime, "audio": audio} if audio else {"text": text})}
    return _read(speaking.api("/api/ask", body, timeout=65), lambda r: {
        "question": str(r["question"]) or text, "say": str(r["say"]), "sig": sign(lesson["subject"], str(r["say"])),
        "board": _board(r["board"])})


def review(subject: str, title: str, level: str, board: str, work: str) -> dict:
    """O‘quvchining yozma ishini tekshirish. Ish doska matniga qo‘shiladi: Gapir savol maydoni 500 belgi bilan cheklangan."""
    text = ("Men yozma javob berdim, u doskaning oxirida «O‘quvchi yozgani» degan joyda. Ustoz sifatida tekshiring: nimasi to‘g‘ri, "
            "birinchi xato qayerda va uni qanday tuzataman. Xato bo‘lmasa, shuni ayting.")
    body = {**speaking.course(course(subject)), "title": title, "level": level, "board": f"{board[-2800:]}\n\nO‘quvchi yozgani:\n{work}", "text": text}
    return _read(speaking.api("/api/ask", body, timeout=65), lambda r: {
        "say": str(r["say"]), "sig": sign(subject, str(r["say"])), "board": _board(r["board"])})


def topic_key(topic: str) -> str:
    topic = topic.lower().replace("++", " plus plus").replace("#", " sharp ")      # C, C++ va C# bitta darsga tushib qolmasin
    return re.sub(r"[\W_]+", " ", re.sub(r"[‘’ʻʼ'`]", "", topic)).strip()


def make(subject: str, topic: str, samples: list[str], level: str = "") -> dict | None:
    """Istalgan mavzuga yangi doska darsi (level — til darajasi, bo‘sh bo‘lsa DTM). None — mavzu bu fanga tegishli emas."""
    def build(r: dict) -> dict | None:
        if not r["fits"]:
            return None
        steps = [{"say": str(s["say"])[:1000], "board": _board(s["board"])} for s in r["steps"]]
        words = [{k: str(w[k]) for k in ("word", "read", "uz")} for w in r["words"]]
        quiz = [{"q": str(q["q"]), "options": [str(o) for o in q["options"]], "answer": int(q["answer"]), "why": str(q["why"])}
                for q in r["quiz"]]
        if not (steps and words and quiz and all(s["board"] for s in steps)
                and all(0 <= q["answer"] < len(q["options"]) for q in quiz)):
            raise ValueError("dars to‘liq emas")
        return {"title": topic, "level": level, "goal": str(r["goal"]), "steps": steps, "words": words, "quiz": quiz}
    # shortcut: Gapir arab va turk tilini til kursi sifatida bilmaydi, daraja mavzu nomida ketadi; bilsa speaking.TALK ga qo‘shiladi
    as_lang = course(subject) in speaking.TALK
    body = {**speaking.course(course(subject)), "title": topic if as_lang or not level else f"{topic} ({level} daraja)",
            "samples": [x[:1000] for x in samples], **({"level": level} if level and as_lang else {})}
    return _read(speaking.api("/api/lesson", body, timeout=170), build)
