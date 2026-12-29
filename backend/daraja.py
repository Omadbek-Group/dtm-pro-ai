"""Darajali til sertifikatlari: nemis tilida Goethe-Zertifikat, xitoy tilida HSK, koreys tilida TOPIK (ichki nomi "daraja").

Har daraja alohida imtihon: o‘quvchi darajani o‘zi tanlaydi, bo‘limlarni birga yoki bittalab topshiradi. Tuzilish, vaqt va ballar
rasmiy hujjatlardan, savollar o‘zimizniki (sert/<til>_<daraja>.txt, yozilishi sertifikat.load izohida).
"""
import os

import sertifikat
import spets

SOURCE = "DTM PRO: darajali til sertifikati"
MODULES = ("listening", "reading", "writing", "speaking")
SECTION = dict(zip("LRWS", MODULES))

# bo‘lim: (daqiqa, eng yuqori ball, qismlar[, talaffuz balli])
#   tinglash va o‘qish: (qism, savollar soni[, necha marta eshittiriladi])
#   yozish: (qism, savollar soni) — javobi tekshiriladigan savollar, yoki (qism, xom ball, daqiqa, kamida so‘z, mezon) — matn
#   gapirish: (qism, xom ball, tayyorgarlik soniyasi, har javobga soniyalar, mezon[, savol matni ko‘rsatilmaydi])
GOETHE = {
    "A1": {
        "listening": (20, 25, [("L1", 6, 2), ("L2", 4, 1), ("L3", 5, 2)]),
        "reading": (25, 25, [("R1", 5), ("R2", 5), ("R3", 5)]),
        "writing": (20, 25, [("W1", 5), ("W2", 10, 12, 30, "short message of about 30 words, three content points (3 points each) and 1 point for greeting/closing; simple A1 language is enough, communication counts more than accuracy")]),
        "speaking": (15, 25, [
            ("S1", 3, 20, (45, 20, 20), "introduce yourself with the given keywords, then spell a word and say a number"),
            ("S2", 6, 10, (15, 20, 15, 20), "ask a question about the word on the card and answer the examiner's question, everyday A1 topics"),
            ("S3", 6, 10, (15, 15, 15, 15), "make a polite request for the thing on the card and react to a request")]),
    },
    "A2": {
        "listening": (30, 25, [("L1", 5, 2), ("L2", 5, 1), ("L3", 5, 1), ("L4", 5, 2)]),
        "reading": (30, 25, [("R1", 5), ("R2", 5), ("R3", 5), ("R4", 5)]),
        "writing": (30, 25, [("W1", 10, 12, 20, "informal text message, 20-30 words, three content points; task fulfilment 5, language 5"),
                             ("W2", 10, 18, 30, "semi-formal e-mail, 30-40 words, three content points, greeting and closing; task fulfilment 5, language 5")]),
        "speaking": (15, 25, [
            ("S1", 4, 10, (15, 20, 15, 20), "ask and answer simple questions about the person with keyword cards"),
            ("S2", 8, 60, (90, 30, 30), "talk about one's life with four guiding points, then answer two follow-up questions"),
            ("S3", 8, 30, (30, 30, 30, 30), "plan something together with a partner: suggest, accept or refuse times, agree")], 5),
    },
    "B1": {
        "each": True,
        "listening": (40, 100, [("L1", 10, 2), ("L2", 5, 1), ("L3", 7, 1), ("L4", 8, 2)]),
        "reading": (65, 100, [("R1", 6), ("R2", 6), ("R3", 7), ("R4", 7), ("R5", 4)]),
        "writing": (60, 100, [
            ("W1", 40, 20, 80, "informal e-mail to a friend, about 80 words, all three bullet points; fulfilment 10, coherence 10, vocabulary 10, structures 10"),
            ("W2", 40, 25, 80, "opinion post in an online guest book, about 80 words, neutral register; fulfilment 10, coherence 10, vocabulary 10, structures 10"),
            ("W3", 20, 15, 40, "short formal e-mail (Sie), about 40 words, apologise and give a reason; fulfilment 4, coherence 4, vocabulary 6, structures 6")]),
        "speaking": (15, 100, [
            ("S1", 28, 60, (40, 40, 40, 40), "plan something together with a partner: suggest, react, decide; fulfilment 8, interaction 4, vocabulary 8, structures 8"),
            ("S2", 40, 180, (180,), "present a topic with five slides: introduction, own experience, situation at home, pros and cons with opinion, closing; fulfilment 12, coherence 4, vocabulary 12, structures 12"),
            ("S3", 16, 0, (45, 45), "answer feedback and questions about the presentation")], 16),
    },
    "B2": {
        "each": True,
        "listening": (40, 100, [("L1", 10, 1), ("L2", 6, 2), ("L3", 6, 1), ("L4", 8, 2)]),
        "reading": (65, 100, [("R1", 9), ("R2", 6), ("R3", 6), ("R4", 6), ("R5", 3)]),
        "writing": (75, 100, [
            ("W1", 60, 50, 150, "forum post on a current social topic, about 150 words, all four bullet points, introduction and conclusion; fulfilment 14, coherence 14, vocabulary 16, structures 16"),
            ("W2", 40, 25, 100, "formal message (Sie) at work, about 100 words, four content points in a sensible order; fulfilment 10, coherence 10, vocabulary 10, structures 10")]),
        "speaking": (15, 100, [
            ("S1", 44, 180, (240, 45, 45), "short structured talk with three points, then answers to two questions; fulfilment 8, coherence 8, vocabulary 8, structures 8, questions 12"),
            ("S2", 40, 30, (60, 60, 60, 60), "debate on a controversial question: exchange views, react to the partner's arguments, sum up; fulfilment 10, interaction 10, vocabulary 10, structures 10")], 16),
    },
    "C1": {
        "each": True,
        "listening": (40, 100, [("L1", 6, 1), ("L2", 9, 2), ("L3", 8, 1), ("L4", 7, 2)]),
        "reading": (65, 100, [("R1", 8), ("R2", 7), ("R3", 8), ("R4", 7)]),
        "writing": (75, 100, [
            ("W1", 60, 50, 230, "contribution to a serious online forum, about 230 words, neutral register, all four bullet points; fulfilment 14, coherence 14, vocabulary 16, structures 16"),
            ("W2", 40, 25, 120, "formal message (Sie) about a problem at work or study, about 120 words, four bullet points; fulfilment 10, coherence 10, vocabulary 10, structures 10")]),
        "speaking": (20, 100, [
            ("S1", 52, 300, (300, 60, 60), "structured talk of about five minutes on a controversial question, all four points, then answers to two questions; fulfilment 10, coherence 10, vocabulary 10, structures 10, questions 12"),
            ("S2", 32, 60, (60, 60, 60, 60), "discussion with a colleague: comment, justify, compare with the home country, agree; fulfilment 8, interaction 4, vocabulary 10, structures 10")], 16),
    },
}
# HSK 3.0 (2026-yil dekabridan). Uzun qism bir nechta mustaqil matnga bo‘linadi (R2a, R2b …). Matn va gapirish qismlari orasidagi ball
# taqsimoti rasman e’lon qilinmagan, shu yerdagisi taxminiy. Tinglash vaqtiga javobni ko‘chirish daqiqalari qo‘shilgan.
_KOUYU = "retell the story you heard with all key points in order"
HSK: dict = {
    "1": {
        "listening": (15, 100, [("L1", 5, 2), ("L2", 5, 2), ("L3", 5, 2), ("L4", 5, 2)]),
        "reading": (20, 100, [("R1", 5), ("R2", 5), ("R3", 5), ("R4", 5)]),
    },
    "2": {
        "listening": (20, 100, [("L1", 5, 2), ("L2a", 5, 2), ("L2b", 5, 2), ("L3", 10, 2)]),
        "reading": (25, 100, [("R1", 5), ("R2", 5), ("R3a", 5), ("R3b", 5), ("R4", 5)]),
        "writing": (10, 100, [("W1", 5), ("W2", 5)]),
    },
    "3": {
        "listening": (28, 100, [("L1a", 5, 2), ("L1b", 5, 2), ("L2", 10, 2), ("L3", 10, 2)]),
        "reading": (30, 100, [("R1a", 5), ("R1b", 5), ("R2a", 5), ("R2b", 5), ("R3a", 6), ("R3b", 2), ("R3c", 2)]),
        "writing": (20, 100, [("W1", 5), ("W2", 10, 12, 40, "five sentences, one for each picture, each using the given word; 2 points per sentence: fits the picture, correct grammar and characters")]),
        "speaking": (15, 100, [
            ("S1", 40, 0, (10,) * 8, "repeat each sentence exactly as heard, complete and with correct tones", True),
            ("S2", 24, 10, (15,) * 5, "describe each picture in one or two sentences"),
            ("S3a", 18, 180, (90,), "talk about the question for up to 1.5 minutes, simple connected sentences"),
            ("S3b", 18, 180, (90,), "talk about the question for up to 1.5 minutes, simple connected sentences")]),
    },
    "4": {
        "listening": (25, 100, [("L1", 14, 1), ("L2", 18, 1)]),
        "reading": (30, 100, [("R1a", 5), ("R1b", 5), ("R2a", 8), ("R2b", 2), ("R2c", 2), ("R2d", 3), ("R3a", 3), ("R3b", 4)]),
        "writing": (25, 100, [
            ("W1", 40, 10, 50, "five sentences, one for each picture, each using the given word; 8 points per sentence: fits the picture, correct grammar and characters"),
            ("W2", 60, 15, 80, "short text of at least 80 characters on the topic: content 20, coherence 20, vocabulary and grammar 20")]),
        "speaking": (20, 100, [
            ("S1", 30, 0, (40, 40), _KOUYU, True),
            ("S2", 30, 180, (120,), "tell a connected story from the three pictures"),
            ("S3a", 20, 210, (120,), "answer the question with reasons and examples"),
            ("S3b", 20, 210, (120,), "answer the question with reasons and examples")]),
    },
    "5": {
        "listening": (30, 100, [("L1", 19, 1), ("L2", 16, 1)]),
        "reading": (35, 100, [("R1a", 3), ("R1b", 3), ("R1c", 4), ("R2a", 5), ("R2b", 5), ("R3a", 3), ("R3b", 4), ("R3c", 4), ("R3d", 4)]),
        "writing": (40, 100, [
            ("W1", 40, 15, 100, "story of at least 100 characters that follows the four pictures: content 14, coherence 13, language 13"),
            ("W2", 60, 25, 200, "essay of at least 200 characters on the topic: content 20, structure and coherence 20, language 20")]),
        "speaking": (23, 100, [
            ("S1", 30, 0, (90, 90), _KOUYU, True),
            ("S2", 30, 180, (120,), "tell a detailed, connected story from the pictures"),
            ("S3a", 20, 210, (150,), "give an opinion with arguments and examples"),
            ("S3b", 20, 210, (150,), "give an opinion with arguments and examples")]),
    },
    "6": {
        "listening": (35, 100, [("L1", 8, 1), ("L2", 20, 1), ("L3", 12, 1)]),
        "reading": (40, 100, [("R1a", 5), ("R1b", 5), ("R2a", 5), ("R2b", 5), ("R3a", 4), ("R3b", 4), ("R3c", 4), ("R3d", 4), ("R3e", 4)]),
        "writing": (45, 100, [
            ("W1", 40, 15, 150, "practical text (notice, letter, announcement) of at least 150 characters with every required point: content 14, format and register 13, language 13"),
            ("W2", 60, 30, 300, "argumentative essay of at least 300 characters: position and arguments 20, structure and coherence 20, language 20")]),
        "speaking": (23, 100, [
            ("S1", 30, 0, (90, 90), _KOUYU, True),
            ("S2", 30, 180, (120,), "tell a detailed, connected story from the four pictures"),
            ("S3a", 20, 210, (150,), "give a well-argued opinion"),
            ("S3b", 20, 210, (150,), "give a well-argued opinion")]),
    },
}

