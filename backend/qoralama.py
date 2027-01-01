"""Test qoralamasi: savollar Word, PDF, rasm yoki savollar bazasidan olinadi, yo‘q javobni AI taklif qiladi, ustoz tasdiqlagach kalitli test bo‘ladi.

AI javobi hech qachon to‘g‘ridan-to‘g‘ri testga tushmaydi: ustoz saytda yoki botda tasdiqlashi shart.
"""
import json
import random
import re
from concurrent.futures import ThreadPoolExecutor

import botquiz
import exams
import importer
import kalit
import speaking

SCHEMA = """
CREATE TABLE IF NOT EXISTS key_drafts(
    id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, title TEXT NOT NULL,
    questions TEXT NOT NULL, created_at TEXT NOT NULL);
"""
COUNTS = (10, 20, 30)
MOST = 60              # bitta qoralamadagi eng ko‘p savol
DAILY = 15             # bitta ustoz bir kunda AI ga yechtiradigan qoralamalar (AI xarajati)
KEEP_DAYS = 14         # tasdiqlanmagan qoralama shundan keyin o‘chadi
BATCH, BOARD = 5, 3000      # AI ga bir so‘rovda beriladigan savollar va belgilar
ROW = re.compile(r"(\d{1,3})\s*[-–—.):=]*\s*\(?([A-F])\b")
ASK = ("Doskada test savollari bor. Har birini o‘zingiz yechib, to‘g‘ri variantni toping. Doskaga har savolga BITTA qator yozing: "
       "text — «savol raqami-harf», masalan «7-B»; uz — bir jumlada sababi. Ikkilansangiz yoki to‘g‘ri variant bo‘lmasa, harf o‘rniga «?» qo‘ying. "
       "Savollarni qayta yozmang.")


def read(text: str) -> tuple[list[dict], list[int]]:
    """(savollar, o‘qilmagan savollar raqami). answer — faylda belgilangan bo‘lsa harf, aks holda ''."""
    qs, bad = [], []
    for q in importer.parse_questions(text)["questions"]:
        if len(q["options"]) < 2 or not q["prompt"] or not all(q["options"]):
            bad.append(q["num"])
        else:
            qs.append({"prompt": q["prompt"], "options": q["options"], "answer": q["answer"] or "", "by": "file" if q["answer"] else "", "why": ""})
    return qs[:MOST], bad


def _solve(subject: str, part: list[tuple[int, dict]]) -> dict[int, tuple[str, str]]:
    board = "\n\n".join(f"{n}. {q['prompt']}\n" + "\n".join(f"{chr(65 + i)}) {o}" for i, o in enumerate(q["options"])) for n, q in part)
    raw = speaking.api("/api/ask", {"subject": exams.label(subject) if subject else "Umumiy", "title": "Test javoblari", "level": "DTM",
                                    "board": board, "text": ASK}, timeout=65)
    try:
        rows = [(str(b["text"]), str(b.get("uz") or "")) for b in json.loads(raw)["board"]]
    except (ValueError, KeyError, TypeError) as e:
        print("AI javobi o‘qilmadi:", repr(e))
        raise speaking.GapirError("AI javobini o‘qib bo‘lmadi, qayta urinib ko‘ring")
    ours, out = dict(part), {}
    for text, why in rows:
        m = ROW.search(text.replace("*", "").upper().translate(importer.CYR))
        if m and int(m[1]) in ours and int(m[1]) not in out and ord(m[2]) - 65 < len(ours[int(m[1])]["options"]):
            out[int(m[1])] = (m[2], why.replace("**", "").strip()[:300])
    return out


def solve(subject: str, qs: list[dict]) -> bool:
    """Javobi yo‘q savollarga AI taklifi (joyida yoziladi). False — AI ning bir qismi ishlamadi, qolgani ustozga qoladi."""
    todo, parts = [(n, q) for n, q in enumerate(qs, 1) if not q["answer"] and "[[img:" not in q["prompt"] + "".join(q["options"])], []
    for n, q in todo:
        size = len(q["prompt"]) + sum(map(len, q["options"]))
        if size > BOARD:
            continue
        if not parts or len(parts[-1][0]) == BATCH or parts[-1][1] + size > BOARD:
            parts.append(([], 0))
        parts[-1] = (parts[-1][0] + [(n, q)], parts[-1][1] + size)
    if not parts:
        return True

    def run(part):
        try:
            return _solve(subject, part)
        except speaking.GapirError:
            return None
    with ThreadPoolExecutor(3) as pool:
        res = list(pool.map(run, [p for p, _ in parts]))
    for got in filter(None, res):
        for n, (a, why) in got.items():
            qs[n - 1].update(answer=a, by="ai", why=why)
    return None not in res


