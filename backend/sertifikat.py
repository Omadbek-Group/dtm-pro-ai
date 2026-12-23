"""Sertifikat imtihonlari: rasmiy tuzilish, 75 ballik hisob va o‘zimiz yozgan topshiriqlar banki (sert/*.txt, yozma.py).

Fanlar tuzilishi: BMBA test spetsifikatsiyalari (gov.uz/oz/uzbmb/sections/view/49468). Tillar: «Ko‘p darajali» (Multilevel) formati.
Rasmiy natija barcha ishtirokchilar javobi bilan standartlashadi, bu yerdagi ball esa taxmin.
"""
import os
import re

import autograde
import bank_dtm
import english
import spets
import yozma

SOURCE = "DTM PRO: sertifikat formati"
LANG_CODE = {"Ingliz tili": "en", "Nemis tili": "de", "Xitoy tili": "zh"}
SKILLS = {"Ingliz tili": ("Listening", "Reading", "Writing", "Speaking"),
          "Nemis tili": ("Hören", "Lesen", "Schreiben", "Sprechen"),
          "Xitoy tili": ("听力 (Listening)", "阅读 (Reading)", "写作 (Writing)", "口语 (Speaking)")}

# fan: (daqiqa, [(blok nomi, savollar turi, topshiriqlar soni)]); «yopiq» — oddiy test, qolganlari passages.section
FANLAR = {
    "Ona tili": (180, [("Test (1–17)", "yopiq", 17), ("O‘qish savodxonligi (18–32)", "reading", 15),
                       ("Moslashtirish (33–35)", "moslash", 3), ("Lingvistik va badiiy tahlil (36–44)", "ochiq", 9),
                       ("Esse (45)", "yozma", 1)]),
    "Matematika": (150, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Ochiq savollar (36–45)", "ochiq", 10)]),
    "Fizika": (150, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Ochiq savollar (36–45)", "ochiq", 10)]),
    "Tarix": (90, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Ochiq savollar (36–45)", "ochiq", 10)]),
    "Kimyo": (180, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Qisqa javob (36–40)", "ochiq", 5),
                    ("Yozma masalalar (41–43)", "yozma", 3)]),
    "Biologiya": (180, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Qisqa javob (36–40)", "ochiq", 5),
                        ("Yozma masalalar (41–43)", "yozma", 3)]),
}
FILES = {"ona": "Ona tili", "matem": "Matematika", "fizika": "Fizika", "tarix": "Tarix", "kimyo": "Kimyo", "bio": "Biologiya",
         "en": "Ingliz tili", "de": "Nemis tili", "zh": "Xitoy tili"}
TF = {"en": ("TRUE", "FALSE", "NOT GIVEN"), "de": ("richtig", "falsch", "nicht im Text"), "zh": ("对", "错", "没提到")}

# (xom ball, 75 lik ball) nuqtalari, orasi chiziqli. Multilevel: 35 savoldan to‘g‘ri javoblar; Writing 36 ballik; esse 24 ballik
LR75 = ((0, 0), (10, 38), (18, 51), (28, 65), (35, 75))
WRITING75 = ((0, 0), (12, 33), (18, 45), (24, 57), (30, 66), (36, 75))
ESSE75 = ((0, 0), (12, 51), (23, 73), (24, 75))


def scale(points, x: float) -> float:
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return round(y0 + (y1 - y0) * (max(x, x0) - x0) / (x1 - x0), 1)
    return float(points[-1][1])


def skill_ball(correct: int, total: int) -> float:
    return scale(LR75, correct / total * 35) if total else 0.0


def percent(ball: float) -> float:
    """Bazada natija foizda turadi: 75 ball = 100 %."""
    return round(ball / 0.75, 2)


def written_ball(subject: str, tasks: list[dict], scores: dict) -> float:
    """scores — {topshiriq kaliti: 0–100}. Til Writing’i va esse jadval bo‘yicha, masalalar to‘g‘ridan-to‘g‘ri 75 ballda."""
    if subject in LANG_CODE:
        weights = sum(t.get("weight", 1) for t in tasks) or 1
        return scale(WRITING75, 36 * sum(scores.get(t["key"], 0) * t.get("weight", 1) for t in tasks) / weights / 100)
    raw = sum(scores.get(t["key"], 0) / 100 * t["max"] for t in tasks)
    return scale(ESSE75, raw) if subject == "Ona tili" else round(raw, 1)


def writing_tasks(subject: str) -> list[dict]:
    """Yozma qism topshiriqlari; o‘quvchi avval olmaganlari birinchi navbatda (spets.fresh)."""
    if subject == "Ingliz tili":
        s = spets.fresh(english.MULTILEVEL_SITUATIONS, 1, lambda x: english.multilevel_tasks(x, "-")[0]["prompt"])[0]
        e = spets.fresh(english.MULTILEVEL_TASK2, 1, lambda x: english.multilevel_tasks(s, x)[2]["prompt"])[0]
        return english.multilevel_tasks(s, e)
    if subject in yozma.TILLAR:
        t = yozma.TILLAR[subject]
        s = spets.fresh(t["situations"], 1, lambda x: f"{x[0]}\n\n{x[1]} {t['ends'][0]}")[0]
        e = spets.fresh(t["essays"], 1, lambda x: f"{x}\n\n{t['ends'][2]}")[0]
        prompts = (f"{s[0]}\n\n{s[1]} {t['ends'][0]}", f"{s[0]}\n\n{s[2]} {t['ends'][1]}", f"{e}\n\n{t['ends'][2]}")
        return [{"key": k, "title": title, "minutes": m, "min_words": n, "weight": w, "prompt": p} for k, title, m, n, w, p in
                zip(("t11", "t12", "t2"), t["titles"], (10, 20, 30), t["min"], english.MULTILEVEL_WEIGHTS, prompts)]
    if subject == "Ona tili":
        full = lambda x: f"{x}\n\n{yozma.ESSE_SHART}"
        return [{"key": "y45", "title": "45. Esse", "minutes": 60, "min_words": 200, "max": 24,
                 "prompt": full(spets.fresh(yozma.ESSE, 1, full)[0])}]
    out = []
    for n, (ball, items) in yozma.MASALA.get(subject, {}).items():
        prompt, keys, yechim = spets.fresh(items, 1, lambda x: x[0])[0]
        out.append({"key": f"y{n}", "title": f"{n}-topshiriq ({ball} ball)", "minutes": 25, "min_words": 0, "max": ball,
                    "prompt": prompt, "keys": keys, "yechim": yechim})
    return out


def public_tasks(tasks: list[dict]) -> list[dict]:
    """Imtihon paytida: yechim va baholash kalitlarisiz."""
    return [{k: v for k, v in t.items() if k not in ("keys", "yechim")} for t in tasks]


def auto_grade(subject: str, task: dict, text: str) -> dict | None:
    if task.get("keys"):
        return autograde.check_points(text, task["keys"])
    return autograde.analyze(text, task.get("min_words", 150), task["prompt"], LANG_CODE.get(subject, "uz"))


_NAME = re.compile(r"^(?:[^\s:]{1,14}(?: [^\s:]{1,14})?:|[\u4e00-\u9fff]{1,5}：)\s*")


def voice_chunks(body: str, limit: int = 900) -> list[str]:
    """Tinglash matni ovoz xizmati uchun: so‘zlovchi ismlarisiz, har bo‘lak limit belgidan oshmaydi."""
    out = [""]
    for line in filter(None, (_NAME.sub("", ln.strip()) for ln in body.split("\n"))):
        if out[-1] and len(out[-1]) + len(line) + 1 > limit:
            out.append("")
        out[-1] = (out[-1] + "\n" + line).strip()
    return [x for x in out if x]


def _question(line: str, answers: list[str], opts: list[str], tf: tuple) -> dict:
    prompt, sep, right = line.partition(" => ")
    if not sep:
        options, letter = bank_dtm._place(prompt, answers)
        return {"qtype": "mcq", "prompt": prompt, "options": options, "answer": letter}
    if opts:
        return {"qtype": "mcq", "prompt": prompt, "options": opts, "answer": right}
    if right in ("T", "F", "N"):
        return {"qtype": "mcq", "prompt": prompt, "options": list(tf), "answer": "ABC"["TFN".index(right)]}
    return {"qtype": "text", "prompt": prompt, "options": [], "answer": right}


def load(name: str) -> list[dict]:
    """sert/<name>.txt: «@qism | mavzu | daraja», matn, «% umumiy variant», «? savol» va «+ to‘g‘ri», «- xato» yoki «=> javob»."""
    subject, lang = FILES[name], name if name in TF else ""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sert", name + ".txt"), encoding="utf-8") as f:
        chunks = re.split(r"^@", f.read(), flags=re.M)[1:]
    out = []
    for chunk in chunks:
        head, *lines = chunk.strip().split("\n")
        part, title, *level = [x.strip() for x in head.split(" | ")]
        body, opts, raw = [], [], []
        for ln in lines:
            if ln.startswith("? "):
                raw.append((ln[2:], []))
            elif ln.startswith("% "):
                opts.append(ln[2:])
            elif raw and ln.startswith(("+ ", "- ")):
                raw[-1][1].append(ln[2:])
            else:
                body.append(ln)
        section = "listening" if part[0] == "L" else "reading" if part[0] == "R" else "moslash" if part == "33" else "ochiq"
        tf = TF[lang][:3 if section == "reading" else 2] if lang else ()
        out.append({"subject": subject, "part": part, "title": title, "level": level[0] if level else "", "section": section,
                    "body": "\n".join(body).strip(), "topic": "" if lang else title,
                    "questions": [_question(q, a, opts, tf) for q, a in raw]})
    return out