# TOPIK (qog‘ozdagi imtihon, PBT). Ikki imtihon bor, bosqich (1–6) esa yig‘ilgan ballga qarab beriladi: BOSQICH. Gapirish alohida imtihon, bu yerda yo‘q.
# TOPIK II tinglashida 1–20 bir marta, 21–50 ikki marta eshittiriladi. Qism nomidagi harf (L8a, L8b …) — ikkitadan savoli bor alohida matnlar.
def _bolib(part: str, sizes: tuple, *plays: int) -> list[tuple]:
    return [(part + chr(97 + i), n, *plays) for i, n in enumerate(sizes)]


TOPIK: dict = {
    "I": {
        "listening": (40, 100, [("L1", 4, 2), ("L2", 2, 2), ("L3", 4, 2), ("L4", 4, 2), ("L5", 2, 2), ("L6", 5, 2), ("L7", 3, 2), *_bolib("L8", (2, 2, 2), 2)]),
        "reading": (60, 100, [("R1", 3), ("R2", 6), ("R3", 3), ("R4", 3), ("R5", 3), *_bolib("R6", (2, 2, 2, 2)), ("R7", 2), *_bolib("R8", (2, 2, 2, 2, 2, 2))]),
    },
    "II": {
        "listening": (60, 100, [("L1", 3, 1), ("L2", 5, 1), ("L3", 4, 1), ("L4", 4, 1), ("L5", 4, 1), *_bolib("L6", (2,) * 15, 2)]),
        "reading": (70, 100, [("R1", 2), ("R2", 2), ("R3", 4), ("R4", 4), ("R5", 3), ("R6", 3), *_bolib("R7", (2, 2, 2)), ("R8", 3), *_bolib("R9", (4, 3, 4, 3, 2, 2, 2, 3))]),
        "writing": (50, 100, [
            ("W1", 10, 5, 10, "TOPIK II item 51: two gaps in a practical text, 5 points each; meaning fits the context, grammar and the register of the text (formal ending) are right"),
            ("W2", 10, 5, 10, "TOPIK II item 52: two gaps in an explanatory text, 5 points each; meaning fits the context, right sentence pattern, plain written style (-다)"),
            ("W3", 30, 12, 200, "TOPIK II item 53: 200-300 characters (spaces included) that describe all the given data; content 7, organisation 7, language 16; plain written style (-다), no title, no own opinion"),
            ("W4", 50, 28, 600, "TOPIK II item 54: essay of 600-700 characters (spaces included) that answers all the guiding questions; content 12, organisation 12, language 26; plain written style (-다)")]),
    },
}
BOSQICH = {"I": ((80, 1), (140, 2)), "II": ((120, 3), (150, 4), (190, 5), (230, 6))}
# savollarning rasmiy ballari (e’lon qilingan variantlardagidek); yozilmagan bo‘limda hamma savol teng
_VAZN = {("Koreys tili", "I"): {
    "listening": (4, 4, 3, 3, 4, 3, 3, 3, 3, 4, 3, 3, 4, 3, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 3, 4, 3, 4),
    "reading": (2, 2, 2, 2, 2, 2, 3, 3, 2, 3, 3, 3, 3, 2, 3, 3, 3, 2, 2, 2, 3, 2, 2, 3, 2, 3, 3, 2, 2, 3, 2, 2, 2, 3, 2, 3, 3, 3, 3, 3)}}

