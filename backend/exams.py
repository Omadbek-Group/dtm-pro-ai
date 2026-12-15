"""
Imtihon formatlari, bloklar va baholash qoidalari.

DTM (abituriyent) formati:
  Majburiy fanlar: Ona tili, Matematika, O‘zbekiston tarixi — 10 tadan savol, har biri 1,1 ball
  1-mutaxassislik fani: 30 savol × 3,1 ball
  2-mutaxassislik fani: 30 savol × 2,1 ball
  Jami: 90 savol, 189 ball, 180 daqiqa.

CEFR (Ingliz tili): 30 ta test (Grammar / Vocabulary / Reading) + Writing.
Fan mock (Kimyo yoki Biologiya, Milliy sertifikat uslubida): 35 ta savol, 90 daqiqa.

Barcha daraja va baholar TAXMINIY — rasmiy DTM / CEFR / Milliy sertifikat natijasi emas.
"""
import json
import random
import sqlite3

MANDATORY = [("Ona tili", 10, 1.1), ("Matematika", 10, 1.1), ("Tarix", 10, 1.1)]
SPEC_BLOCKS = [(30, 3.1), (30, 2.1)]
# Oliy ta’lim yo‘nalishlari: (yo‘nalish, 1-mutaxassislik fani, 2-mutaxassislik fani)
DIRECTIONS = [
    ("Tibbiyot, stomatologiya, farmatsevtika", "Biologiya", "Kimyo"),
    ("Biologiya, ekologiya, qishloq xo‘jaligi", "Biologiya", "Kimyo"),
    ("Kimyo, kimyoviy texnologiya, oziq-ovqat", "Kimyo", "Biologiya"),
    ("Muhandislik, IT, arxitektura, qurilish", "Matematika", "Fizika"),
    ("Fizika, energetika, elektronika", "Fizika", "Matematika"),
    ("Iqtisodiyot, moliya, bank ishi", "Matematika", "Ingliz tili"),
    ("Matematika, amaliy matematika", "Matematika", "Ingliz tili"),
    ("Xorijiy til va adabiyoti, tarjimonlik", "Ingliz tili", "Ona tili"),
    ("O‘zbek filologiyasi, jurnalistika", "Ona tili", "Ingliz tili"),
    ("Huquqshunoslik, xalqaro munosabatlar", "Tarix", "Ingliz tili"),
    ("Tarix, ijtimoiy fanlar", "Tarix", "Ona tili"),
    ("Boshlang‘ich ta’lim, pedagogika", "Ona tili", "Matematika"),
]
DTM_PAIRS = list(dict.fromkeys((a, b) for _, a, b in DIRECTIONS))  # eski kod bilan moslik uchun
MIN_SPEC_QUESTIONS = 10
DTM_DURATION = 180

CEFR_SUBJECT = "Ingliz tili"
CEFR_COUNT = 30
CEFR_DURATION = 60
CEFR_WRITING_SHARE = 0.25  # yakuniy natijada Writing ulushi

SUBJECT_MOCK_SUBJECTS = ["Kimyo", "Biologiya"]
SUBJECT_MOCK_COUNT = 35
SUBJECT_MOCK_DURATION = 90

SUBJECT_LABEL = {"Tarix": "O‘zbekiston tarixi"}
KIND_LABEL = {"dtm": "DTM mock", "cefr": "CEFR mock", "subject": "Fan mock"}


def label(subject: str) -> str:
    return SUBJECT_LABEL.get(subject, subject)


def subject_counts(c: sqlite3.Connection) -> dict:
    return {r[0]: r[1] for r in c.execute("SELECT subject, COUNT(*) FROM questions GROUP BY subject")}


def valid_pair(c: sqlite3.Connection, s1: str, s2: str) -> bool:
    """Har qanday ikki xil fan juftligi — ikkalasida ham yetarli savol bo‘lsa."""
    counts = subject_counts(c)
    return bool(s1 and s2 and s1 != s2 and counts.get(s1, 0) >= MIN_SPEC_QUESTIONS
                and counts.get(s2, 0) >= MIN_SPEC_QUESTIONS)


def available_pairs(c: sqlite3.Connection) -> list[dict]:
    """Avval yo‘nalishlar (nomi bilan), keyin bazadagi fanlardan tuziladigan boshqa juftliklar."""
    counts = subject_counts(c)
    ok = lambda a, b: counts.get(a, 0) >= MIN_SPEC_QUESTIONS and counts.get(b, 0) >= MIN_SPEC_QUESTIONS
    names: dict = {}
    for name, a, b in DIRECTIONS:
        names.setdefault((a, b), []).append(name)
    out = [{"value": f"{a}|{b}", "label": f"{label(a)} + {label(b)}", "directions": n, "group": "direction",
            "available": ok(a, b)} for (a, b), n in names.items()]
    subjects = sorted(s for s, n in counts.items() if n >= MIN_SPEC_QUESTIONS)
    for a in subjects:
        for b in subjects:
            if a != b and (a, b) not in names:
                out.append({"value": f"{a}|{b}", "label": f"{label(a)} + {label(b)}", "directions": [],
                            "group": "other", "available": True})
    return out


