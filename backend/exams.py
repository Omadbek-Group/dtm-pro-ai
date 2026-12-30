"""
Imtihon formatlari, bloklar va baholash qoidalari.

DTM (abituriyent) formati:
  Majburiy fanlar: Ona tili, Matematika, O‘zbekiston tarixi — 10 tadan savol, har biri 1,1 ball
  1-mutaxassislik fani: 30 savol × 3,1 ball
  2-mutaxassislik fani: 30 savol × 2,1 ball
  Jami: 90 savol, 189 ball, 180 daqiqa.

Multilevel (ingliz, turk va arab tili, ichki nomi "cefr"; xitoy tilida HSK, koreys tilida TOPIK: daraja.py): Listening + Reading + Writing + Speaking, har biri 75 ballik shkalada.
Darajali til sertifikati (ichki nomi "daraja", daraja — pair maydonida): Goethe-Zertifikat va boshqalar, tuzilishi daraja.py da.
Fan sertifikati (ichki nomi "subject"): tuzilishi sertifikat.FANLAR da. O‘qituvchi yuklagan to‘plam yoki boshqa fan: 35 ta savol, 90 daqiqa.

SAT (ichki nomi "sat"): Reading and Writing 2 × 27 savol, Math 2 × 22 savol, har biri 200–800 ball. Savollari pool='sat' da (bank_sat.py).

Olimpiada (ichki nomi "olimp"): bitta fan, 20 savol, uch bosqich (OLIMP_STAGES), 100 ball, 90 daqiqa. Savollari bank_olimp.py da.

Maktabga tayyorlov (ichki nomi "maktab"): Prezident va al-Xorazmiy maktablariga 5-sinfga kirish uslubida (MAKTAB). Savollari bank_maktab.py da.

Barcha daraja va baholar TAXMINIY — rasmiy DTM / Multilevel / Milliy sertifikat natijasi emas.
"""
import contextlib
import contextvars
import json
import math
import random
import re
import sqlite3
from collections import Counter
from fractions import Fraction

import bank_dtm
import bank_it
import bank_prava
import daraja
import sertifikat
import spets

MANDATORY = [("Ona tili", 10, 1.1), ("Matematika", 10, 1.1), ("Tarix", 10, 1.1)]
SPEC_BLOCKS = [(30, 3.1), (30, 2.1)]
FOREIGN_LANGS = ("Ingliz tili", "Nemis tili", "Xitoy tili", "Koreys tili", "Arab tili", "Turk tili")
# Oliy ta’lim yo‘nalishlari: (yo‘nalish, 1-mutaxassislik fani, 2-mutaxassislik fani), vazirlikning 2026/2027 fanlar majmuasi.
# «Chet tili» — abituriyent tanlagan til. Rus tili bu ro‘yxatga kirmaydi: u alohida mutaxassislik fani (filologiya juftligi 2025/2026 majmuasidan).
_MAJMUA = [
    ("Tibbiyot, stomatologiya, pediatriya", "Biologiya", "Kimyo"),
    ("Biologiya, qishloq xo‘jaligi", "Biologiya", "Kimyo"),
    ("Farmatsiya, ekologiya, oziq-ovqat", "Kimyo", "Biologiya"),
    ("Kimyo, kimyo muhandisligi", "Kimyo", "Matematika"),
    ("Muhandislik, IT, matematika, energetika", "Matematika", "Fizika"),
    ("Fizika, texnologik ta’lim", "Fizika", "Matematika"),
    ("Parvoz ekspluatatsiyasi, havo harakatini boshqarish", "Fizika", "Chet tili"),
    ("Iqtisodiyot, moliya, bank ishi", "Matematika", "Chet tili"),
    ("Sotsiologiya, kutubxona-axborot faoliyati", "Matematika", "Ona tili"),
    ("Xorijiy til va adabiyoti, tarjimonlik", "Chet tili", "Ona tili"),
    ("O‘zbek tili va adabiyoti, noshirlik", "Ona tili", "Chet tili"),
    ("Xalqaro munosabatlar, siyosatshunoslik, turizm", "Tarix", "Chet tili"),
    ("Pedagogika, falsafa, milliy g‘oya va huquq ta’limi", "Tarix", "Ona tili"),
    ("Arxivshunoslik", "Tarix", "Matematika"),
    ("Psixologiya, maktabgacha ta’lim", "Biologiya", "Ona tili"),
    ("Boshlang‘ich ta’lim, kompyuter lingvistikasi", "Ona tili", "Matematika"),
    ("Geografiya", "Geografiya", "Matematika"),
    ("Kartografiya, meteorologiya, gidrologiya", "Matematika", "Geografiya"),
    ("Tarix, arxeologiya, antropologiya", "Tarix", "Geografiya"),
    ("Yurisprudensiya", "Huquqshunoslik", "Chet tili"),
    ("Rus tili va adabiyoti o‘qituvchisi", "Rus tili", "Tarix"),
    ("Filologiya: rus tili", "Rus tili", "Chet tili"),
    ("Tarjimonlik: rus tili", "Rus tili", "Ona tili"),
]
DIRECTIONS = [(name, *(lang if s == "Chet tili" else s for s in (a, b)))
              for name, a, b in _MAJMUA for lang in (FOREIGN_LANGS if "Chet tili" in (a, b) else ("",))]
MIN_SPEC_QUESTIONS = 10
READING_TOPICS = {"Reading", "O‘qib tushunish"}
DTM_DURATION = 180

CEFR_SUBJECT = "Ingliz tili"
CEFR_COUNT = 30
CEFR_DURATION = 60
CEFR_WRITING_SHARE = 0.25  # yakuniy natijada Writing ulushi

SUBJECT_MOCK_SUBJECTS = ["Kimyo", "Biologiya"]
SUBJECT_MOCK_COUNT = 35
SUBJECT_MOCK_DURATION = 90

KIND_LABEL = {"dtm": "DTM mock", "cefr": "Multilevel", "daraja": "Til sertifikati", "subject": "Fan sertifikati", "ielts": "IELTS", "sat": "SAT", "quiz": "Telegram quiz",
              "olimp": "Olimpiada", "maktab": "Maktabga tayyorlov", "dastur": "Dasturlash tili", "prava": "Prava"}

