"""Kalitli test: ustoz savollarni rasm, PDF yoki Word qilib beradi va javoblar kalitini kiritadi,
o‘quvchi test kodi bilan javobini bot yoki saytdan yuboradi, tekshirish avtomatik.

Ball saqlanmaydi, har safar kalitdan hisoblanadi: ustoz xato kalitni tuzatsa, hamma natija o‘zi to‘g‘rilanadi.
"""
import json
import re
import secrets

from importer import CYR, parse_questions

SCHEMA = """
CREATE TABLE IF NOT EXISTS key_tests(
    id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, title TEXT NOT NULL, key TEXT NOT NULL, files TEXT DEFAULT '[]',
    owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL, center_id INTEGER, closed INTEGER DEFAULT 0, created_at TEXT);
CREATE TABLE IF NOT EXISTS key_answers(
    test_id INTEGER NOT NULL REFERENCES key_tests(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    answers TEXT NOT NULL, created_at TEXT, PRIMARY KEY(test_id, user_id));
CREATE TABLE IF NOT EXISTS key_quiz(
    test_id INTEGER PRIMARY KEY REFERENCES key_tests(id) ON DELETE CASCADE, questions TEXT NOT NULL, seconds INTEGER NOT NULL DEFAULT 60);
"""
SECONDS = (30, 60, 90, 120)      # botda bitta savolga beriladigan vaqt: ustoz tanlaydi
MAX_QUESTIONS = 200
MAX_FILES = 10


def parse(text: str, n: int | None = None) -> str:
    """«1a2b3c», «1-A, 2-B» yoki «abc» → «ABC». n — testdagi savollar soni (javobsiz savol «-» bo‘ladi);
    n berilmasa bu kalit: hamma savolning javobi bo‘lishi shart. Tushunarsiz matn — ValueError."""
    t = re.sub(r"[\s,;]+", "", (text or "").upper().translate(CYR))
    if re.fullmatch(r"(\d{1,3}[.):=-]*[A-F])+", t):
        pairs = [(int(i), a) for i, a in re.findall(r"(\d+)[.):=-]*([A-F])", t)]
        got, last = dict(pairs), n or max(i for i, _ in pairs)
        if len(got) < len(pairs):
            raise ValueError("Bitta savolga ikki marta javob yozilgan")
        if min(got) < 1 or max(got) > last:
            raise ValueError(f"Savol raqami 1 dan {last} gacha bo‘lishi kerak")
        if last > MAX_QUESTIONS:
            raise ValueError(f"Testda ko‘pi bilan {MAX_QUESTIONS} ta savol bo‘ladi")
        out = "".join(got.get(i, "-") for i in range(1, last + 1))
    elif re.fullmatch(r"[A-F-]+", t):
        if n and len(t) != n:
            raise ValueError(f"Testda {n} ta savol bor, siz {len(t)} ta javob yozdingiz")
        out = t
    else:
        raise ValueError("Javoblar tushunarsiz. Mana bunday yozing: 1a2b3c yoki abc")
    if len(out) > MAX_QUESTIONS:
        raise ValueError(f"Testda ko‘pi bilan {MAX_QUESTIONS} ta savol bo‘ladi")
    if n is None and "-" in out:
        raise ValueError(f"Kalitda {out.index('-') + 1}-savolning javobi yo‘q")
    if not out.strip("-"):
        raise ValueError("Kamida bitta savolga javob bering")
    return out


def title_and_key(text: str) -> tuple[str, str]:
    """Botga yozilgan matn: birinchi qator — test nomi (ixtiyoriy), qolgani — kalit."""
    head, _, rest = (text or "").strip().partition("\n")
    if rest.strip():
        try:
            return head.strip()[:120], parse(rest)
        except ValueError:
            pass
        try:
            return "Kalitli test", parse(text)
        except ValueError:
            return head.strip()[:120], parse(rest)       # xato matni kalitning o‘zi haqida bo‘lsin
    return "Kalitli test", parse(text)


def pretty(key: str) -> str:
    return " ".join(f"{i}{a}" for i, a in enumerate(key, 1))


def pretty_pairs(key: dict[int, str]) -> str:
    return " ".join(f"{i}{a}" for i, a in sorted(key.items()))