def subject_mock_subjects(c: sqlite3.Connection) -> list[str]:
    """Kimyo va Biologiya doim; o‘qituvchi yuklagan boshqa fanlar — kamida 10 ta savol bo‘lsa."""
    counts = subject_counts(c)
    extra = sorted(s for s, n in counts.items() if n >= 10 and s not in SUBJECT_MOCK_SUBJECTS and s != CEFR_SUBJECT)
    return SUBJECT_MOCK_SUBJECTS + extra


def formats(c: sqlite3.Connection) -> dict:
    counts = subject_counts(c)
    return {
        "dtm": {
            "title": "DTM mock imtihoni",
            "duration": DTM_DURATION,
            "questions": 90,
            "max_score": 189,
            "blocks": [
                {"name": "Ona tili", "count": 10, "weight": 1.1},
                {"name": "Matematika", "count": 10, "weight": 1.1},
                {"name": "O‘zbekiston tarixi", "count": 10, "weight": 1.1},
                {"name": "1-mutaxassislik fani", "count": 30, "weight": 3.1},
                {"name": "2-mutaxassislik fani", "count": 30, "weight": 2.1},
            ],
            "pairs": available_pairs(c),
        },
        "cefr": {
            "title": "CEFR mock (Ingliz tili)",
            "duration": CEFR_DURATION,
            "questions": CEFR_COUNT,
            "writing": True,
            "levels": ["A1", "A2", "B1", "B2", "C1"],
            "available": counts.get(CEFR_SUBJECT, 0) >= 5,
        },
        "subject": {
            "title": "Fan mock (Milliy sertifikat uslubida)",
            "duration": SUBJECT_MOCK_DURATION,
            "questions": SUBJECT_MOCK_COUNT,
            "subjects": [
                {"value": s, "label": label(s), "available": counts.get(s, 0) >= 5}
                for s in subject_mock_subjects(c)
            ],
            "grades": ["A+", "A", "B+", "B", "C+", "C"],
        },
    }


def _sample(c: sqlite3.Connection, subject: str, n: int, exclude: set, source: str | None = None) -> list[int]:
    """Fan bo‘yicha tasodifiy savollar. source berilsa — avval shu yuklangan to‘plamdan, yetmasa bazadan to‘ldiradi."""
    rows = c.execute("SELECT id, IFNULL(source,'') FROM questions WHERE subject=? ORDER BY id", (subject,)).fetchall()
    pool = [r[0] for r in rows if r[0] not in exclude and source and r[1] == source]
    rest = [r[0] for r in rows if r[0] not in exclude and r[0] not in set(pool)]
    picked = random.sample(pool, min(n, len(pool)))
    if len(picked) < n:
        picked += random.sample(rest, min(n - len(picked), len(rest)))
    random.shuffle(picked)
    exclude.update(picked)
    return picked