# Prava nazariy imtihoniga tayyorlov: attempts.subject — «imtihon» (20 savol, kamida 18 tasi to‘g‘ri) yoki mavzu nomi (10 savol). Mavzular va
# savollar bank_prava.py da. 20 savol va 18 ta — tayyorlov saytlarida bir xil; vaqtni ular 20 yoki 25 daqiqa deb yozadi, rasmiy hujjatda topilmadi.
PRAVA_EXAM = "imtihon"
PRAVA = dict(zip(bank_prava.BY_TOPIC, (5, 2, 2, 3, 2, 2, 1, 1, 1, 1)))      # imtihonda har mavzudan nechta savol
PRAVA_PASS, PRAVA_MINUTES, PRAVA_TOPIC = 18, 25, 10

# Dasturlash tillari testi: attempts.subject — til nomi (bank_it.BY_LANG), har til bo‘yicha (oson, o‘rta, qiyin) savollar soni, har biri 1 ball
DASTUR = (6, 6, 0)
DASTUR_MINUTES = 15

# Maktabga tayyorlov: {attempts.subject: (nomi, daqiqa, [(blok, fan, (oson, o‘rta, qiyin savollar soni))])}, har savol 1 ball.
# Prezident 1-bosqich: 30 savol, 10 oson, 10 o‘rta, 10 qiyin (ariza.piima.uz, 2026). 2-bosqich: 40 savol fikrlash va masala, 40 savol ingliz tili;
# uning daqiqasi manbalarda har xil (130 va 150), shuning uchun saytda taxminiy deb yozilgan. al-Xorazmiy: 30 savol matematika (10 tasi mantiq), 15 savol ingliz tili.
MAKTAB = {
    "prezident1": ("Prezident maktabi, 1-bosqich", 90, [("Matematika", "Matematika", (10, 10, 10))]),
    "prezident2": ("Prezident maktabi, 2-bosqich", 130, [("Tanqidiy fikrlash", "Mantiq", (0, 20, 0)), ("Masala yechish", "Matematika", (0, 10, 10)),
                                                         ("Ingliz tili", "Ingliz tili", (30, 10, 0))]),
    "xorazmiy": ("Al-Xorazmiy maktabi", 105, [("Matematika", "Matematika", (7, 7, 6)), ("Mantiq", "Mantiq", (0, 10, 0)),
                                             ("Ingliz tili", "Ingliz tili", (11, 4, 0))]),
}

# IELTS: Listening 40 savol / 30 daq, Reading 40 savol / 60 daq, Writing 2 topshiriq / 60 daq.
# Bazada kamroq savol bo‘lsa — vaqt mutanosib qisqaradi, band esa 40 savolga moslab hisoblanadi.
IELTS_FULL = 40
IELTS_MODULES = {"academic": "Academic", "general": "General Training"}
LISTENING_BANDS = [(39, 9), (37, 8.5), (35, 8), (32, 7.5), (30, 7), (26, 6.5), (23, 6), (18, 5.5), (16, 5),
                   (13, 4.5), (10, 4), (8, 3.5), (6, 3), (4, 2.5), (2, 2), (1, 1)]
READING_BANDS = [(39, 9), (37, 8.5), (35, 8), (33, 7.5), (30, 7), (27, 6.5), (23, 6), (19, 5.5), (15, 5),
                 (13, 4.5), (10, 4), (8, 3.5), (6, 3), (4, 2.5), (2, 2), (1, 1)]
# SAT bo‘limi: (nomi, savollar fani, moduldagi savollar, modul daqiqasi), har birida 2 modul.
# shortcut: haqiqiy SATda 2-modul qiyinligi 1-modul natijasiga bog‘liq, bizda ikkala modul bir xil qiyinlikda; savollar ko‘payganda moslashuvchan qilish mumkin
SAT = {"verbal": ("Reading and Writing", "Ingliz tili", 27, 32), "math": ("Math", "Matematika", 22, 35)}
# (to‘g‘ri javoblar ulushi, ball), orasi chiziqli. College Board jadvali har variantda boshqacha va e’lon qilinmaydi, bu taxmin
SAT_SCALE = ((0, 200), (0.2, 330), (0.5, 500), (0.75, 630), (0.9, 720), (1, 800))
OLIMP = ("Matematika", "Fizika", "Kimyo", "Biologiya", "IT va dasturlash", "Mantiq", "Tanqidiy fikrlash")
OLIMP_STAGES = ((3, 6), (5, 8), (7, 6))      # (ball, savollar soni): jami 100 ball
STAGE_FROM = (-9, 0.5, 1.5)      # oson, o‘rta va qiyin bosqich shu qiyinlikdan boshlanadi
OLIMP_MINUTES = 90      # Asosiy olimpiadaning tuman bosqichida 1-guruh fanlariga ham shuncha vaqt beriladi (gov.uz/oz/edu/news/view/234608)
PARTS = ("full", "listening", "reading", "writing")       # IELTS/CEFR: to‘liq test yoki bitta bo‘lim
PART_LABEL = {"full": "To‘liq test", "listening": "Listening", "reading": "Reading", "writing": "Writing"}
CEFR_SECTION_COUNT = 35     # Multilevel: Listening ~35, Reading ~35 savol (bazada bor matnlar bo‘yicha)
ML_LEVELS = ["B1 dan past", "B1", "B2", "C1"]
FIXED_ORDER = ({"TRUE", "FALSE", "NOT GIVEN"}, {"YES", "NO", "NOT GIVEN"},
               *(set("ABCDEF"[:n]) for n in range(2, 7)))      # surat savol: variantlar suratning ichida, harflari joyida qolsin


def ielts_round(x: float) -> float:
    """IELTS umumiy ball qoidasi: .25 → .5, .75 → keyingi butun."""
    f = math.floor(x)
    d = x - f
    return float(f + (0 if d < 0.25 else 0.5 if d < 0.75 else 1))


def ielts_band(section: str, correct: int, total: int):
    if not total:
        return None
    raw = round(correct / total * IELTS_FULL)
    for lim, band in (LISTENING_BANDS if section == "listening" else READING_BANDS):
        if raw >= lim:
            return band
    return 0.0


def ielts_overall(bands: list) -> float:
    bands = [b for b in bands if b is not None]
    return ielts_round(sum(bands) / len(bands)) if bands else 0.0


# savol yangi alifboda ko‘rinadi: «şahar» deb yozgan ham, «shahar» deb yozgan ham to‘g‘ri
_LETTERS = str.maketrans({"’": "'", "‘": "'", "ş": "sh", "ç": "ch", "ö": "o'", "ğ": "g'"})


def norm_text(x: str | None) -> str:
    return " ".join((x or "").lower().translate(_LETTERS).strip(" .,!?;:").split())