TUZ = ("Doskadagi matndan {n} ta test savoli tuzing. Har savolga doskada BITTA qator: text — «savol || variant || variant || variant || variant || to‘g‘ri variant raqami (1-4)», "
       "uz — sababi bir jumlada. Savol va javob faqat shu matnga asoslansin, savol matnsiz ham tushunarli bo‘lsin, variantlar qisqa va har xil, tili matn tilida.")      # Gapir chegarasi: 500 belgi
MAVZU = TUZ.replace("Doskadagi matndan", "Doskadagi mavzudan").replace("Savol va javob faqat shu matnga asoslansin", "Faqat aniq bilgan, darslikda bor ma’lumotdan foydalaning")
MATERIAL = 200         # shundan uzun matndan savol tuzsa bo‘ladi
MAKE = (5, 10, 20)


def _tuz(piece: str, n: int, part: str, topic: bool) -> list[dict]:
    raw = speaking.api("/api/ask", {"subject": "Umumiy", "title": "Test tuzish", "level": "DTM", "board": piece + part, "text": (MAVZU if topic else TUZ).format(n=n)}, timeout=65)
    try:
        rows = [(str(b["text"]), str(b.get("uz") or "")) for b in json.loads(raw)["board"]]
    except (ValueError, KeyError, TypeError) as e:
        print("AI savollari o‘qilmadi:", repr(e))
        raise speaking.GapirError("AI javobini o‘qib bo‘lmadi, qayta urinib ko‘ring")
    out = []
    for text, why in rows:
        p = [x.strip() for x in text.replace("**", "").split("||")]
        if len(p) != 6 or not all(p) or not re.fullmatch(r"\D{0,3}[1-4]\D{0,2}", p[5]) or len({x.lower() for x in p[1:5]}) < 4:
            continue                                   # chala yoki takror variantli savol testga tushmaydi
        right, opts = p[int(re.search(r"[1-4]", p[5])[0])], random.sample(p[1:5], 4)
        out.append({"prompt": re.sub(r"^\d{1,2}[.)]\s*", "", p[0])[:600], "options": [o[:200] for o in opts], "answer": chr(65 + opts.index(right)), "by": "ai", "why": why.replace("**", "").strip()[:300]})
    return out


