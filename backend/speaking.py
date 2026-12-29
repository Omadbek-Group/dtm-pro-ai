"""Speaking: Gapir serveri bilan bog‘lanish (chipta, savol ovozi, AI baholash) va imtihon topshiriqlari.

GAPIR_SECRET ikkala serverda bir xil bo‘lishi shart; o‘rnatilmasa Speaking bo‘limi yopiq turadi.
"""
import base64
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.request

import spets
from speaking_bank import BANK

URL = os.environ.get("GAPIR_URL", "https://gapir-production.up.railway.app").strip().rstrip("/")
SECRET = os.environ.get("GAPIR_SECRET", "").strip()
TICKET_SECONDS = 2 * 3600
DAILY_LIMIT = 3                      # bitta o‘quvchi bir kunda baholatadigan imtihonlar (AI xarajati)
MAX_EXAM_AUDIO = 13 * 1024 * 1024    # base64 da ~17,5 MB — Gapir chegarasi 19 MB
AUDIO_MIMES = ("audio/webm", "audio/mp4", "audio/ogg")
LANGS = {"en": "Ingliz tili", "de": "Nemis tili", "zh": "Xitoy tili", "tr": "Turk tili", "ar": "Arab tili"}   # gapirish imtihoni borlar
TALK = ("en", "de", "zh", "ru", "ko")   # Gapir til sifatida (A1–C2) o‘rgatadiganlar
# Jonli suhbatda til ustoziga qo‘shimcha ko‘rsatma. Ovozning o‘zi va modeli Gapir serverida
SPEAK_RULE = ("Teacher: speak the target language with clear, standard native pronunciation and natural rhythm, never with an Uzbek accent. "
              "When the student mispronounces a word, say it slowly, then at normal speed, explain the tongue and lip position in one short "
              "Uzbek sentence, and let the student repeat it before you go on.")
MAX_RAW = {"1.1": 5, "1.2": 5, "2": 5, "3": 6}


class GapirError(Exception):
    pass


def enabled() -> bool:
    return bool(SECRET)


def ticket(user_id: int, exp: int | None = None) -> str:
    """Gapir (ticket.js) shu imzoni tekshiradi."""
    body = f"{user_id}.{exp or int(time.time()) + TICKET_SECONDS}"
    return body + "." + hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()


def live_url(user_id: int, name: str, topic: str = "", notes: str = "") -> str:
    """Jonli suhbat havolasi. name — til kodi yoki fan nomi. Fan va mavzu AI ko‘rsatmasiga kiradi, shuning uchun
    imzolanadi: o‘quvchi havolani o‘zgartirib AI ni boshqa ishga ishlata olmasin (Gapir: ticket.js readCourse)."""
    t, who = ticket(user_id), course(name)
    if "lang" in who:
        notes = f"{SPEAK_RULE}\n{notes}"[:1500].strip()
    c = base64.urlsafe_b64encode(json.dumps({"subject": who.get("subject"), "topic": topic, "notes": notes},
                                            ensure_ascii=False).encode()).decode().rstrip("=")
    sig = hmac.new(SECRET.encode(), f"{t}|{c}".encode(), hashlib.sha256).hexdigest()
    return f"{URL}/?lang={who.get('lang', '')}&t={t}&c={c}&s={sig}"


def api(path: str, payload: dict, timeout: int) -> bytes:
    """Gapir serveriga so‘rov (testlarda almashtiriladi)."""
    req = urllib.request.Request(URL + path, data=json.dumps(payload).encode(), headers={
        "Content-Type": "application/json", "Authorization": "Bearer " + SECRET})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        print("Gapir xatosi:", path, e.code, e.read()[:300])
        raise GapirError("AI hozir javob bera olmadi, bir daqiqadan keyin qayta urinib ko‘ring")
    except OSError as e:   # tarmoq, timeout
        print("Gapir bilan aloqa yo‘q:", path, e)
        raise GapirError("Speaking serveri bilan aloqa yo‘q, qayta urinib ko‘ring")