_NUMBER = re.compile(r"-?(\d{1,9}(\.\d{0,9})?|\.\d{1,9}|\d{1,9}/[1-9]\d{0,8})")


def number(x: str | None) -> Fraction | None:
    """«3/4», «0.75», «.75», «0,75», «−4» — son; boshqa narsa None."""
    x = (x or "").strip().replace("−", "-").replace(",", ".")
    if not _NUMBER.fullmatch(x):
        return None
    top, _, low = x.partition("/")
    return Fraction(top.rstrip(".") if not low else top) / Fraction(low or 1)


def number_ok(chosen: str | None, answer: str) -> bool:
    n = number(chosen)
    return n is not None and n in {number(a) for a in answer.split("|")}


def text_ok(chosen: str | None, answer: str) -> bool:
    c = norm_text(chosen)
    return bool(c) and c in {norm_text(a) for a in answer.split("|")}


# ─── O‘quv markazi chegarasi: har bir markaz o‘quvchisiga faqat umumiy baza + o‘z markazi savollari ───
_ALL = "all"
_CENTER: contextvars.ContextVar = contextvars.ContextVar("dtm_center", default=_ALL)
_EXAM: contextvars.ContextVar = contextvars.ContextVar("dtm_exam", default=(None, None))    # (hozirgi vaqt, mock id)


@contextlib.contextmanager
def center_scope(center_id, at: str | None = None, mock_id: int | None = None):
    """center_id — markaz (umumiy + shu markaz savollari); None — faqat umumiy (platforma) bazasi.
    at berilsa — shu paytda tugamagan mocklar to‘plami yopiq (mock_id ning o‘z to‘plami bundan mustasno)."""
    tok = _CENTER.set(_ALL if center_id == _ALL else (int(center_id) if center_id else None))
    tok2 = _EXAM.set((at, mock_id))
    try:
        yield
    finally:
        _EXAM.reset(tok2)
        _CENTER.reset(tok)


def center_sql(alias: str = "") -> str:
    p = alias + "." if alias else ""
    cid = _CENTER.get()
    if cid == _ALL:
        return "1=1"
    return f"({p}center_id IS NULL OR {p}center_id={int(cid)})" if cid else f"{p}center_id IS NULL"


def open_sql() -> str:
    """Tugamagan mockning yuklangan to‘plami mashqda (javobi bilan) ko‘rinib qolmasin. Platforma to‘plamlari
    umumiy baza, ular yopilmaydi."""
    at, mock_id = _EXAM.get()
    if not at:
        return "1=1"
    own = f"AND source<>IFNULL((SELECT source FROM mocks WHERE id={int(mock_id)}),'')" if mock_id else ""
    return (f"IFNULL(source,'') NOT IN (SELECT source FROM mocks WHERE ends_at>='{at}' AND IFNULL(source,'')<>'' "
            f"AND source NOT LIKE 'DTM PRO:%' AND {center_sql()} {own})")


def profile_of(kind: str, block: dict) -> str | None:
    """Blok savollari qaysi rasmiy dastur (spets.PROFILES) bo‘yicha tanlangan."""
    if kind == "subject":
        return "cert"
    if kind == "sat":
        return "sat"
    if kind == "dtm":
        return "majburiy" if block["weight"] == MANDATORY[0][2] else "dtm"
    return None


DTM_PARTS = ("full", "majburiy", "fan", "ikki")
DTM_PAIR_PARTS = ("full", "ikki")      # fan juftligi bilan topshiriladiganlar
DTM_PART_LABEL = {"full": "To‘liq DTM", "majburiy": "Majburiy fanlar", "fan": "Bitta fan", "ikki": "Ikki fan"}
DTM_PART_DURATION = {"majburiy": 60, "fan": 60, "ikki": 120}
DTM_SINGLE = (30, 3.1)          # bitta fan testi: 30 savol, 1-mutaxassislik bahosi bilan


def label(subject: str, mandatory: bool = False) -> str:
    """Majburiy blokda faqat O‘zbekiston tarixi, mutaxassislikda esa Tarix (jahon tarixi bilan)."""
    return "O‘zbekiston tarixi" if mandatory and subject == "Tarix" else subject


def pool_sql(pool: str | None) -> str:
    """DTM mock — DTM va umumiy savollar; fan (sertifikat) mocki — sertifikat va umumiy; arxiv hech qayerga tushmaydi."""
    if pool == "dtm":
        return "IFNULL(pool,'') IN ('dtm','')"
    if pool == "cert":
        return "IFNULL(pool,'') IN ('cert','')"
    if pool == "sat":
        return "pool='sat'"
    if pool == "olimp":
        return "pool IN ('olimp','mashq')"
    if pool == "maktab":
        return "pool='maktab'"
    if pool == "dastur":
        return "pool='dastur'"
    if pool == "prava":
        return "pool='prava'"
    return "IFNULL(pool,'') NOT IN ('archive','sat','olimp','maktab','dastur','prava')"


def subject_counts(c: sqlite3.Connection, pool: str | None = None) -> dict:
    return {r[0]: r[1] for r in c.execute(
        f"SELECT subject, COUNT(*) FROM questions WHERE passage_id IS NULL AND {pool_sql(pool)} AND {center_sql()} AND {open_sql()} "
        "GROUP BY subject")}


def passage_counts(c: sqlite3.Connection, subject: str = CEFR_SUBJECT) -> dict:
    """{'reading': savollar soni, 'listening': ...} — matnga bog‘langan savollar."""
    return {r[0]: r[1] for r in c.execute(
        "SELECT p.section, COUNT(q.id) FROM passages p JOIN questions q ON q.passage_id=p.id "
        f"WHERE p.subject=? AND IFNULL(p.archived,0)=0 AND {center_sql('p')} GROUP BY p.section", (subject,))}


def valid_pair(c: sqlite3.Connection, s1: str, s2: str) -> bool:
    """Har qanday ikki xil fan juftligi — ikkalasida ham yetarli savol bo‘lsa."""
    counts = subject_counts(c, "dtm")
    return bool(s1 and s2 and s1 != s2 and counts.get(s1, 0) >= MIN_SPEC_QUESTIONS
                and counts.get(s2, 0) >= MIN_SPEC_QUESTIONS)


