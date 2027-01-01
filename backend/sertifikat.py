"""Sertifikat imtihonlari: rasmiy tuzilish, 75 ballik hisob va o‘zimiz yozgan topshiriqlar banki (sert/*.txt, yozma.py).

Fanlar tuzilishi: BMBA test spetsifikatsiyalari (gov.uz/oz/uzbmb/sections/view/49468). Tillar: «Ko‘p darajali» (Multilevel) formati.
Rasmiy natija barcha ishtirokchilar javobi bilan standartlashadi, bu yerdagi ball esa taxmin.
"""
import hashlib
import os
import re

import autograde
import bank_dtm
import english
import spets
import yozma

SOURCE = "DTM PRO: sertifikat formati"
LANG_CODE = {"Ingliz tili": "en", "Nemis tili": "de", "Xitoy tili": "zh", "Turk tili": "tr", "Arab tili": "ar", "Koreys tili": "ko"}
SKILLS = {"Ingliz tili": ("Listening", "Reading", "Writing", "Speaking"),
          "Nemis tili": ("Hören", "Lesen", "Schreiben", "Sprechen"),
          "Xitoy tili": ("听力 (Listening)", "阅读 (Reading)", "书写 (Writing)", "口语 (Speaking)"),
          "Turk tili": ("Dinleme", "Okuma", "Yazma", "Konuşma"),
          "Arab tili": ("الاستماع (Listening)", "القراءة (Reading)", "الكتابة (Writing)", "المحادثة (Speaking)"),
          "Koreys tili": ("듣기 (Listening)", "읽기 (Reading)", "쓰기 (Writing)", "말하기 (Speaking)")}
ESSELI = {"Ona tili": (yozma.ESSE, yozma.ESSE_SHART, 100), "Rus tili": (yozma.ESSE_RUS, yozma.ESSE_SHART_RUS, 200)}   # fan: (mavzular, shart, eng kam so‘z)