IMTIHON = {
    "Nemis tili": {"name": "Goethe-Zertifikat", "code": "de", "levels": GOETHE},
    "Xitoy tili": {"name": "HSK", "code": "zh", "levels": HSK},
    "Koreys tili": {"name": "TOPIK", "code": "ko", "levels": TOPIK},
}

FAQAT = ("Xitoy tili", "Koreys tili")      # shu tillarda Multilevel yo‘q, faqat o‘z imtihoni


def spec(subject: str | None, level: str | None) -> dict | None:
    return IMTIHON.get(subject, {}).get("levels", {}).get(level)


def file_of(subject: str, level: str) -> str:
    return f"{IMTIHON[subject]['code']}_{level.lower()}"


def is_text(p: tuple) -> bool:
    """Yozish qismi: matn (AI va o‘qituvchi baholaydi) yoki javobi aniq savollar."""
    return len(p) == 5


def bor(subject: str, level: str) -> bool:
    """Shu daraja savollari yozilgan."""
    return bool(spec(subject, level)) and os.path.isfile(os.path.join(sertifikat.SERT_DIR, file_of(subject, level) + ".txt"))


def titles(subject: str, level: str) -> str:
    return f"{IMTIHON[subject]['name']} {level}".strip()


def nishon(subject: str, level: str) -> str:
    """Savol va matn yonidagi daraja belgisi: yolg‘iz «3» yoki «II» emas, «HSK 3», «TOPIK II»."""
    return titles(subject, level) if subject != "Nemis tili" and spec(subject, level) else level


