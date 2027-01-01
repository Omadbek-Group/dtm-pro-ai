"""Botdagi to‘liq imtihon: saytdagi urinishning o‘zi, faqat bitta xabar ichida varaqlanadi. Javoblar o‘sha urinishga yoziladi,
shuning uchun saytda boshlab botda (yoki aksincha) davom ettirsa bo‘ladi. Bu yerda faqat ko‘rinish: matn va tugmalar."""
import re

import alifbo
import bank_prava
import botquiz
import daraja
import exams
import importer

SCHEMA = """
CREATE TABLE IF NOT EXISTS bot_exam(
    attempt_id INTEGER PRIMARY KEY REFERENCES attempts(id) ON DELETE CASCADE,
    chat INTEGER NOT NULL, mid INTEGER DEFAULT 0, n INTEGER DEFAULT 0, seen TEXT DEFAULT '', live INTEGER DEFAULT 1);
CREATE INDEX IF NOT EXISTS idx_bot_exam_chat ON bot_exam(chat);
"""
LIMIT = 4000           # Telegram xabari 4096 belgidan oshmaydi
WRONG_PAGE = 5
LIST_PAGE = 10
SUP = str.maketrans("0123456789+-−=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿ")
SUB = str.maketrans("0123456789+-−=()", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎")
MENU = (("dtm", "🎓 DTM"), ("sert", "📜 Fan sertifikati"), ("cefr", "🌍 Multilevel"), ("ielts", "🇬🇧 IELTS"), ("daraja", "🗣 Til darajasi"),
        ("sat", "📐 SAT"), ("olimp", "🏅 Olimpiada"), ("maktab", "🏫 Maktabga"), ("dastur", "💻 Dasturlash"), ("prava", "🚗 Prava"))
BACK = [{"text": "⬅️ Orqaga", "callback_data": "/im"}]


def key(text: str, data: str) -> dict:
    return {"text": text, "callback_data": data}


def rows(keys: list[dict], n: int = 2) -> list[list[dict]]:
    """Telegram 64 baytdan uzun tugma ma’lumotini olmaydi: bunday (juda uzun nomli) fan ro‘yxatga kirmaydi."""
    keys = [k for k in keys if len(k["callback_data"].encode()) <= 64]
    return [keys[i:i + n] for i in range(0, len(keys), n)]


def alif(subject: str, *texts: str):
    """Savol matni uchun alifbo: chet tili va harflar haqidagi savollar o‘girilmaydi."""
    return alifbo.to_new if alifbo.convertible(botquiz.base(subject or ""), " ".join(texts)) else str


def plain(text: str) -> str:
    """Saytdagi belgilashlar Telegram matnida: daraja, indeks va rasm o‘rni."""
    def small(table, mark):
        return lambda m: m[1].translate(table) if all(ord(ch) in table for ch in m[1]) else f"{mark}({m[1]})"
    text = re.sub(r"\^\{([^}]*)\}", small(SUP, "^"), text or "")
    return importer.IMG_RE.sub("🖼", re.sub(r"_\{([^}]*)\}", small(SUB, "_"), text))


def question(q: dict, subject: str) -> str:
    say = alif(subject, q["prompt"], *q["options"])
    return say(plain(q["prompt"])) + "".join(f"\n{'' if i else chr(10)}{chr(65 + i)}) {say(plain(o))}" for i, o in enumerate(q["options"]))


def images(q: dict) -> list[str]:
    return importer.IMG_RE.findall("\n".join([q["prompt"], *q["options"]]))


def split(text: str) -> list[str]:
    """Uzun matn xabar chegarasiga qarab, gap yoki qator oxiridan bo‘linadi."""
    out = []
    while len(text) > LIMIT:
        cut = max(text.rfind("\n", 0, LIMIT), text.rfind(". ", 0, LIMIT) + 1)
        cut = cut if cut > LIMIT // 2 else LIMIT
        out, text = out + [text[:cut].strip()], text[cut:].strip()
    return out + [text]


def items(p: dict) -> list[dict]:
    """Imtihondagi hamma narsa ketma-ket: savollar, keyin yozma topshiriqlar."""
    return ([{**q, "block": b["name"], "subject": b["subject"]} for b in p["blocks"] for q in b["questions"]]
            + [{**t, "qtype": "writing"} for t in p["writing_tasks"]])


def done(p: dict, it: dict) -> str:
    return p["writings_draft"].get(it["key"], "") if it["qtype"] == "writing" else p["answers"].get(str(it["id"]), "")


def clock(minutes: int) -> str:
    return (f"{minutes // 60} soat " if minutes >= 60 else "") + f"{minutes % 60} daqiqa"


def page(p: dict, n: int, left: int) -> tuple[str, dict]:
    """n-savol (yoki yozma topshiriq) va uning tugmalari. left — qolgan daqiqa."""
    its = items(p)
    it, aid, mark = its[n], p["id"], done(p, its[n])
    ready = sum(bool(done(p, x)) for x in its)
    ui = alifbo.to_new
    head = ui(f"📝 {p['title']}\n{n + 1}/{len(its)}, ⏳ {clock(left)} qoldi, javob berildi: {ready}\n\n")
    top = []
    if it["qtype"] == "writing":
        words = len(mark.split())
        body = f"✍️ {it['title']}\n\n{plain(it['prompt'])}"
        foot = ui(f"\n\n✅ Yozganingiz: {words} so‘z. Yana yozsangiz, davomiga qo‘shiladi." if mark else "\n\nJavobingizni shu chatga yozib yuboring. Uzun bo‘lsa, bir necha xabarga bo‘lsangiz ham bo‘ladi.")
        top = [[key("🗑 Qaytadan yozish", f"/im w {aid} {n}")]] if mark else []
    elif it["qtype"] == "text":
        body = ui(f"{it['block']}\n\n") + question(it, it["subject"])
        foot = ui(f"\n\n✅ Javobingiz: {mark}. O‘zgartirish uchun qayta yozing." if mark else "\n\nJavobni shu chatga yozib yuboring.")
    else:
        body, foot = ui(f"{it['block']}\n\n") + question(it, it["subject"]), ""
        top = rows([key(("✅ " if mark == (x := chr(65 + i)) else "") + x, f"/im j {aid} {n} {x}") for i in range(len(it["options"]))], 5)
    move = [key("⬅️", f"/im q {aid} {n - 1}")] * (n > 0) + [key("➡️", f"/im q {aid} {n + 1}")] * (n + 1 < len(its))
    extra = [key("📖 Matnni qayta ko‘rish", f"/im m {aid} {n}")] if it.get("passage_id") else []
    return head + body[:LIMIT - len(head) - len(foot)] + foot, {"inline_keyboard": [
        *top, *([move] if move else []), *([extra] if extra else []),
        [key("🔢 Javobsizlari", f"/im r {aid}"), key("🏁 Yakunlash", f"/im tugat {aid}")]]}


def grid(p: dict) -> tuple[str, dict]:
    left = [n for n, it in enumerate(items(p)) if not done(p, it)]
    return (f"🔢 Javob berilmagan savollar: {len(left)} ta. Birini tanlang 👇" if left else "✅ Hamma savolga javob berdingiz.",
            {"inline_keyboard": [*rows([key(str(n + 1), f"/im q {p['id']} {n}") for n in left[:88]], 8), [key("🏁 Yakunlash", f"/im tugat {p['id']}")]]})


def sure(p: dict) -> tuple[str, dict]:
    left = sum(not done(p, it) for it in items(p))
    return ("🏁 Imtihonni yakunlaysizmi? Keyin javoblarni o‘zgartirib bo‘lmaydi." + (f"\n\n⚠️ {left} ta savol javobsiz qoldi." if left else ""),
            {"inline_keyboard": [[key("✅ Ha, yakunlash", f"/im ok {p['id']}")], [key("⬅️ Davom etaman", f"/im d {p['id']}")]]})


def menu(c, u: dict, act: str, arg: str) -> tuple[str, list[list[dict]]]:
    """Imtihon tanlash: har bosqichda bitta savol. Oxirida `/im b <tur> <bo‘lim> <fan yoki juftlik>` — narxi va vaqti ko‘rsatiladi."""
    mine = [s for s in (u["study_subject"], u["study_subject2"]) if s]
    f = exams.formats(c) if act else {}

    def fans(vals, data):
        vals = sorted(vals, key=lambda s: s not in mine)
        return rows([key(("⭐️ " if s in mine else "") + exams.label(s), data + s) for s in vals])
    if act == "dtm" and not arg:
        return "🎓 DTM: qaysi birini ishlaymiz?", [[key(f"{x['label']}: {x['questions']} savol, {x['duration']} daqiqa", "/im b dtm majburiy -" if x["value"] == "majburiy" else f"/im dtm {x['value']}")]
                                                   for x in f["dtm"]["parts"]]
    if act == "dtm":
        part, _, first = arg.partition(" ")
        singles = [x["value"] for x in f["dtm"]["single_subjects"]]
        if part == "fan":
            return "🎓 Qaysi fandan?", fans(singles, "/im b dtm fan ")
        if not first:
            goal = (u.get("goal") or {}).get("pair") or ""
            ok = goal and exams.valid_pair(c, *goal.split("|"))
            return "🎓 1-mutaxassislik fanini tanlang", [*([[key("🎯 Maqsadim: " + " + ".join(map(exams.label, goal.split("|"))), f"/im b dtm {part} {goal}")]] if ok else []),
                                                         *fans(singles, f"/im dtm {part} ")]
        return f"🎓 1-fan: {exams.label(first)}. Endi 2-fanni tanlang", fans([s for s in singles if exams.valid_pair(c, first, s)], f"/im b dtm {part} {first}|")
    if act == "sert":
        subs = {x["value"]: x for x in f["subject"]["subjects"] if x["available"]}
        if arg not in subs:
            return "📜 Milliy sertifikat uslubidagi test. Qaysi fandan?", fans(subs, "/im sert ")
        return f"📜 {exams.label(arg)}: qaysi qismi?", [[key(f"To‘liq test, {subs[arg]['duration']} daqiqa", f"/im b subject full {arg}")],
                                                       *[[key(f"{x['name']}, {x['minutes']} daqiqa", f"/im b subject {x['part']} {arg}")] for x in subs[arg]["parts"]]]
    if act in ("cefr", "ielts"):
        opts = {x["value"]: x["value"] for x in f["cefr"]["langs"] if x["available"]} if act == "cefr" else exams.IELTS_MODULES if f["ielts"]["available"] else {}
        if arg not in opts:
            return "🌍 Multilevel: qaysi tildan?" if act == "cefr" else "🇬🇧 IELTS: qaysi modul?", rows([key(name, f"/im {act} {v}") for v, name in opts.items()])
        return f"{opts[arg]}: qaysi bo‘limi?", rows([key(name, f"/im b {act} {part} {arg}") for part, name in exams.PART_LABEL.items()])
    if act == "daraja":
        lang, _, level = arg.partition("|")
        levels = {x["value"]: x for x in daraja.formats(lang)["levels"]} if lang in daraja.IMTIHON else {}
        if not levels:
            return "🗣 Qaysi tildan daraja imtihoni?", rows([key(x, f"/im daraja {x}") for x in daraja.IMTIHON])
        if level not in levels:
            return f"🗣 {lang}: qaysi daraja?", rows([key(x["name"], f"/im daraja {lang}|{v}") for v, x in levels.items()])
        mods = [m for m in levels[level]["modules"] if m["value"] != "speaking"]
        return f"🗣 {levels[level]['name']}: qaysi bo‘limi?", [[key("To‘liq test", f"/im b daraja full {arg}")], *rows([key(m["name"], f"/im b daraja {m['value']} {arg}") for m in mods])]
    if act == "sat":
        return "📐 SAT: qaysi bo‘limi?", [[key(f"To‘liq test, {f['sat']['duration']} daqiqa", "/im b sat full -")]] * bool(f["sat"]["available"]) \
            + [[key(f"{x['name']}, {x['minutes']} daqiqa", f"/im b sat {x['value']} -")] for x in f["sat"]["parts"]] * bool(f["sat"]["available"])
    if act == "olimp":
        return f"🏅 Olimpiada: {f['olimp']['questions']} savol, {f['olimp']['duration']} daqiqa. Qaysi fandan?", fans(exams.OLIMP, "/im b olimp full ")
    if act == "maktab":
        return "🏫 Maktabga tayyorlov: qaysi test?", [[key(f"{x['name']}: {x['questions']} savol, {x['duration']} daqiqa", f"/im b maktab full {x['value']}")] for x in f["maktab"]]
    if act == "dastur":
        return f"💻 Dasturlash: {f['dastur']['questions']} savol, {f['dastur']['duration']} daqiqa. Qaysi til?", rows([key(x, f"/im b dastur full {x}") for x in f["dastur"]["langs"]])
    if act == "prava":
        return (f"🚗 Prava: sinov imtihonida {f['prava']['questions']} savol, o‘tish uchun {f['prava']['pass']} tasi to‘g‘ri bo‘lishi kerak. Yoki bitta mavzuni mashq qiling.",
                [[key("📝 Sinov imtihoni", f"/im b prava full {exams.PRAVA_EXAM}")], *[[key(t, f"/im b prava full {t}")] for t in bank_prava.BY_TOPIC if len(f"/im b prava full {t}".encode()) <= 64]])
    opened = c.execute("SELECT id, title FROM attempts WHERE user_id=? AND status='in_progress' AND kind<>'quiz' AND mock_id IS NULL ORDER BY id DESC LIMIT 3", (u["id"],)).fetchall()
    return "📝 Qaysi imtihonga tayyorlanamiz? Natijalar taxminiy, rasmiy imtihon emas.", [
        *[[key(f"▶️ Davom etish: {r['title']}", f"/im d {r['id']}")] for r in opened],
        *rows([key(name, "/im " + k) for k, name in MENU]), [key("📅 Mock imtihonlar", "/im mock")], [key("🧩 10 savollik quiz", "/quiz")]]


def spec(arg: str) -> dict:
    """«dtm ikki Kimyo|Biologiya» → StartIn maydonlari."""
    kind, part, what = (arg.split(" ", 2) + ["", ""])[:3]
    what = "" if what == "-" else what
    if kind == "dtm" and part != "fan":
        return {"kind": kind, "part": part, "pair": what or None}
    if kind == "daraja":
        lang, _, level = what.partition("|")
        return {"kind": kind, "part": part, "subject": lang, "pair": level}
    return {"kind": kind, "part": part, "subject": what or None}


def writing_text(w: dict) -> str:
    ui, auto = alifbo.to_new, w["auto"] or {}
    if w["status"] == "checked":
        mark = f"band {w['band']:g}" if w["band"] is not None else f"{w['score'] or 0:g}/100"
        return ui(f"✍️ {w['title'].split(':')[0]}: {mark}, ustoz bahosi") + (f"\n💬 {w['feedback']}" if w["feedback"] else "")
    tips = (auto.get("ai") or {}).get("tips") or auto.get("tips") or []
    return ui(f"✍️ {w['title'].split(':')[0]}: " + (f"{auto['score']}/100, taxminiy" if auto.get("score") is not None else "tekshirilmoqda")) + "".join(f"\n▫️ {t}" for t in tips[:3])


def result(p: dict) -> tuple[str, dict]:
    """Topshirilgan imtihon natijasi."""
    back = [key("📂 Hamma natijalarim", "/natijalar")]
    if p["hidden"]:
        est = p.get("estimate")
        return (f"📝 {p['title']}\n\nNatija {p['results_at'][:16].replace('T', ' ')} da e’lon qilinadi." + (f"\nTaxminiy ball: {est['ball']:g}" if est else ""), {"inline_keyboard": [back]})
    foiz = exams.foiz(p["kind"], p["percent"])
    ball = f"{p['score']:g}/{p['max_score']:g}" if p["max_score"] else ""
    text = [f"🏁 {p['title']}", "",
            f"✅ To‘g‘ri javob: {p['correct']}/{p['total']}" if p["total"] else "", f"🎯 Ball: {ball}" if ball and p["kind"] not in ("cefr", "daraja") else "",
            f"📊 {foiz:g}%" + (f", {p['level']}" if p["level"] else "") if foiz is not None else str(p["level"] or ""), ""]
    for b in p["breakdown"]:
        own = f", band {b['band']:g}" if b.get("band") is not None else f", {b['ball']:g} ball" if b.get("ball") is not None else ""
        if len(p["breakdown"]) > 1:
            text.append(f"▫️ {b['name']}: {b.get('correct', 0)}/{b['total']}{own}" if b.get("total") else f"▫️ {b['name']}{own}")
    wrong = sum(not q["is_correct"] for b in p["blocks"] for q in b["questions"])
    out = alifbo.to_new("\n".join(x for i, x in enumerate(text) if x or i == 1)) + "".join("\n\n" + writing_text(w) for w in p["writings"])
    out += alifbo.to_new("\n\nNatija taxminiy, rasmiy imtihon natijasi emas.") if p["kind"] != "quiz" else ""
    keys = [[key(f"❌ Xatolarim va to‘g‘ri javoblar ({wrong})", f"/natija {p['id']} 0")]] if wrong else []
    keys += [[key("✍️ Yozma ishni AI baholasin", f"/natija {p['id']} ai")]] if p["ai_writing"] else []
    return out[:LIMIT], {"inline_keyboard": [*keys, [key("🔁 Xatolarni mashq qilish", "/xatolarim"), key("📝 Yana imtihon", "/im")], back]}


def wrongs(p: dict, n: int) -> tuple[str, dict]:
    """Xato va javobsiz savollar, n-sahifa."""
    every, i = [], 0
    for b in p["blocks"]:
        for q in b["questions"]:
            i += 1
            if not q["is_correct"]:
                every.append((i, b["subject"], q))
    n = max(0, min(n, (len(every) - 1) // WRONG_PAGE))
    ui, parts = alifbo.to_new, []
    for i, subject, q in every[n * WRONG_PAGE:(n + 1) * WRONG_PAGE]:
        say = alif(subject, q["prompt"], *q["options"])
        show = lambda x, q=q, say=say: f"{x}) {say(plain(q['options'][ord(x) - 65]))}" if q["qtype"] != "text" and x and len(x) == 1 and ord(x) - 65 < len(q["options"]) else x  # noqa: E731
        parts.append(f"{i}. {say(plain(q['prompt']))[:500]}\n" + ui("❌ Siz: " if q["chosen"] else "➖ Javob bermadingiz") + (show(q["chosen"]) if q["chosen"] else "")
                     + f"\n✅ {show(q['answer'])}" + (f"\n💡 {ui(q['why'])}" if q.get("why") else ""))
    move = [key("⬅️", f"/natija {p['id']} {n - 1}")] * (n > 0) + [key("➡️", f"/natija {p['id']} {n + 1}")] * ((n + 1) * WRONG_PAGE < len(every))
    return ("\n\n".join(parts) or ui("Xato yo‘q 👏"))[:LIMIT], {"inline_keyboard": [*([move] if move else []), [key("⬅️ Natijaga qaytish", f"/natija {p['id']}")]]}


def listing(atts: list[dict], n: int, summary: dict) -> tuple[str, dict]:
    """Natijalar ro‘yxati, n-sahifa."""
    if not atts:
        return "📂 Hali imtihon topshirmagansiz. Boshlaymizmi? 👇", {"inline_keyboard": [[key("📝 Imtihon", "/im"), key("🧩 Quiz", "/quiz")]]}
    n = max(0, min(n, (len(atts) - 1) // LIST_PAGE))
    keys = []
    for a in atts[n * LIST_PAGE:(n + 1) * LIST_PAGE]:
        if a["status"] != "submitted":
            keys.append([key(f"▶️ Davom etish: {a['title']}", f"/im d {a['id']}")] if a["kind"] != "quiz" and not a["mock_id"] else [])
        else:
            mark = "natija kutilmoqda" if a["hidden"] else f"{a['foiz']:g}%" if a.get("foiz") is not None else f"{a['correct']}/{a['total']}"
            keys.append([key(f"{mark}, {a['title']}, {a['submitted_at'][8:10]}.{a['submitted_at'][5:7]}", f"/natija {a['id']}")])
    move = [key("⬅️", f"/natijalar {n - 1}")] * (n > 0) + [key("➡️", f"/natijalar {n + 1}")] * ((n + 1) * LIST_PAGE < len(atts))
    days = summary["streak"]["days"]
    return (f"📂 Natijalaringiz: {summary['attempts']} ta imtihon" + (f", o‘rtacha {summary['average']:g}%" if summary["average"] is not None else "")
            + (f"\n✍️ Tekshirilayotgan yozma ish: {summary['pending_writings']}" if summary["pending_writings"] else "") + (f"\n🔥 Ketma-ket {days} kun mashq qildingiz" if days else "")
            + "\n\nBatafsil ko‘rish uchun tanlang 👇", {"inline_keyboard": [*filter(None, keys), *([move] if move else []), [key("🔁 Xatolarni mashq qilish", "/xatolarim")], [key("⬅️ Orqaga", "/menyu")]]})


def mocks(ms: list[dict]) -> tuple[str, list[list[dict]]]:
    if not ms:
        return "📅 Hozir mock imtihon yo‘q.", []
    return "📅 Mock imtihonlar. Batafsil ko‘rish uchun tanlang 👇", [[key(f"{ {'upcoming': '🕒', 'open': '🟢', 'waiting_results': '⏳'}.get(m['state'], '📊') } {m['title']}, {m['starts_at'][8:10]}.{m['starts_at'][5:7]}", f"/im mock {m['id']}")]
                                                                     for m in ms[:20]]