def available_pairs(c: sqlite3.Connection) -> list[dict]:
    """Avval yo‘nalishlar (nomi bilan), keyin bazadagi fanlardan tuziladigan boshqa juftliklar."""
    counts = subject_counts(c, "dtm")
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
    """Kimyo va Biologiya doim; o‘qituvchi yuklagan boshqa fanlar — kamida 10 ta sertifikat/umumiy savol bo‘lsa."""
    counts = subject_counts(c, "cert")
    extra = sorted(s for s, n in counts.items() if n >= 10 and s not in SUBJECT_MOCK_SUBJECTS and s != CEFR_SUBJECT)
    return SUBJECT_MOCK_SUBJECTS + extra


def sat_available(c: sqlite3.Connection) -> bool:
    counts = subject_counts(c, "sat")
    return all(counts.get(subject, 0) >= 2 * n for _, subject, n, _ in SAT.values())


def sat_score(correct: int, total: int) -> int:
    """Bitta bo‘limning taxminiy 200–800 bali, 10 ga karrali."""
    return round(sertifikat.scale(SAT_SCALE, correct / total) / 10) * 10 if total else 200


def ielts_available(c: sqlite3.Connection) -> bool:
    pc = passage_counts(c)
    return bool(pc.get("listening") and pc.get("reading"))


def formats(c: sqlite3.Connection) -> dict:
    counts = subject_counts(c)
    cert = subject_counts(c, "cert")
    dtm_counts = subject_counts(c, "dtm")
    pc = passage_counts(c)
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
            "parts": [
                {"value": "full", "label": "To‘liq DTM", "questions": 90, "duration": DTM_DURATION, "max_score": 189},
                {"value": "majburiy", "label": "Faqat majburiy fanlar", "questions": 30,
                 "duration": DTM_PART_DURATION["majburiy"], "max_score": 33},
                {"value": "fan", "label": "Bitta fan", "questions": DTM_SINGLE[0],
                 "duration": DTM_PART_DURATION["fan"], "max_score": round(DTM_SINGLE[0] * DTM_SINGLE[1], 1)},
                {"value": "ikki", "label": "Ikki fan", "questions": sum(n for n, _ in SPEC_BLOCKS),
                 "duration": DTM_PART_DURATION["ikki"], "max_score": round(sum(n * w for n, w in SPEC_BLOCKS), 1)},
            ],
            "single_subjects": [{"value": s, "label": label(s), "sections": spets.layout(s, DTM_SINGLE[0])}
                                for s, n in sorted(dtm_counts.items(), key=lambda x: (x[0] == CEFR_SUBJECT, x[0]))
                                if n >= MIN_SPEC_QUESTIONS],
        },
        "daraja": {"langs": [daraja.formats(s) for s in daraja.IMTIHON]},
        "cefr": {
            "langs": [{"value": s, "skills": sertifikat.SKILLS[s], "duration": duration_for("cefr"),
                       "available": bool(passage_counts(c, s).get("listening"))} for s in sertifikat.SKILLS if s not in daraja.IMTIHON],
            "title": "Multilevel (Ingliz tili)",
            "duration": duration_for("cefr", [
                {"section": "listening", "question_ids": [0] * min(CEFR_SECTION_COUNT, pc.get("listening", 0))},
                {"section": "reading", "question_ids": [0] * min(CEFR_SECTION_COUNT, pc.get("reading", 0))}])
            if pc.get("listening") or pc.get("reading") else CEFR_DURATION,
            "questions": CEFR_COUNT,
            "writing": True,
            "sections": ([x for x in ("Listening", "Reading") if pc.get(x.lower())]
                         if pc.get("listening") or pc.get("reading") else ["Reading · Grammar"]) + ["Writing"],
            "listening": pc.get("listening", 0), "reading": pc.get("reading", 0),
            "levels": ML_LEVELS,
            "available": counts.get(CEFR_SUBJECT, 0) >= 5,
        },
        "ielts": {
            "title": "IELTS",
            "sections": ["Listening", "Reading", "Writing"],
            "listening": pc.get("listening", 0), "reading": pc.get("reading", 0),
            "modules": [{"value": k, "label": v} for k, v in IELTS_MODULES.items()],
            "duration": duration_for("ielts", [
                {"section": "listening", "question_ids": [0] * min(IELTS_FULL, pc.get("listening", 0))},
                {"section": "reading", "question_ids": [0] * min(IELTS_FULL, pc.get("reading", 0))}]),
            "available": bool(pc.get("listening") and pc.get("reading")),
        },
        "sat": {
            "available": sat_available(c), "duration": duration_for("sat"),
            "parts": [{"value": p, "name": name, "questions": 2 * n, "minutes": 2 * m} for p, (name, _, n, m) in SAT.items()],
        },
        "olimp": {
            "questions": sum(n for _, n in OLIMP_STAGES), "duration": OLIMP_MINUTES, "max_score": sum(b * n for b, n in OLIMP_STAGES),
            "stages": [{"ball": b, "count": n} for b, n in OLIMP_STAGES], "subjects": list(OLIMP),
        },
        "maktab": [{"value": k, "name": name, "duration": minutes, "questions": sum(sum(n) for *_, n in blocks),
                    "blocks": [{"name": b, "count": sum(n)} for b, _, n in blocks]} for k, (name, minutes, blocks) in MAKTAB.items()],
        "dastur": {"langs": list(bank_it.BY_LANG), "questions": sum(DASTUR), "duration": DASTUR_MINUTES},
        "prava": {"questions": sum(PRAVA.values()), "pass": PRAVA_PASS, "duration": PRAVA_MINUTES, "topics": list(PRAVA), "topic_questions": PRAVA_TOPIC, "signs": bank_prava.signs()},
        "subject": {
            "title": "Fan sertifikati (Milliy sertifikat uslubida)",
            "duration": SUBJECT_MOCK_DURATION,
            "questions": SUBJECT_MOCK_COUNT,
            "subjects": [
                {"value": s, "label": label(s), "available": cert.get(s, 0) >= 5, "duration": duration_for("subject", subject=s),
                 "sections": [{"name": name, "count": n} for name, _, n in sertifikat.FANLAR.get(s, (0, []))[1]]
                 or [{"name": "Test", "count": SUBJECT_MOCK_COUNT}], "parts": sertifikat.bolimlar(s)}
                for s in subject_mock_subjects(c)
            ],
            "grades": ["A+", "A", "B+", "B", "C+", "C"],
        },
    }