def course(name: str) -> dict:
    """Gapir uchun: til kodi yoki fan nomi."""
    return {"lang": name} if name in TALK else {"subject": name}


def voice(name: str, text: str) -> bytes:
    return api("/api/tts", {**course(name), "text": text}, timeout=110)


def build_tasks(lang: str) -> list[dict]:
    """Rasmiy «Ko‘p darajali» gapirish formati: 1.1 — 3×30 s; 1.2 — 45/30/30 s; 2 va 3 — 1 daq. tayyorgarlik + 2 daq."""
    b = BANK[lang]
    p12 = spets.fresh(b["1.2"], 1, lambda x: x["questions"][0])[0]
    p2 = spets.fresh(b["2"], 1, lambda x: "\n".join(x["questions"]))[0]
    p3 = spets.fresh(b["3"], 1, lambda x: x["topic"])[0]
    tasks = [{"part": "1.1", "prep": 0, "secs": 30, "say": q} for q in spets.fresh(b["1.1"], 3)]
    tasks += [{"part": "1.2", "prep": 0, "secs": s, "say": q, "pictures": p12["pictures"]}
              for q, s in zip(p12["questions"], (45, 30, 30))]
    tasks.append({"part": "2", "prep": 60, "secs": 120, "say": "\n".join(p2["questions"]), "pictures": [p2["picture"]]})
    tasks.append({"part": "3", "prep": 60, "secs": 120, "say": p3["topic"], "for": p3["for"], "against": p3["against"]})
    return tasks


def question_text(t: dict) -> str:
    """Baholovchi AI uchun topshiriqning to‘liq matni."""
    out = f"{t['card']}\nExaminer: {t['say']}" if t.get("card") else t["say"]
    if t.get("pictures"):
        out += "\nPictures: " + " | ".join(p["about"] for p in t["pictures"])
    if t.get("for"):
        out += "\nFOR: " + "; ".join(t["for"]) + "\nAGAINST: " + "; ".join(t["against"])
    return out


def score(lang: str, tasks: list[dict], answers: list[dict], exam: dict | None = None) -> dict:
    """AI bahosi; percent — yig‘ilgan ballning eng yuqori ballga nisbati. exam — daraja.ai_exam (bo‘lmasa Multilevel, 21 ball)."""
    top = {p["part"]: p["max"] for p in exam["parts"]} if exam else MAX_RAW
    items = [{"part": t["part"], "question": question_text(t), "mime": a["mime"], "audio": a["data"] or None}
             if "data" in a else {"part": t["part"], "question": t["prompt"], "audio": None, "text": a["text"]}
             for t, a in zip(tasks, answers)]
    try:
        r = json.loads(api("/api/score", {"lang": lang, "items": items, **({"exam": exam} if exam else {})}, timeout=170))
        parts = [{"part": p["part"], "max": top[p["part"]], "comment": str(p["comment"]),
                  "score": min(top[p["part"]], max(0, float(p["score"])))} for p in r["parts"]]
        if {p["part"] for p in parts} != set(top) or len(parts) != len(top):
            raise ValueError("qismlar to‘liq emas")
        result = {"parts": parts, "answers": [str(x) for x in r["answers"]], "tips": [str(x) for x in r["tips"]],
                  "mistakes": [{k: str(m[k]) for k in ("said", "correct", "why")} for m in r["mistakes"]]}
    except (ValueError, KeyError, TypeError) as e:
        print("Gapir javobi noto‘g‘ri:", repr(e))
        raise GapirError("AI bahosini o‘qib bo‘lmadi, qayta urinib ko‘ring")
    # shortcut: chiziqli o‘tkazish, rasmiy xom ball → 75 jadvali topilsa almashtirilsin
    result["percent"] = round(sum(p["score"] for p in parts) / sum(top.values()) * 100, 2)
    return result