def modules(subject: str, level: str) -> list[str]:
    """Bo‘limlar rasmiy tartibda (Goethe A2 dan boshlab avval Lesen, keyin Hören)."""
    order = list(MODULES)
    if subject == "Nemis tili" and level != "A1":
        order[:2] = order[1::-1]
    return [m for m in order if m in spec(subject, level)]


def minutes(subject: str, level: str, part: str) -> int:
    sp = spec(subject, level)
    return sum(sp[m][0] for m in modules(subject, level) if m != "speaking") if part == "full" else sp[part][0]


def plays(subject: str, level: str, part: str) -> int:
    return next((p[2] for p in spec(subject, level)["listening"][2] if p[0] == part), 2)


def parse(code: str, text: str) -> list[dict]:
    """Bir darajaning topshiriqlari; "n" — shu qismning nechanchi varianti."""
    seen: dict = {}
    out = []
    for p in sertifikat.parse(text, lambda _, answers: sertifikat.TF[code][:3 if "N" in answers else 2]):
        n = seen[p["part"]] = seen.get(p["part"], 0) + 1
        for q in p["questions"]:
            q["prompt"] = q["prompt"].replace("\\n", "\n")      # faylda savol bitta qatorda, ichidagi matn \n bilan ajratiladi
        out.append({**p, "n": n, "section": SECTION[p["part"][0]]})
    return out