# fan: (daqiqa, [(blok nomi, savollar turi, topshiriqlar soni)]); «yopiq» — oddiy test, qolganlari passages.section
FANLAR = {
    "Ona tili": (180, [("Test (1–17)", "yopiq", 17), ("O‘qish savodxonligi (18–32)", "reading", 15),
                       ("Moslashtirish (33–35)", "moslash", 3), ("Lingvistik va badiiy tahlil (36–44)", "ochiq", 9),
                       ("Esse (45)", "yozma", 1)]),
    "Rus tili": (180, [("Test (1–17)", "yopiq", 17), ("O‘qish savodxonligi (18–32)", "reading", 15),
                       ("Moslashtirish (33–35)", "moslash", 3), ("Til va adabiyot (36–44)", "ochiq", 9), ("Esse (45)", "yozma", 1)]),
    "Matematika": (150, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Ochiq savollar (36–45)", "ochiq", 10)]),
    "Fizika": (150, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Ochiq savollar (36–45)", "ochiq", 10)]),
    "Tarix": (90, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Ochiq savollar (36–45)", "ochiq", 10)]),
    "Kimyo": (180, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Qisqa javob (36–40)", "ochiq", 5),
                    ("Yozma masalalar (41–43)", "yozma", 3)]),
    "Biologiya": (180, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Qisqa javob (36–40)", "ochiq", 5),
                        ("Yozma masalalar (41–43)", "yozma", 3)]),
    "Geografiya": (150, [("Test (1–32)", "yopiq", 32), ("Moslashtirish (33–35)", "moslash", 3), ("Ochiq savollar (36–45)", "ochiq", 10)]),
    "Huquqshunoslik": (90, [("Test (1–32)", "yopiq", 32), ("Vaziyatli savollar (33–35)", "moslash", 3), ("Ochiq savollar (36–45)", "ochiq", 10)]),
}
# mashq uchun alohida qism: (nomi, savollar turlari). Rasmiy imtihonda qismlarga vaqt ajratilmagan: umumiy vaqtdan ulush (Kimyo va Biologiyada 100 + 80)
BOLIM = {"test": ("Test", ("yopiq", "moslash")), "reading": ("O‘qish savodxonligi", ("reading",)),
         "ochiq": ("Qisqa javoblar", ("ochiq",)), "writing": ("Yozma qism", ("yozma",))}
YOZMA_DAQIQA = {"Kimyo": 80, "Biologiya": 80}      # spetsifikatsiya bo‘yicha; esse uchun 60
FILES = {"ona": "Ona tili", "matem": "Matematika", "fizika": "Fizika", "tarix": "Tarix", "kimyo": "Kimyo", "bio": "Biologiya",
         "en": "Ingliz tili", "de": "Nemis tili", "zh": "Xitoy tili",
         "tr": "Turk tili", "ar": "Arab tili", "geo": "Geografiya", "huquq": "Huquqshunoslik", "rus": "Rus tili",
         "matem2": "Matematika", "fizika2": "Fizika", "tarix2": "Tarix", "kimyo2": "Kimyo", "bio2": "Biologiya", "geo2": "Geografiya", "huquq2": "Huquqshunoslik",
         "ona2": "Ona tili", "rus2": "Rus tili"}
SERT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sert")
TF = {"en": ("TRUE", "FALSE", "NOT GIVEN"), "de": ("richtig", "falsch", "nicht im Text"), "zh": ("对", "错", "没提到"),
      "tr": ("doğru", "yanlış", "metinde yok"), "ar": ("صحيح", "خطأ", "غير مذكور"), "ko": ("맞다", "틀리다", "본문에 없다")}

# (xom ball, 75 lik ball) nuqtalari, orasi chiziqli. Multilevel: 35 savoldan to‘g‘ri javoblar; Writing 16 ballik (BMBA rasmiy jadvali); esse 24 ballik
LR75 = ((0, 0), (10, 38), (18, 51), (28, 65), (35, 75))
WRITING75 = ((0, 0), (0.5, 10), (1, 14), (1.5, 17), (2, 21), (2.5, 25), (3, 28), (3.5, 31), (4, 33), (4.5, 35), (5, 37), (5.5, 38), (6, 40), (6.5, 41), (7, 43),
             (7.5, 45), (8, 47), (8.5, 48), (9, 50), (9.5, 51), (10, 53), (10.5, 55), (11, 57), (11.5, 59), (12, 61), (12.5, 62), (13, 63), (13.5, 64), (14, 65),
             (14.5, 67), (15, 69), (15.5, 72), (16, 75))
ESSE75 = ((0, 0), (12, 51), (23, 73), (24, 75))


def bolimlar(subject: str) -> list[dict]:
    """Fan sertifikatining alohida topshirsa bo‘ladigan qismlari: savollar soni va daqiqasi."""
    total, blocks = FANLAR.get(subject, (0, []))
    count = {part: sum(n for _, sec, n in blocks if sec in secs) for part, (_, secs) in BOLIM.items()}
    yozma_vaqti = YOZMA_DAQIQA.get(subject, 60)
    rest = total - (yozma_vaqti if count["writing"] else 0)
    asked = sum(count.values()) - count["writing"]
    return [{"part": p, "name": "Esse" if p == "writing" and subject in ESSELI else BOLIM[p][0], "count": n,
             "minutes": yozma_vaqti if p == "writing" else round(rest * n / asked / 5) * 5} for p, n in count.items() if n]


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
        return scale(WRITING75, 16 * sum(scores.get(t["key"], 0) * t.get("weight", 1) for t in tasks) / weights / 100)
    raw = sum(scores.get(t["key"], 0) / 100 * t["max"] for t in tasks)
    return scale(ESSE75, raw) if subject in ESSELI else round(raw, 1)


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
    if subject in ESSELI:
        items, shart, words = ESSELI[subject]
        full = lambda x: f"{x}\n\n{shart}"
        return [{"key": "y45", "title": "45. Esse", "minutes": 60, "min_words": words, "max": 24,
                 "prompt": full(spets.fresh(items, 1, full)[0])}]
    out = []
    for n, (ball, items) in yozma.MASALA.get(subject, {}).items():
        prompt, keys, yechim = spets.fresh(items, 1, lambda x: x[0])[0]
        out.append({"key": f"y{n}", "title": f"{n}-topshiriq ({ball} ball)", "minutes": 25, "min_words": 0, "max": ball,
                    "prompt": prompt, "keys": keys, "yechim": yechim})
    return out


def public_tasks(tasks: list[dict]) -> list[dict]:
    """Imtihon paytida: yechim va baholash kalitlarisiz."""
    return [{k: v for k, v in t.items() if k not in ("keys", "yechim", "mezon")} for t in tasks]


def auto_grade(subject: str, task: dict, text: str) -> dict | None:
    if task.get("keys"):
        return autograde.check_points(text, task["keys"])
    return autograde.analyze(text, task.get("min_words", 150), task["prompt"], LANG_CODE.get(subject, "ru" if subject == "Rus tili" else "uz"))


def voice_file(lang: str, text: str) -> str:
    """Oldindan yozib qo‘yilgan ovoz (sert/audio); nomi — matn xeshi, matn o‘zgarsa eski yozuv ishlatilmaydi. Yo‘q bo‘lsa — bo‘sh."""
    # zh2, ko2: 2027-yil yanvarda yangi ovozda yozilgan; brauzer eski yozuvni eslab qolgani uchun nomi ham yangi
    name = hashlib.sha1(f"{lang + '2' if lang in ('zh', 'ko') else lang}|{text}".encode()).hexdigest()[:20] + ".mp3"
    return name if os.path.isfile(os.path.join(SERT_DIR, "audio", name)) else ""


_NAME = re.compile(r"^(?:[^\s:]{1,14}(?: [^\s:]{1,14})?:|[\u4e00-\u9fff]{1,5}：)\s*")


def voice_chunks(body: str, limit: int = 900) -> list[str]:
    """Tinglash matni ovoz xizmati uchun: so‘zlovchi ismlarisiz, har bo‘lak limit belgidan oshmaydi (uzun qator gaplarga bo‘linadi)."""
    out = [""]
    for line in filter(None, (_NAME.sub("", ln.strip()) for ln in body.split("\n"))):
        for n, part in enumerate(re.split(r"(?<=[.!?])\s+|(?<=[。！？])(?=.)", line) if len(line) > limit else [line]):
            if out[-1] and len(out[-1]) + len(part) + 1 > limit:
                out.append("")
            out[-1] = (out[-1] + (" " if n else "\n") + part).strip()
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


def parse(text: str, tf) -> list[dict]:
    """Topshiriqlar matni: «@qism | mavzu | daraja», matn, «% umumiy variant», «? savol» va «+ to‘g‘ri», «- xato» yoki «=> javob».

    Darajali imtihonlarda yana: «^ Ism w, Ism m» so‘zlovchilar (ayol/erkak ovozi), «~ 6» jimlik (soniya), «> » imtihon oluvchi gapi,
    «! » namunaviy javob. tf(qism, javoblar) — T/F/N savollarining variantlari."""
    out = []
    for chunk in re.split(r"^@", text, flags=re.M)[1:]:
        head, *lines = chunk.strip().split("\n")
        part, title, *level = [x.strip() for x in head.split(" | ")]
        body, opts, raw, marks = [], [], [], {"^": [], "~": [], ">": [], "!": []}
        for ln in lines:
            if ln.startswith("? "):
                raw.append((ln[2:], []))
            elif ln.startswith("% "):
                opts.append(ln[2:])
            elif raw and ln.startswith(("+ ", "- ")):
                raw[-1][1].insert(0 if ln[0] == "+" else len(raw[-1][1]), ln[2:])
            elif ln[:2] in ("^ ", "~ ", "> ", "! "):
                marks[ln[0]].append(ln[2:].strip())
            else:
                body.append(ln)
        yesno = tf(part, [q.rpartition(" => ")[2] for q, _ in raw])
        out.append({"part": part, "title": title, "level": level[0] if level else "", "body": "\n".join(body).strip(),
                    "script": "\n".join(ln for ln in lines if ln.strip() and ln[:2] not in ("? ", "% ", "+ ", "- ")), "speakers": marks["^"], "says": marks[">"], "model": "\n".join(marks["!"]),
                    "questions": [_question(q, a, opts, yesno) for q, a in raw]})
    return out


def load(name: str) -> list[dict]:
    """sert/<name>.txt: fan sertifikati va Multilevel topshiriqlari."""
    subject, lang = FILES[name], name if name in TF else ""

    def section(part):
        return "listening" if part[0] == "L" else "reading" if part[0] == "R" else "moslash" if part == "33" else "ochiq"

    with open(os.path.join(SERT_DIR, name + ".txt"), encoding="utf-8") as f:
        parts = parse(f.read(), lambda part, _: TF[lang][:3 if section(part) == "reading" else 2] if lang else ())
    return [{**p, "subject": subject, "section": section(p["part"]), "topic": "" if lang else p["title"]} for p in parts]
