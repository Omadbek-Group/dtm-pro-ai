"""Kirish balli: DTM natijasi + sertifikatlar va qaysi OTMga ball yetishi.

Sertifikat qoidasi: Vazirlar Mahkamasining 13.09.2025 dagi 578-son qarori (lex.uz/uz/docs/7726569), 12- va 45-bandlar:
  chet tili: B1 — maksimal ballning 75 foizi, B2 va yuqori — maksimal ball;
  umumta’lim fani: B+, B, C+, C — sertifikatdagi foizga mos ball (A va A+ — 100 %), mutaxassislik fani uchun rad etish mumkin;
  majburiy fan: istalgan daraja — maksimal ball (11), bu fandan test topshirilmaydi.
Ballar: 2026/2027 qabul natijalari, edu-talim.uz (UZBMB ma’lumoti), 24.12.2026 da oliygoh.uz bilan solishtirilgan va to‘ldirilgan. Fanlar: vazirlikning 2026/2027 fanlar majmuasi.
Tumanlar uchun maqsadli joylar va kasbiy (ijodiy) imtihonli yo‘nalishlar ro‘yxatga kiritilmagan.
"""
import json
import os
from functools import lru_cache

import exams

MIN_GRANT, MIN_CONTRACT = 68.0, 56.7      # Davlat komissiyasi belgilagan eng past ball (2026/2027)
# daraja → sertifikatdagi foizning (quyi, yuqori) chegarasi: 75 ballik shkaladagi ball / 65 (C — 46 ball — 70,77 %)
GRADES = {"A+": (100, 100), "A": (100, 100), "B+": (92.31, 100), "B": (84.62, 92.31), "C+": (76.92, 84.62), "C": (70.77, 76.92)}
LANG_LEVELS = {"B1": 75, "B2": 100, "C1": 100, "C2": 100}


def is_lang(subject: str) -> bool:
    """«Chet tili» o‘rnida topshiriladigan til (rus tili alohida mutaxassislik fani)."""
    return subject.endswith(" tili") and subject not in ("Ona tili", "Rus tili")


def clean_certs(raw: dict | None, pair: str) -> dict:
    """Faqat shu imtihon fanlariga tegishli, to‘g‘ri sertifikatlar. Xato qiymatda ValueError."""
    subjects = {*pair.split("|"), *(s for s, _, _ in exams.MANDATORY)}
    out = {}
    for s, x in (raw or {}).items():
        level = x.get("level")
        if s not in subjects or not level:
            continue
        if level not in (LANG_LEVELS if is_lang(s) else GRADES):
            raise ValueError(f"{exams.label(s)}: sertifikat darajasi noto‘g‘ri")
        out[s] = {"level": level}
        if is_lang(s) or level in ("A+", "A"):
            continue
        low, high = GRADES[level]
        p = x.get("percent")
        if p is not None and not low - 0.1 <= p <= high:
            raise ValueError(f"{exams.label(s)}: {level} darajada foiz {low:g} dan {high:g} gacha bo‘ladi")
        out[s].update(percent=p, use=x.get("use") is not False)
    return out


def spec_percent(subject: str, cert: dict | None) -> float | None:
    """Mutaxassislik fanidan maksimal ballning necha foizi beriladi; None — test topshiriladi."""
    if not cert:
        return None
    if is_lang(subject):
        return LANG_LEVELS[cert["level"]]
    if cert.get("use") is False:
        return None
    return cert.get("percent") or GRADES[cert["level"]][0]      # foiz kiritilmasa — darajaning eng past foizi


def slots(pair: str, certs: dict) -> list[dict]:
    """Imtihonning 5 bloki va sertifikat beradigan ball (None — test topshiriladi)."""
    out = [{"subject": s, "weight": w, "max": round(n * w, 2), "cert": round(n * w, 2) if s in certs else None}
           for s, n, w in exams.MANDATORY]
    for s, (n, w) in zip(pair.split("|"), exams.SPEC_BLOCKS):
        p = spec_percent(s, certs.get(s))
        out.append({"subject": s, "weight": w, "max": round(n * w, 2), "cert": None if p is None else round(n * w * p / 100, 2)})
    return out


def without_certified(blocks: list[dict], pair: str, certs: dict) -> list[dict]:
    skip = {(s["subject"], s["weight"]) for s in slots(pair, certs) if s["cert"] is not None}
    return [b for b in blocks if (b["subject"], b["weight"]) not in skip]


@lru_cache(maxsize=1)
def _data() -> dict:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "otish_ballari.json"), encoding="utf-8") as f:
        return json.load(f)


def programs(pair: str) -> list[list]:
    """[OTM, yo‘nalish, shakl, til, grant balli, kontrakt balli]; kontrakt balli kamayish tartibida."""
    a, b = ("Chet tili" if is_lang(s) else s for s in pair.split("|"))
    rows = _data()["rows"].get(f"{a}|{b}", [])
    if a == "Chet tili" and not pair.startswith("Ingliz tili"):      # ingliz tili yo‘nalishlariga faqat ingliz tilidan topshiriladi
        rows = [r for r in rows if "ingliz tili" not in r[1]]
    return rows