def _sample(c: sqlite3.Connection, subject: str, n: int, exclude: set, source: str | None = None,
            pool: str | None = None, profile: str | None = None) -> list[int]:
    """Fan bo‘yicha savollar, rasmiy dastur (spets.PROFILES) bo‘limlari ulushida. source berilsa — avval shu yuklangan
    to‘plamdan, yetmasa bazadan to‘ldiradi."""
    rows = c.execute(f"SELECT id, IFNULL(source,''), IFNULL(topic,''), prompt FROM questions WHERE subject=? AND passage_id IS NULL "
                     f"AND {pool_sql(pool)} AND {center_sql()} AND {open_sql()} ORDER BY id", (subject,)).fetchall()
    pool = [r[0] for r in rows if r[0] not in exclude and source and r[1] == source]
    rest = [(r[0], r[2]) for r in rows if r[0] not in exclude and r[0] not in set(pool)]
    picked = spets.fresh(pool, n)
    if len(picked) < n:
        picked += spets.pick(rest, n - len(picked), profile, subject)
    random.shuffle(picked)
    # o‘qish savollari oxirida va bitta matnniki yonma-yon: o‘quvchi matnni qayta-qayta o‘qimasin
    text = {r[0]: r[3] for r in rows if r[2] in READING_TOPICS}
    picked.sort(key=lambda i: text.get(i, ""))
    exclude.update(picked)
    return picked


def own_test(c: sqlite3.Connection, subject: str | None, source: str | None) -> dict[int, float]:
    """O‘qituvchi ball qo‘yib tuzgan to‘plam: {savol id: ball}. Bali yozilmagan savol — rasmiy 3,1.
    To‘plamda bironta ham ball bo‘lmasa bo‘sh: u oddiy to‘plam, 30 tagacha bazadan to‘ldiriladi."""
    rows = c.execute(f"SELECT id, ball FROM questions WHERE subject=? AND source=? AND passage_id IS NULL AND {pool_sql('dtm')} "
                     f"AND {center_sql()} AND {open_sql()} ORDER BY id", (subject, source)).fetchall() if source else []
    return {r[0]: r[1] or DTM_SINGLE[1] for r in rows} if any(r[1] for r in rows) else {}


def passage_questions(c: sqlite3.Connection, pid: int) -> list[int]:
    return [r[0] for r in c.execute("SELECT id FROM questions WHERE passage_id=? ORDER BY id", (pid,))]


def _sample_parts(c: sqlite3.Connection, subject: str, section: str, level: str | None = None) -> list[int]:
    """Sertifikat tuzilishi: bo‘limning har qismidan bittadan matn yoki topshiriq, o‘quvchi ko‘rmagani birinchi."""
    parts: dict = {}
    for r in c.execute("SELECT id, part FROM passages WHERE subject=? AND section=? AND IFNULL(part,'')<>'' "
                       f"AND IFNULL(archived,0)=0 AND {center_sql()} AND CASE WHEN source=? THEN level ELSE '' END=? ORDER BY part, id",
                       (subject, section, daraja.SOURCE, level or "")).fetchall():
        if (ids := passage_questions(c, r[0])):
            parts.setdefault(r[1], []).append(ids)
    return [q for variants in parts.values() for q in spets.fresh(variants, 1, lambda ids: ids[0])[0]]


def _sample_passages(c: sqlite3.Connection, subject: str, section: str, target: int,
                     source: str | None = None) -> list[int]:
    """Butun matnlarni (savollari bilan) tanlaydi, savollar soni target ga yetguncha. Tartib — osondan qiyinga."""
    ps = [dict(r) for r in c.execute(
        "SELECT id, level, IFNULL(source,'') AS source FROM passages WHERE subject=? AND section=? AND IFNULL(archived,0)=0 "
        f"AND IFNULL(part,'')<>'L1' AND {center_sql()}",      # L1: alohida qisqa gaplar, faqat Multilevel 1-qismi
        (subject, section))]
    ps = [(p, ids) for p in ps if (ids := passage_questions(c, p["id"]))]
    ps = spets.fresh(ps, len(ps), lambda x: x[1][0])
    ps.sort(key=lambda x: 0 if source and x[0]["source"] == source else 1)
    picked, n = [], 0
    for p, qids in ps:
        picked.append((p["level"] or "", p["id"], qids))
        n += len(qids)
        if n >= target:
            break
    picked.sort()
    return [q for _, _, qids in picked for q in qids]