def make_variant(c: sqlite3.Connection, blocks: list[dict]) -> dict:
    """Har bir o‘quvchiga alohida variant: savollar tartibi + har savol variantlari aralashtiriladi."""
    ids = [q for b in blocks for q in b["question_ids"]]
    n_opts = {}
    if ids:
        n_opts = {r[0]: len(json.loads(r[1])) for r in c.execute(
            f"SELECT id, options FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids)}
    perm = {}
    for qid in ids:
        order = list(range(n_opts.get(qid, 4)))
        random.shuffle(order)
        perm[str(qid)] = order
    return {"code": f"V-{random.randint(1000, 9999)}", "perm": perm}


def to_display(letter: str | None, order: list[int] | None) -> str | None:
    """Asl harfni (bazadagi) o‘quvchi ko‘rgan harfga o‘tkazadi."""
    if not letter or not order:
        return letter
    i = ord(letter) - 65
    return chr(65 + order.index(i)) if i in order else letter


def from_display(letter: str | None, order: list[int] | None) -> str | None:
    """O‘quvchi tanlagan harfni asl (bazadagi) harfga o‘tkazadi."""
    if not letter or not order:
        return letter
    i = ord(letter) - 65
    return chr(65 + order[i]) if 0 <= i < len(order) else None


def build_blocks(c: sqlite3.Connection, kind: str, pair: str | None, subject: str | None,
                 source: str | None = None) -> list[dict]:
    used: set = set()
    if kind == "dtm":
        if not pair or "|" not in pair:
            raise ValueError("Fan juftligini tanlang")
        s1, s2 = pair.split("|", 1)
        if not valid_pair(c, s1, s2):
            raise ValueError("Bu fan juftligi uchun savollar yetarli emas (har fanda kamida 10 ta kerak)")
        blocks = []
        for subj, n, w in MANDATORY:
            blocks.append({"name": label(subj), "subject": subj, "weight": w,
                           "question_ids": _sample(c, subj, n, used, source)})
        for (n, w), subj, title in zip(SPEC_BLOCKS, (s1, s2), ("1-mutaxassislik", "2-mutaxassislik")):
            blocks.append({"name": f"{label(subj)} ({title})", "subject": subj, "weight": w,
                           "question_ids": _sample(c, subj, n, used, source)})
    elif kind == "cefr":
        ids = _sample(c, CEFR_SUBJECT, CEFR_COUNT, used, source)
        # CEFR savollari osondan qiyinga qarab beriladi
        order = {r[0]: (r[1] or "", r[2]) for r in c.execute(
            f"SELECT id, level, difficulty FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids)} if ids else {}
        ids.sort(key=lambda i: order.get(i, ("", 0)))
        blocks = [{"name": "Grammar · Vocabulary · Reading", "subject": CEFR_SUBJECT, "weight": 1.0,
                   "question_ids": ids}]
    elif kind == "subject":
        if subject not in subject_mock_subjects(c):
            raise ValueError("Bu fan bo‘yicha mock uchun savollar yetarli emas")
        blocks = [{"name": label(subject), "subject": subject, "weight": 1.0,
                   "question_ids": _sample(c, subject, SUBJECT_MOCK_COUNT, used, source)}]
    else:
        raise ValueError("Noma’lum imtihon turi")
    if not any(b["question_ids"] for b in blocks):
        raise ValueError("Bu imtihon uchun savollar bazada yo‘q")
    return blocks


def duration_for(kind: str) -> int:
    return {"dtm": DTM_DURATION, "cefr": CEFR_DURATION, "subject": SUBJECT_MOCK_DURATION}[kind]


def title_for(kind: str, pair: str | None, subject: str | None) -> str:
    if kind == "dtm" and pair:
        a, b = pair.split("|", 1)
        return f"DTM mock · {label(a)} + {label(b)}"
    if kind == "cefr":
        return "CEFR mock · Ingliz tili"
    if kind == "subject" and subject:
        return f"Fan mock · {label(subject)}"
    return KIND_LABEL.get(kind, kind)


def cefr_level(percent: float) -> str:
    """0–100 % natijani 75 ballik shkalaga o‘tkazib, taxminiy CEFR darajasini beradi."""
    s = percent * 0.75
    if s >= 65:
        return "C1"
    if s >= 51:
        return "B2"
    if s >= 38:
        return "B1"
    if s >= 26:
        return "A2"
    return "A1"


def cert_grade(percent: float) -> str:
    """Milliy sertifikat uslubidagi taxminiy daraja (75 ballik shkala)."""
    s = percent * 0.75
    for limit, g in ((70, "A+"), (65, "A"), (60, "B+"), (55, "B"), (50, "C+"), (46, "C")):
        if s >= limit:
            return g
    return "Sertifikatsiz"


def dtm_band(score: float, max_score: float) -> str:
    if not max_score:
        return ""
    p = score / max_score * 100
    if p >= 80:
        return "A’lo"
    if p >= 60:
        return "Yaxshi"
    if p >= 40:
        return "O‘rta"
    return "Past"


def grade(c: sqlite3.Connection, kind: str, blocks: list[dict], answers: dict, perm: dict | None = None) -> dict:
    """Javoblarni tekshiradi. answers — o‘quvchi ko‘rgan harflar; perm — variant aralashtirish jadvali."""
    perm = perm or {}
    all_ids = [q for b in blocks for q in b["question_ids"]]
    key = {}
    if all_ids:
        key = {r[0]: r[1] for r in c.execute(
            f"SELECT id, answer FROM questions WHERE id IN ({','.join('?' * len(all_ids))})", all_ids)}
    breakdown, detail = [], {}
    score = max_score = 0.0
    correct_total = 0
    for b in blocks:
        ok = 0
        for qid in b["question_ids"]:
            order = perm.get(str(qid))
            chosen = answers.get(str(qid))
            right = key.get(qid)
            is_ok = right is not None and chosen is not None and from_display(chosen, order) == right
            ok += is_ok
            detail[str(qid)] = {"chosen": chosen, "correct": to_display(right, order), "is_correct": is_ok}
        total = len(b["question_ids"])
        bs = round(ok * b["weight"], 2)
        bm = round(total * b["weight"], 2)
        breakdown.append({"name": b["name"], "subject": b["subject"], "weight": b["weight"],
                          "correct": ok, "total": total, "score": bs, "max": bm})
        score += bs
        max_score += bm
        correct_total += ok
    score, max_score = round(score, 2), round(max_score, 2)
    percent = round(score / max_score * 100, 1) if max_score else 0.0
    if kind == "cefr":
        level = cefr_level(percent)
    elif kind == "subject":
        level = cert_grade(percent)
    else:
        level = dtm_band(score, max_score)
    return {"score": score, "max_score": max_score, "percent": percent, "level": level,
            "correct": correct_total, "total": len(all_ids), "breakdown": breakdown, "detail": detail}