def tuz(text: str, n: int) -> list[dict]:
    """Tayyor savoli yo‘q matndan (yoki qisqa mavzu nomidan) AI savol tuzadi. Javoblarni ham AI belgilaydi, shuning uchun qoralamada 🤖 turadi va odam tasdiqlaydi.
    shortcut: matnning birinchi 12000 belgisi olinadi, butun kitobdan kerak bo‘lsa bo‘limlab yuboriladi."""
    text, topic, k = text[:12000], len(text) < MATERIAL, -(-n // BATCH)
    size = max(1, -(-len(text) // k))
    whole = len(text) <= BOARD                         # qisqa matn hamma qismga to‘liq beriladi
    jobs = [(text if whole else text[i * size:(i + 1) * size][:BOARD], f"\n\n({i + 1}-qism, jami {k}. Boshqa qismlar boshqa jihatlarini so‘raydi, takrorlamang.)" if whole and k > 1 else "") for i in range(k)]

    def run(job):
        try:
            return _tuz(job[0], BATCH, job[1], topic)
        except speaking.GapirError:
            return None
    with ThreadPoolExecutor(3) as pool:
        res = list(pool.map(run, jobs))
    if not any(r is not None for r in res):
        raise speaking.GapirError("AI hozir savol tuza olmadi, birozdan keyin qayta urinib ko‘ring")
    seen = {}
    for q in (q for r in res for q in r or []):
        seen.setdefault(re.sub(r"\W+", "", q["prompt"].lower()), q)
    return list(seen.values())[:n]


def make_keys(ask: bool = False) -> dict:
    return {"inline_keyboard": [[{"text": f"🤖 {n} ta savol", "callback_data": f"/tuz {n}"} for n in MAKE], *([[{"text": "🦉 Savolimga javob bering", "callback_data": "/javob"}]] if ask else [])]}


def bank(c, subject: str, center_id, count: int, topic: str = "", skip=()) -> list[dict]:
    """Savollar bazasidan tasodifiy test: javoblari ma’lum. Botda so‘rovnoma bo‘lib chiqadigan savollar olinadi. skip — testda bor savollar."""
    with exams.center_scope(center_id):
        ids = botquiz.pool(c).get(subject, [])
    if topic:
        ids = [i for i in ids if c.execute("SELECT 1 FROM questions WHERE id=? AND topic=?", (i, topic)).fetchone()]
    out = []
    for i in random.sample(ids, len(ids)):
        if len(out) == count:
            break
        r = c.execute("SELECT prompt, options, answer FROM questions WHERE id=?", (i,)).fetchone()
        if r["prompt"] in skip:
            continue
        out.append({"prompt": r["prompt"], "options": json.loads(r["options"]), "answer": r["answer"], "by": "bank", "why": ""})
    return out


def create(c, uid: int, title: str, qs: list[dict], at: str, oldest: str) -> dict:
    c.execute("DELETE FROM key_drafts WHERE created_at<?", (oldest,))
    return find(c, c.execute("INSERT INTO key_drafts(owner_id,title,questions,created_at) VALUES(?,?,?,?)",
                             (uid, title.strip()[:120] or "Test", json.dumps(qs, ensure_ascii=False), at)).lastrowid, uid)


def find(c, did: int, uid: int) -> dict | None:
    r = c.execute("SELECT * FROM key_drafts WHERE id=? AND owner_id=?", (did, uid)).fetchone()
    return {**dict(r), "questions": json.loads(r["questions"])} if r else None


def update(c, d: dict) -> None:
    c.execute("UPDATE key_drafts SET questions=? WHERE id=?", (json.dumps(d["questions"], ensure_ascii=False), d["id"]))


def missing(qs: list[dict]) -> list[int]:
    return [n for n, q in enumerate(qs, 1) if not q["answer"]]


def fix(qs: list[dict], text: str) -> None:
    """Ustoz tuzatishi: «3c 7a». Xato bo‘lsa ValueError."""
    for q, a in zip(qs, kalit.parse(text, len(qs))):
        if a != "-":
            if ord(a) - 65 >= len(q["options"]):
                raise ValueError(f"{qs.index(q) + 1}-savolda «{a}» varianti yo‘q")
            q.update(answer=a, by="ustoz", why="")


def swap(qs: list[dict], a: int, b: int) -> None:
    """a va b — savol raqamlari (1 dan)."""
    if not (1 <= a <= len(qs) and 1 <= b <= len(qs)):
        raise ValueError(f"Savol raqami 1 dan {len(qs)} gacha bo‘lsin")
    qs[a - 1], qs[b - 1] = qs[b - 1], qs[a - 1]


def confirm(c, u: dict, d: dict, at: str) -> dict:
    """Tasdiqlangan qoralama kalitli testga aylanadi va o‘zi o‘chadi."""
    if gaps := missing(d["questions"]):
        raise ValueError(f"Javobi yo‘q savollar bor: {', '.join(map(str, gaps))}")
    t = kalit.create(c, u, d["title"], "".join(q["answer"] for q in d["questions"]), [], at,
                     [{"prompt": q["prompt"], "options": q["options"]} for q in d["questions"]])
    c.execute("DELETE FROM key_drafts WHERE id=?", (d["id"],))
    return t


# ── Botda ko‘rinishi ──
MARK = {"file": "", "bank": "", "ai": " 🤖", "ustoz": " ✍️", "": " ❓"}


def bot_text(d: dict, bank: bool = True) -> str:
    """Telegram xabari 4096 belgi: savol ko‘p bo‘lsa boshi qisqaroq ko‘rsatiladi. bank — savolni bazadagisiga almashtirsa bo‘ladi."""
    qs = d["questions"]
    size = max(20, min(90, 3000 // len(qs) - 14))
    short = lambda s: " ".join(importer.IMG_RE.sub("🖼", s).split())      # noqa: E731
    lines = [f"{n}. {short(q['prompt'])[:size]}{'…' if len(short(q['prompt'])) > size else ''} → {q['answer'] or '?'}{MARK[q['by']]}" for n, q in enumerate(qs, 1)]
    out = f"📋 {d['title']}\nQoralama №{d['id']}, {len(qs)} ta savol\n\n" + "\n".join(lines)
    if any(q["by"] == "ai" for q in qs):
        out += "\n\n🤖 — javobni AI topdi, xato bo‘lishi mumkin. Tekshirib chiqing."
    if gaps := missing(qs):
        out += f"\n❓ Javobi topilmadi: {', '.join(map(str, gaps))}"
    return out + "\n\n✍️ Shu xabarga javob qilib yozing:\n3c 7a — javobni tuzatish\n2=5 — savollar o‘rnini almashtirish\n" + ("4? — bazadan boshqa savol qo‘yish\n" if bank else "") + "\nHammasi to‘g‘ri bo‘lsa, tasdiqlang 👇"


def bot_keys(d: dict, app: dict | None) -> dict:
    rows = [] if missing(d["questions"]) else [[{"text": "✅ Tasdiqlash va test yaratish", "callback_data": f"/qoralama {d['id']} ok"}]]
    rows.append([{"text": "🔀 Savollarni aralashtirish", "callback_data": f"/qoralama {d['id']} aralash"}])
    return {"inline_keyboard": rows + (app["inline_keyboard"] if app else []) + [[{"text": "🗑 Bekor qilish", "callback_data": f"/qoralama {d['id']} yoq"}]]}


def count_keys(d: dict) -> dict:
    n = len(d["questions"])
    b = [{"text": f"{k} ta", "callback_data": f"/qoralama {d['id']} {k}"} for k in COUNTS if k < n]
    return {"inline_keyboard": [b, [{"text": f"Hammasi: {n} ta", "callback_data": f"/qoralama {d['id']} {n}"}]]}