def quiz(text: str, key: str) -> list[dict] | None:
    """Fayl matnidagi savollar: botda savolma-savol berish uchun. Bittasi ham chala bo‘lsa None, test faylli bo‘lib qoladi."""
    qs = [q for q in parse_questions(text)["questions"] if len(q["options"]) > 1]
    whole = [q["num"] for q in qs] == list(range(1, len(key) + 1)) and all(
        set(q["warnings"]) <= {"to‘g‘ri javob belgilanmagan"} and ord(a) - 65 < len(q["options"]) for q, a in zip(qs, key))
    return [{"prompt": q["prompt"], "options": q["options"]} for q in qs] if whole else None


def create(c, u: dict, title: str, key: str, files: list[str], at: str, questions: list[dict] | None = None) -> dict:
    while True:
        code = str(10000 + secrets.randbelow(90000))
        if not find(c, code):
            break
    c.execute("INSERT INTO key_tests(code,title,key,files,owner_id,center_id,created_at) VALUES(?,?,?,?,?,?,?)",
              (code, title.strip() or "Kalitli test", key, json.dumps(files), u["id"], u.get("center_id"), at))
    if questions:
        c.execute("INSERT INTO key_quiz(test_id,questions) SELECT id, ? FROM key_tests WHERE code=?", (json.dumps(questions, ensure_ascii=False), code))
    return find(c, code)


def find(c, code: str) -> dict | None:
    r = c.execute("SELECT k.*, (SELECT name FROM users WHERE id=k.owner_id) AS owner, q.questions, q.seconds "
                  "FROM key_tests k LEFT JOIN key_quiz q ON q.test_id=k.id WHERE k.code=?", (code,)).fetchone()
    # quiz — botda savolma-savol beriladigan savollar; javobi kalitdan olinadi, ustoz kalitni tuzatsa bu ham to‘g‘rilanadi
    return {**dict(r), "files": json.loads(r["files"]), "quiz": [
        {**q, "id": i, "answer": a} for i, (q, a) in enumerate(zip(json.loads(r["questions"] or "[]"), r["key"]), 1)]} if r else None


def save(c, t: dict, uid: int, answers: str, at: str) -> tuple[dict, bool]:
    """Javobni bir marta yozadi. Qaytaradi: natija va hozir yozilganmi."""
    new = c.execute("INSERT OR IGNORE INTO key_answers(test_id,user_id,answers,created_at) VALUES(?,?,?,?)", (t["id"], uid, answers, at)).rowcount
    c.execute("UPDATE test_buys SET done=1 WHERE test_id=? AND user_id=?", (t["id"], uid))      # pullik test topshirildi: ulush ustozniki
    return mine(t, c.execute("SELECT * FROM key_answers WHERE test_id=? AND user_id=?", (t["id"], uid)).fetchone()), bool(new)


def result_text(r: dict, name: str) -> str:
    return (f"✅ {r['title']}\n{name}: {r['correct']}/{r['total']} ({r['percent']}%)"
            + (f"\n❌ Xato: {', '.join(map(str, r['wrong']))}" if r["wrong"] else "")
            + (f"\n➖ Javobsiz: {', '.join(map(str, r['empty']))}" if r["empty"] else ""))


def grade(key: str, answers: str) -> dict:
    """Kalit keyin uzaytirilgan yoki qisqartirilgan bo‘lsa ham ishlaydi."""
    a = answers.ljust(len(key), "-")
    right = sum(x == y for x, y in zip(key, a))
    return {"correct": right, "total": len(key), "percent": round(100 * right / len(key)),
            "wrong": [i for i, (x, y) in enumerate(zip(key, a), 1) if y not in (x, "-")],
            "empty": [i for i, (_, y) in enumerate(zip(key, a), 1) if y == "-"]}


def results(c, t: dict) -> list[dict]:
    rows = [{**dict(r), **grade(t["key"], r["answers"])} for r in c.execute(
        "SELECT a.user_id, a.answers, a.created_at, u.name, u.group_name FROM key_answers a JOIN users u ON u.id=a.user_id "
        "WHERE a.test_id=?", (t["id"],))]
    return sorted(rows, key=lambda r: (-r["correct"], r["created_at"]))


def mine(t: dict, a) -> dict:
    """O‘quvchining natijasi. To‘g‘ri javoblar test yopilgach ochiladi, aks holda kalit boshqalarga tarqaladi."""
    return {"code": t["code"], "title": t["title"], "answers": a["answers"], "created_at": a["created_at"],
            **grade(t["key"], a["answers"]), "key": t["key"] if t["closed"] else None}