def load(subject: str, level: str) -> list[dict]:
    with open(os.path.join(sertifikat.SERT_DIR, file_of(subject, level) + ".txt"), encoding="utf-8") as f:
        return parse(IMTIHON[subject]["code"], f.read())


_CACHE: dict = {}


def texts(subject: str, level: str, letter: str) -> list[list[dict]]:
    """Yozish (W) yoki gapirish (S) topshiriqlari: har variant — qismlar ro‘yxati. Savolli qism (forma) bazada turadi, bu yerda yo‘q."""
    if (subject, level) not in _CACHE:
        _CACHE[subject, level] = load(subject, level)
    out: dict = {}
    for p in _CACHE[subject, level]:
        if p["part"][0] == letter and not p["questions"]:
            out.setdefault(p["n"], []).append(p)
    return list(out.values())


def writing_tasks(subject: str, level: str) -> list[dict]:
    """Har qismdan bittadan, o‘quvchi ko‘rmagani birinchi (kaliti — topshiriq matni: main.seen_before)."""
    rules = {p[0]: p for p in spec(subject, level).get("writing", (0, 0, []))[2] if is_text(p)}
    by_part: dict = {}
    for variant in texts(subject, level, "W"):
        for p in variant:
            by_part.setdefault(p["part"], []).append(p)
    out = []
    for part, variants in by_part.items():
        p, (_, ball, daq, soz, mezon) = spets.fresh(variants, 1, lambda x: x["body"])[0], rules[part]
        out.append({"key": part, "title": p["title"], "prompt": p["body"], "minutes": daq, "min_words": soz, "max": ball,
                    "mezon": mezon, "yechim": p["model"]})
    return out


def speaking_tasks(subject: str, level: str) -> list[dict]:
    """Bitta variantning hamma qismi (B1 da 3-qism 2-qismdagi mavzuning davomi)."""
    rules = {p[0]: p for p in spec(subject, level)["speaking"][2]}
    variant = spets.fresh(texts(subject, level, "S"), 1, lambda v: max((x for p in v for x in p["says"]), key=len))[0]
    return [{"part": p["part"], "title": p["title"], "card": p["body"], "say": say, "secs": secs, "prep": 0 if i else rules[p["part"]][2],
             **({"hide": True} if len(rules[p["part"]]) > 5 else {})}
            for p in variant for i, (say, secs) in enumerate(zip(p["says"], rules[p["part"]][3]))]