def otms() -> list[str]:
    return sorted({r[0] for rows in _data()["rows"].values() for r in rows})


def of_otm(otm: str) -> list[dict]:
    """Bitta OTM yo‘nalishlari: fan juftligi, shakl, til va o‘tgan qabuldagi o‘tish ballari."""
    return sorted(({"pair": pair, "name": r[1], "form": r[2], "lang": r[3], "grant": r[4], "contract": r[5]}
                   for pair, rows in _data()["rows"].items() for r in rows if r[0] == otm),
                  key=lambda x: (x["name"], x["form"], x["lang"], x["pair"]))


def program(goal: dict) -> list | None:
    """Maqsad qilib tanlangan yo‘nalish qatori; topilmasa None."""
    otm = goal["otm"].replace("univeristeti", "universiteti")      # oldin xato yozilgan nom bilan saqlangan maqsadlar
    return next((r for r in programs(goal["pair"]) if r[:4] == [otm, goal["name"], goal["form"], goal["lang"]]), None)


def fit(pair: str, latest: dict, certs: dict) -> list[dict]:
    """{(fan, majburiymi): natija} dan shu juftlik imtihonining bloklari."""
    found = [(s, latest.get((s["subject"], s["weight"] == exams.MANDATORY[0][2]))) for s in slots(pair, certs)]
    return [{"subject": s["subject"], "weight": s["weight"], "score": b["score"], "max": b["max"]} for s, b in found if b]


def pair_for(subject: str, goal: dict | None, mine: list[str]) -> str | None:
    """Qisqa testdan keyin qaysi yo‘nalishlar ko‘rsatiladi: maqsadi, keyin tanlagan fanlari, bo‘lmasa shu fanning eng ko‘p yo‘nalishli juftligi."""
    fits = lambda p: programs(p) and (not subject or subject in p.split("|"))
    own = ([goal["pair"]] if goal else []) + (["|".join(mine), "|".join(mine[::-1])] if len(mine) == 2 else [])
    for p in own:
        if fits(p):
            return p
    s = subject or (mine[0] if mine else "")
    name = "Chet tili" if is_lang(s) else s
    near = [p for p in _data()["rows"] if s and name in p.split("|")]
    if not near:
        return None
    best = max(near, key=lambda p: (p.split("|")[0] == name, len(_data()["rows"][p])))
    return best.replace("Chet tili", s if is_lang(s) else exams.FOREIGN_LANGS[0])


def goal_report(goal: dict, latest: dict, certs: dict) -> dict:
    """Maqsadgacha qancha qoldi. latest — {(fan, majburiymi): shu fandagi oxirgi DTM natijasi}; har fan o‘z bloki balliga o‘tkaziladi."""
    r, row = report(goal["pair"], fit(goal["pair"], latest, certs), certs), program(goal)
    return {"total": r["total"], "max": r["max"], "parts": r["parts"], "missing": r["missing"], "year": r["year"],
            "grant": row[4] if row else None, "contract": row[5] if row else None}


def report(pair: str, breakdown: list[dict], certs: dict, guess: bool = False) -> dict:
    """guess — qisqa test: ma’lum bo‘lmagan fanlar ma’lumlarining o‘rtacha foizi bilan olinadi va «guess» deb belgilanadi."""
    done = {(b["subject"], b["weight"]): b for b in breakdown}
    parts = []
    for s in slots(pair, certs):
        b = done.get((s["subject"], s["weight"]))
        # bazada savol kam bo‘lib blok qisqargan bo‘lsa, ball to‘liq blokka moslanadi
        test = round(b["score"] / b["max"] * s["max"], 2) if b and b["max"] else None
        parts.append({"name": exams.label(s["subject"], s["weight"] == exams.MANDATORY[0][2]), "max": s["max"], "test": test, "cert": s["cert"],
                      "score": s["cert"] if s["cert"] is not None else test or 0, "guess": False})
    known = [p for p in parts if p["test"] is not None or p["cert"] is not None]
    if guess and known:
        share = sum(p["score"] for p in known) / sum(p["max"] for p in known)
        parts = [p if p in known else {**p, "score": round(p["max"] * share, 2), "guess": True} for p in parts]
    return {"pair": pair, "total": round(sum(p["score"] for p in parts), 1), "max": round(sum(p["max"] for p in parts), 1), "parts": parts,
            "missing": [p["name"] for p in parts if p["test"] is None and p["cert"] is None],
            "certs": certs, "programs": programs(pair), "year": _data()["yil"], "min_grant": MIN_GRANT, "min_contract": MIN_CONTRACT,
            "lang_first": is_lang(pair.split("|")[0]) and pair.split("|")[0] not in certs}