def make_variant(c: sqlite3.Connection, blocks: list[dict]) -> dict:
    """Har bir o‘quvchiga alohida variant: savollar tartibi + har savol variantlari aralashtiriladi."""
    ids = [q for b in blocks for q in b["question_ids"]]
    n_opts = {}
    if ids:
        rows = c.execute(f"SELECT id, options, passage_id FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall()
        shared = Counter((r[2], r[1]) for r in rows if r[2])
        for r in rows:
            opts = json.loads(r[1])
            # TRUE/FALSE/NOT GIVEN va bitta matnning umumiy javoblar ro‘yxati — hamma savolda bir xil tartibda
            n_opts[r[0]] = 0 if {o.upper() for o in opts} in FIXED_ORDER or shared[(r[2], r[1])] > 1 else len(opts)
    perm = {}
    for qid in ids:
        if n_opts.get(qid, 4) < 2:      # bo‘sh joy to‘ldirish / TFNG savoli — aralashtirilmaydi
            continue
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


def _sat_modules(c: sqlite3.Connection, part: str, used: set, source: str | None) -> list[dict]:
    """Bo‘limning ikki moduli: mavzu va qiyinlik ikkalasida teng. Matn savollari bo‘limma-bo‘lim, Math osondan qiyinga."""
    name, subject, n, _ = SAT[part]
    if source in bank_dtm.PLATFORM_SOURCES:      # o‘z bazamiz to‘plam emas: bo‘limlar ulushi saqlansin
        source = None
    ids = _sample(c, subject, 2 * n, used, source, "sat", "sat")
    if len(ids) < 2 * n:
        raise ValueError(f"SAT {name} uchun bazada savollar yetarli emas")
    order = [sec for sec, _, _ in spets.PROFILES["sat", subject]] + [None]      # None — o‘qituvchi o‘z mavzusi bilan qo‘shgan savol
    info = {r[0]: (order.index(spets.section("sat", subject, r[1])), r[2] or 0) for r in c.execute(
        f"SELECT id, topic, difficulty FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids)}
    ids.sort(key=info.get)
    modules = ids[::2], ids[1::2]
    if part == "math":
        for m in modules:
            m.sort(key=lambda i: info[i][1])
    return [{"name": f"{name}, {i}-modul", "subject": subject, "section": part, "weight": 1.0, "question_ids": m}
            for i, m in enumerate(modules, 1)]


def _by_stage(c: sqlite3.Connection, subject: str, pool: str, counts, topic: str | None = None) -> list[list[int]]:
    """Osondan qiyinga: har bosqichdan so‘ralgancha savol. Qiyinlik mock natijasidan qayta hisoblansa ham savol o‘z bosqichida qoladi (base_difficulty)."""
    rows = c.execute(f"SELECT id, IFNULL(IFNULL(base_difficulty, difficulty), 0) FROM questions WHERE subject=? AND (? IS NULL OR topic=?) "
                     f"AND passage_id IS NULL AND {pool_sql(pool)} AND {center_sql()} AND {open_sql()}", (subject, topic, topic)).fetchall()
    out = []
    for n, low, high in zip(counts, STAGE_FROM, (*STAGE_FROM[1:], 99)):
        out.append(spets.fresh([q for q, d in rows if low <= d < high], n))
        if len(out[-1]) < n:
            raise ValueError(f"{label(subject)}: bu imtihon uchun savollar yetarli emas")
    return out


def _olimp_block(c: sqlite3.Connection, subject: str | None) -> dict:
    if subject not in OLIMP:
        raise ValueError("Olimpiada fanini tanlang")
    stages = _by_stage(c, subject, "olimp", [n for _, n in OLIMP_STAGES])
    balls = {q: ball for (ball, _), ids in zip(OLIMP_STAGES, stages) for q in ids}
    return {"name": label(subject), "subject": subject, "weight": 1.0, "question_ids": list(balls), "balls": {str(q): b for q, b in balls.items()}}


def subject_parts(subject: str | None) -> dict:
    return {p["part"]: p for p in sertifikat.bolimlar(subject or "")}


def build_blocks(c: sqlite3.Connection, kind: str, pair: str | None, subject: str | None,
                 source: str | None = None, part: str = "full") -> list[dict]:
    used: set = set()
    if kind == "dtm" and part not in DTM_PARTS:
        part = "full"
    if kind not in ("ielts", "cefr", "dtm", "daraja", "sat") and not (kind == "subject" and not source and part in subject_parts(subject)):
        part = "full"
    if kind == "daraja":
        if not daraja.bor(subject, pair):
            raise ValueError("Bu daraja uchun savollar hali yo‘q")
        names = dict(zip(daraja.MODULES, sertifikat.SKILLS[subject]))
        return [{"name": names[m], "subject": subject, "section": m, "weight": 1.0, "question_ids": ids}
                for m in daraja.modules(subject, pair) if part in ("full", m) and (ids := _sample_parts(c, subject, m, pair))]
    if kind == "sat":
        return [b for p in SAT if part in ("full", p) for b in _sat_modules(c, p, used, source)]
    if kind == "olimp":
        return [_olimp_block(c, subject)]
    if kind == "dastur":
        if subject not in bank_it.BY_LANG:
            raise ValueError("Dasturlash tilini tanlang")
        ids = [q for stage in _by_stage(c, bank_it.SUBJECT, "dastur", DASTUR, subject) for q in stage]
        return [{"name": subject, "subject": bank_it.SUBJECT, "weight": 1.0, "question_ids": ids}]
    if kind == "prava":
        if subject != PRAVA_EXAM and subject not in PRAVA:
            raise ValueError("Mavzuni tanlang")
        want = PRAVA if subject == PRAVA_EXAM else {subject: PRAVA_TOPIC}
        ids = [q for topic, n in want.items() for q in _by_stage(c, bank_prava.SUBJECT, "prava", (n, 0, 0), topic)[0]]
        random.shuffle(ids)
        return [{"name": bank_prava.SUBJECT, "subject": bank_prava.SUBJECT, "weight": 1.0, "question_ids": ids}]
    if kind == "maktab":
        if subject not in MAKTAB:
            raise ValueError("Maktab va bosqichni tanlang")
        return [{"name": name, "subject": s, "weight": 1.0, "question_ids": [q for ids in _by_stage(c, s, "maktab", counts) for q in ids]}
                for name, s, counts in MAKTAB[subject][2]]
    if part == "writing":        # faqat Writing — test savollari yo‘q
        return []
    if kind == "dtm" and part == "majburiy":
        blocks = [{"name": label(subj, True), "subject": subj, "weight": w, "question_ids": _sample(c, subj, n, used, source, "dtm", "majburiy")}
                  for subj, n, w in MANDATORY]
    elif kind == "dtm" and part == "fan" and (balls := own_test(c, subject, source)):
        # ballar urinish ichida saqlanadi: o‘qituvchi keyin o‘zgartirsa ham boshlangan va topshirilgan ishlar buzilmaydi
        ids = list(balls)
        random.shuffle(ids)
        blocks = [{"name": label(subject), "subject": subject, "weight": 1.0, "question_ids": ids,
                   "balls": {str(i): b for i, b in balls.items()}}]
    elif kind == "dtm" and part == "fan":
        counts = subject_counts(c, "dtm")
        if not subject or counts.get(subject, 0) < MIN_SPEC_QUESTIONS:
            raise ValueError("Bu fan bo‘yicha DTM savollari yetarli emas (kamida 10 ta kerak)")
        n, w = DTM_SINGLE
        blocks = [{"name": label(subject), "subject": subject, "weight": w,
                   "question_ids": _sample(c, subject, n, used, source, "dtm", "dtm")}]
    elif kind == "dtm":
        if not pair or "|" not in pair:
            raise ValueError("Fan juftligini tanlang")
        s1, s2 = pair.split("|", 1)
        if not valid_pair(c, s1, s2):
            raise ValueError("Bu fan juftligi uchun savollar yetarli emas (har fanda kamida 10 ta kerak)")
        blocks = []
        for subj, n, w in MANDATORY if part == "full" else ():
            blocks.append({"name": label(subj, True), "subject": subj, "weight": w,
                           "question_ids": _sample(c, subj, n, used, source, "dtm", "majburiy")})
        for (n, w), subj, title in zip(SPEC_BLOCKS, (s1, s2), ("1-mutaxassislik", "2-mutaxassislik")):
            blocks.append({"name": f"{label(subj)} ({title})", "subject": subj, "weight": w,
                           "question_ids": _sample(c, subj, n, used, source, "dtm", "dtm")})
    elif kind == "ielts":
        L = _sample_passages(c, CEFR_SUBJECT, "listening", IELTS_FULL, source) if part in ("full", "listening") else []
        R = _sample_passages(c, CEFR_SUBJECT, "reading", IELTS_FULL, source) if part in ("full", "reading") else []
        need = {"full": "Listening va Reading", "listening": "Listening", "reading": "Reading"}[part]
        if (part != "reading" and not L) or (part != "listening" and not R):
            raise ValueError(f"IELTS uchun bazada {need} matnlari kerak")
        blocks = [b for b in (
            {"name": "Listening", "subject": CEFR_SUBJECT, "section": "listening", "weight": 1.0, "question_ids": L},
            {"name": "Reading", "subject": CEFR_SUBJECT, "section": "reading", "weight": 1.0, "question_ids": R})
            if b["question_ids"]]
    elif kind == "cefr" and (part != "full" or any(passage_counts(c, subject or CEFR_SUBJECT).values())):
        lang = subject or CEFR_SUBJECT
        blocks = []
        for name, sec in zip(sertifikat.SKILLS[lang], ("listening", "reading")):
            if part in ("full", sec):
                ids = ([] if source else _sample_parts(c, lang, sec)) or _sample_passages(c, lang, sec, CEFR_SECTION_COUNT, source)
                if not ids and part != "full":
                    raise ValueError(f"Multilevel {PART_LABEL[part]} uchun bazada matnlar hali yo‘q")
                if ids:
                    blocks.append({"name": name, "subject": lang, "section": sec, "weight": 1.0, "question_ids": ids})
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
        if subject in sertifikat.FANLAR and not source:
            blocks = [{"name": name, "subject": subject, "section": sec, "weight": 1.0,
                       "question_ids": _sample(c, subject, n, used, None, "cert", "cert") if sec == "yopiq" else _sample_parts(c, subject, sec)}
                      for name, sec, n in sertifikat.FANLAR[subject][1] if sec != "yozma" and (part == "full" or sec in sertifikat.BOLIM[part][1])]
        else:
            blocks = [{"name": label(subject), "subject": subject, "weight": 1.0,
                       "question_ids": _sample(c, subject, SUBJECT_MOCK_COUNT, used, source, "cert", "cert")}]
    else:
        raise ValueError("Noma’lum imtihon turi")
    if not any(b["question_ids"] for b in blocks):
        raise ValueError("Bu imtihon uchun savollar bazada yo‘q")
    return blocks


def duration_for(kind: str, blocks: list[dict] | None = None, part: str = "full", subject: str | None = None,
                 level: str | None = None) -> int:
    """Daqiqalarda. subject — rasmiy tuzilishdagi fan sertifikati (bloklar hali tuzilmagan bo‘lsa). IELTS/CEFR — bo‘limlar savollari soniga qarab (to‘liq IELTS = 30 + 60 + 60).
    Bitta bo‘lim (part) tanlansa — faqat o‘sha bo‘lim vaqti."""
    if kind == "daraja":
        return daraja.minutes(subject, level, part)
    if kind == "sat":
        return sum(2 * m for p, (_, _, _, m) in SAT.items() if part in ("full", p))
    if kind == "ielts":
        n = {b.get("section"): len(b["question_ids"]) for b in (blocks or [])}
        L = max(10, round(30 * n.get("listening", IELTS_FULL) / IELTS_FULL))
        R = max(20, round(60 * n.get("reading", IELTS_FULL) / IELTS_FULL))
        return {"listening": L, "reading": R, "writing": 60}.get(part, L + R + 60)
    if kind == "subject":
        subject = blocks[0]["subject"] if blocks and blocks[0].get("section") else subject
        return subject_parts(subject).get(part, {}).get("minutes") or (sertifikat.FANLAR[subject][0] if subject in sertifikat.FANLAR else SUBJECT_MOCK_DURATION)
    if kind == "cefr" and (not blocks or any(b.get("section") for b in blocks)):
        # Multilevel: Listening 45 daq / 35 savol (10 daqiqasi javoblarni ko‘chirishga), Reading 60 daq / 35 savol, Writing 60 daq
        n = {b.get("section"): len(b["question_ids"]) for b in (blocks or [])}
        d = {"listening": max(10, round(n.get("listening", CEFR_SECTION_COUNT) * 45 / 35)),
             "reading": max(15, round(n.get("reading", CEFR_SECTION_COUNT) * 60 / 35)), "writing": 60}
        if part != "full":
            return d[part]
        return sum(d[s] for s in ("listening", "reading") if not blocks or n.get(s)) + 60
    if kind == "dtm" and part in DTM_PART_DURATION:
        return DTM_PART_DURATION[part]
    if kind == "maktab":
        return MAKTAB[subject][1]
    if kind == "prava":
        return PRAVA_MINUTES if subject == PRAVA_EXAM else PRAVA_TOPIC
    return {"dtm": DTM_DURATION, "cefr": CEFR_DURATION, "quiz": 10, "olimp": OLIMP_MINUTES, "dastur": DASTUR_MINUTES}[kind]      # quiz: botdagi savolga 1 daqiqa


def title_for(kind: str, pair: str | None, subject: str | None, part: str = "full") -> str:
    if kind == "dtm" and part == "majburiy":
        return "DTM · Majburiy fanlar"
    if kind == "dtm" and part == "fan" and subject:
        return f"DTM · {label(subject)}"
    if kind == "dtm" and part == "ikki" and pair:
        return "DTM · " + " + ".join(label(s) for s in pair.split("|", 1))
    if kind == "daraja":
        name = dict(zip(daraja.MODULES, sertifikat.SKILLS[subject])).get(part)
        return daraja.titles(subject, pair) + (f" · {name}" if name else "")
    if kind == "sat" and part in SAT:
        return f"SAT · {SAT[part][0]}"
    base = _title(kind, pair, subject)
    if kind == "subject" and part in subject_parts(subject):
        return f"{base} · {subject_parts(subject)[part]['name']}"
    return base + (f" · {PART_LABEL[part]}" if kind in ("ielts", "cefr") and part in PART_LABEL and part != "full" else "")


def _title(kind: str, pair: str | None, subject: str | None) -> str:
    if kind == "dtm" and pair:
        a, b = pair.split("|", 1)
        return f"DTM mock · {label(a)} + {label(b)}"
    if kind == "cefr":
        return f"Multilevel · {subject or CEFR_SUBJECT}"
    if kind == "ielts":
        return f"IELTS · {IELTS_MODULES.get(subject or 'academic', 'Academic')}"
    if kind == "subject" and subject:
        return f"Sertifikat · {label(subject)}"
    if kind == "olimp" and subject:
        return f"Olimpiada · {label(subject)}"
    if kind == "dastur" and subject:
        return f"Dasturlash · {subject}"
    if kind == "prava":
        return "Prava · sinov imtihoni" if subject == PRAVA_EXAM else f"Prava · {subject}"
    if kind == "maktab" and subject in MAKTAB:
        return MAKTAB[subject][0]
    return KIND_LABEL.get(kind, kind)


def prava_text() -> str:
    return (f"🚗 Prava: haydovchilik guvohnomasi testiga tayyorlov\n\nSinov imtihoni: {sum(PRAVA.values())} savol, {PRAVA_MINUTES} daqiqa, kamida {PRAVA_PASS} tasi to‘g‘ri bo‘lsin.\n\n"
            "Mavzular:\n" + "\n".join(f"▫️ {x}" for x in PRAVA) + "\n\nSavollarni o‘zimiz Yo‘l harakati qoidalari asosida tuzganmiz, rasmiy bilet emas.")


def cefr_level(percent: float) -> str:
    """0–100 % natijani 75 ballik Multilevel shkalasiga o‘tkazib, taxminiy darajani beradi
    (B1 ≥ 38, B2 ≥ 51, C1 ≥ 65; undan past — «B1 dan past»)."""
    s = round(percent * 0.75, 1)
    if s >= 65:
        return "C1"
    if s >= 51:
        return "B2"
    if s >= 38:
        return "B1"
    return "B1 dan past"


def olimp_medal(percent: float) -> str:
    return next((name for low, name in ((85, "Oltin"), (70, "Kumush"), (50, "Bronza")) if percent >= low), "Ishtirokchi")


def cert_grade(percent: float) -> str:
    """Milliy sertifikat uslubidagi taxminiy daraja (75 ballik shkala)."""
    s = round(percent * 0.75, 1)
    for limit, g in ((70, "A+"), (65, "A"), (60, "B+"), (55, "B"), (50, "C+"), (46, "C")):
        if s >= limit:
            return g
    return "Sertifikatsiz"


CERT_FULL = 65      # Milliy sertifikatda foiz shu ballga nisbatan: 57,72 ball — 88,8 %


def foiz(kind: str, percent: float | None) -> float | None:
    """Ekrandagi foiz. Fan sertifikatida rasmiy usulda (ball / 65, ko‘pi bilan 100), boshqa imtihonlarda bazadagi foizning o‘zi."""
    if kind != "subject" or percent is None:
        return percent
    return min(100.0, round(percent * 0.75 / CERT_FULL * 100, 1))


def varaqa(test: float | None, yozma: float | None) -> dict:
    """Milliy sertifikatdagi qatorlar: umumiy ball — test va yozma ish ballarining o‘rtachasi (bittasi bo‘lsa — o‘sha)."""
    balls = [x for x in (test, yozma) if x is not None]
    ball = sum(balls) / len(balls)
    percent = sertifikat.percent(ball)
    return {"ball": round(ball, 2), "foiz": foiz("subject", percent), "daraja": cert_grade(percent), "test": test, "yozma": yozma}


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
        key = {r[0]: (r[1], r[2]) for r in c.execute(
            f"SELECT id, answer, IFNULL(qtype,'mcq') FROM questions WHERE id IN ({','.join('?' * len(all_ids))})", all_ids)}
    breakdown, detail = [], {}
    score = max_score = 0.0
    correct_total = 0
    for b in blocks:
        ok = 0
        got, balls = 0.0, b.get("balls") or {}
        for qid in b["question_ids"]:
            order = perm.get(str(qid))
            chosen = answers.get(str(qid))
            right, qtype = key.get(qid, (None, "mcq"))
            if qtype == "text":
                is_ok = right is not None and (number_ok if kind == "sat" else text_ok)(chosen, right)
                shown = right.replace("|", " / ") if right else None
            else:
                is_ok = right is not None and chosen is not None and from_display(chosen, order) == right
                shown = to_display(right, order)
            ok += is_ok
            got += is_ok * balls.get(str(qid), b["weight"])
            detail[str(qid)] = {"chosen": chosen, "correct": shown, "is_correct": is_ok}
        total = len(b["question_ids"])
        bs = round(got, 2)
        bm = round(sum(balls.get(str(i), b["weight"]) for i in b["question_ids"]), 2)
        entry = {"name": b["name"], "subject": b["subject"], "weight": b["weight"],
                 "correct": ok, "total": total, "score": bs, "max": bm}
        if b.get("section"):
            entry["section"] = b["section"]
        if kind == "ielts":
            entry["band"] = ielts_band(b.get("section", "reading"), ok, total)
        if kind == "cefr" and b.get("section"):
            entry["ball"] = sertifikat.skill_ball(ok, total)
        breakdown.append(entry)
        score += bs
        max_score += bm
        correct_total += ok
    score, max_score = round(score, 2), round(max_score, 2)
    percent = round(score / max_score * 100, 1) if max_score else 0.0
    if kind == "ielts":
        overall = ielts_overall([e.get("band") for e in breakdown])
        return {"score": overall, "max_score": 9.0, "percent": round(overall / 9 * 100, 1), "level": str(overall),
                "correct": correct_total, "total": len(all_ids), "breakdown": breakdown, "detail": detail,
                "mcq_percent": percent}
    if kind == "sat":
        out = []
        for p, (name, subject, _, _) in SAT.items():
            mods = [e for e in breakdown if e["section"] == p]
            if mods:
                ok, total = (sum(e[k] for e in mods) for k in ("correct", "total"))
                out.append({"name": name, "subject": subject, "section": p, "weight": 1.0, "correct": ok, "total": total,
                            "score": sat_score(ok, total), "max": 800})
        score, low = sum(e["score"] for e in out), 200 * len(out)
        return {"score": score, "max_score": 4 * low, "percent": round((score - low) / (3 * low) * 100, 1), "level": None,
                "correct": correct_total, "total": len(all_ids), "breakdown": out, "detail": detail}
    if kind == "cefr":
        balls = [e["ball"] for e in breakdown if "ball" in e]
        if balls:        # har bir ko‘nikma teng ulushda, 75 ballik shkalada
            percent = sertifikat.percent(sum(balls) / len(balls))
        level = cefr_level(percent)
    elif kind == "subject":
        level = cert_grade(percent)
    elif kind == "olimp":
        level = olimp_medal(percent)
    elif kind == "prava" and len(all_ids) == sum(PRAVA.values()):
        level = "O‘tdi" if correct_total >= PRAVA_PASS else "O‘tmadi"
    else:
        level = dtm_band(score, max_score)
    return {"score": score, "max_score": max_score, "percent": percent, "level": level,
            "correct": correct_total, "total": len(all_ids), "breakdown": breakdown, "detail": detail}