def ai_exam(subject: str, level: str, module: str) -> dict:
    """Gapir baholovchisiga imtihon tuzilishi: qismlar, eng yuqori ball va mezonlar."""
    m = spec(subject, level)[module]
    parts = [{"part": p[0], "max": p[1], "about": p[4]} for p in m[2] if module == "speaking" or is_text(p)]
    if len(m) > 3:
        parts.append({"part": "A", "max": m[3], "about": "pronunciation over all parts: melody, word stress, single sounds", "overall": True})
    return {"title": f"{titles(subject, level)}, {module}", "parts": parts,
            "rules": f"Judge strictly by the official criteria for level {level}: a full score needs solid {level}, not more. "
                     "If the task is not fulfilled (off topic, or under half of the required length), that part scores 0."}


def module_ball(subject: str, level: str, module: str, xom: float) -> float:
    """Bo‘limning xom bali rasmiy shkalaga (A1/A2 da 25, B1 dan 100) o‘tkaziladi."""
    _, eng, _, *talaffuz = spec(subject, level)[module]
    ball = xom / (xom_max(subject, level, module) + sum(talaffuz)) * eng
    return float(round(ball + 1e-9)) if eng == 100 else round(ball, 1)


def vaznli(subject: str, level: str, module: str, right: list[bool]) -> int:
    """To‘g‘ri javoblarning xom bali; right — bo‘lim savollari rasmiy tartibda."""
    vazn = _VAZN.get((subject, level), {}).get(module)
    return sum(w for w, ok in zip(vazn, right) if ok) if vazn and len(vazn) == len(right) else sum(right)


def xom_max(subject: str, level: str, module: str) -> int:
    vazn = _VAZN.get((subject, level), {}).get(module)
    return sum(vazn) if vazn else sum(p[1] for p in spec(subject, level)[module][2])


def module_share(subject: str, level: str, module: str, share: float) -> float:
    eng = spec(subject, level)[module][1]
    return float(round(share * eng)) if eng == 100 else round(share * eng, 1)


def estimate(subject: str, task: dict, text: str) -> dict | None:
    """AI baholaguncha turadigan taxmin. shortcut: faqat hajmga qaraydi (qisqa xatga IELTS o‘lchovi to‘g‘ri kelmaydi), AI bahosi almashtiradi."""
    auto = sertifikat.auto_grade(subject, task, text)
    if not auto:
        return None
    if subject == "Koreys tili":         # TOPIK da hajm bo‘shliqlari bilan harflarda o‘lchanadi (200–300자)
        auto = {**auto, "stats": {**auto["stats"], "words": len(" ".join(text.split()))}}
    share = auto["stats"]["words"] / task["min_words"]
    return {**auto, "score": 0 if share < 0.5 else round(70 * min(1, share))}


def report(subject: str, level: str, balls: dict) -> dict:
    """balls — {bo‘lim: ball}. O‘tdimi: B1 dan har bo‘limda alohida 60 %; A1 da jami 60; A2 da yana yozma 45/75 va gapirish 15/25."""
    sp = spec(subject, level)
    mods = [{"module": m, "ball": balls.get(m), "max": sp[m][1], "need": round(sp[m][1] * PASS), "grade": grade(balls[m] / sp[m][1]) if m in balls and subject == "Nemis tili" else ""}
            for m in modules(subject, level)]
    done = all(m in balls for m in modules(subject, level))
    total, eng = round(sum(balls.values()), 1), sum(sp[m][1] for m in balls)
    if subject == "Xitoy tili":         # gapirish alohida imtihon
        yozma = [m for m in balls if m != "speaking"]
        ok = sum(balls[m] for m in yozma) >= sum(sp[m][1] for m in yozma) * PASS and balls.get("speaking", 100) >= 100 * PASS
    elif subject == "Koreys tili":
        ok = bool(bosqich(level, total, eng))
    elif sp.get("each"):
        ok = all(balls[m] >= sp[m][1] * PASS for m in balls)
    else:
        ok = total >= eng * PASS
        if done and level == "A2":
            ok = ok and total - balls["speaking"] >= 45 and balls["speaking"] >= 15
    return {"name": titles(subject, level), "level": level, "modules": mods, "each": bool(sp.get("each")), "total": total, "max": eng,
            "passed": ok, "daraja": natija(subject, level, ok, total, eng), "complete": done, "rule": RULES.get((subject, level)) or RULES.get(subject, "")}


def bosqich(level: str, total: float, eng: int) -> int:
    """TOPIK bosqichi (0 — hech qaysi). Bitta bo‘lim topshirilgan bo‘lsa, shu natija hamma bo‘limda takrorlansa chiqadigan bosqich."""
    full = sum(TOPIK[level][m][1] for m in TOPIK[level])
    return max((b for need, b in BOSQICH[level] if eng and total / eng * full >= need), default=0)


def natija(subject: str, level: str, passed: bool, total: float, eng: int) -> str:
    """Natija yorlig‘i: «O‘tdi» / «O‘tmadi», TOPIK da olingan bosqich."""
    if subject == "Koreys tili" and (b := bosqich(level, total, eng)):
        return f"{b}-bosqich"
    return "O‘tdi" if passed else "O‘tmadi"


PASS = 0.6
RULES = {
    ("Nemis tili", "A1"): "O‘tish uchun jami 100 balldan kamida 60 ball kerak.",
    ("Nemis tili", "A2"): "O‘tish uchun jami kamida 60 ball, shundan yozma qismda (Lesen, Hören, Schreiben) kamida 45 va Sprechenda kamida 15 ball kerak.",
    **{("Xitoy tili", lv): f"O‘tish uchun jami {eng} balldan kamida {eng * 3 // 5} ball kerak." + (" Bu darajada gapirish imtihoni yo‘q." if lv in "12" else " Gapirish alohida 100 ballik imtihon, undan kamida 60 ball kerak.")
       for lv, eng in (("1", 200), ("2", 300), ("3", 300), ("4", 300))},
    "Xitoy tili": "5- va 6-darajada rasmiy o‘tish bali e’lon qilinmagan: natijada 300 balldan yig‘ilgan ball yoziladi. Biz mo‘ljal uchun 60 % ni oldik.",
    ("Koreys tili", "I"): "Bosqich 200 balldan yig‘ilgan umumiy ballga qarab beriladi: 1-bosqich uchun 80, 2-bosqich uchun 140 ball kerak.",
    ("Koreys tili", "II"): "Bosqich 300 balldan yig‘ilgan umumiy ballga qarab beriladi: 3-bosqich uchun 120, 4-bosqich uchun 150, 5-bosqich uchun 190, 6-bosqich uchun 230 ball kerak.",
    "Nemis tili": "Har bir bo‘lim alohida 100 ballda baholanadi va har biridan kamida 60 ball kerak. O‘tolmagan bo‘limni alohida qayta topshirsa bo‘ladi.",
}


def grade(share: float) -> str:
    return next((g for lim, g in ((0.9, "sehr gut"), (0.8, "gut"), (0.7, "befriedigend"), (0.6, "ausreichend")) if share >= lim), "nicht bestanden")


def formats(subject: str) -> dict:
    """Sertifikat sahifasi uchun: darajalar, bo‘limlar, vaqt va savollar soni."""
    names = dict(zip(MODULES, sertifikat.SKILLS[subject]))
    levels = []
    for lv in filter(lambda x: bor(subject, x), IMTIHON[subject]["levels"]):
        sp = spec(subject, lv)
        levels.append({"value": lv, "name": titles(subject, lv), "each": bool(sp.get("each")), "rule": report(subject, lv, {})["rule"],
                       **({"bosqich": BOSQICH[lv]} if subject == "Koreys tili" else {}),
                       "minutes": minutes(subject, lv, "full"), "modules": [
                           {"value": m, "name": names[m], "minutes": sp[m][0], "max": sp[m][1], "parts": len({p[0][:2] for p in sp[m][2]}),
                            "questions": sum(p[1] for p in sp[m][2] if m in ("listening", "reading") or (m == "writing" and not is_text(p))),
                            "tasks": sum(m == "speaking" or (m == "writing" and is_text(p)) for p in sp[m][2])} for m in modules(subject, lv)]})
    return {"value": subject, "levels": levels}
