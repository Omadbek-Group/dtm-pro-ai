"""Xatolar ustida ishlash: imtihonda noto‘g‘ri javob berilgan savollar bittalab qayta chiqadi. Ketma-ket mashq kunlari ham shu yerda.

Bu urinish (attempts) emas: takror savollar o‘rtacha ball, reyting va savol statistikasini o‘zgartirmaydi.
"""
import json
from datetime import date, timedelta

import exams

SCHEMA = """
CREATE TABLE IF NOT EXISTS xato(
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, qid INTEGER NOT NULL,
    ok INTEGER NOT NULL, at TEXT NOT NULL, PRIMARY KEY(user_id, qid));
CREATE TABLE IF NOT EXISTS faol_kun(
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, day TEXT NOT NULL, PRIMARY KEY(user_id, day));
"""
ATTEMPTS = 60      # shortcut: faqat oxirgi 60 ta imtihon xatolari, undan eskisi kerak bo‘lsa xatolar jadvalga yozib borilishi kerak


def queue(c, uid: int, now: str) -> list[dict]:
    """Hali tuzatilmagan xatolar: yangi imtihondagilar oldin, mashqda yana xato qilinganlar oxirida.
    `kind` — xato qilingan imtihon turi. exams.center_scope ichida chaqiriladi. Matnli savollar (passage) kirmaydi: ular matnsiz tushunarsiz."""
    last: dict[int, tuple[bool, str, str]] = {}
    for a in reversed(c.execute(
            "SELECT kind, detail, submitted_at FROM attempts a WHERE user_id=? AND status='submitted' "
            "AND NOT EXISTS(SELECT 1 FROM mocks m WHERE m.id=a.mock_id AND m.results_at>?) ORDER BY id DESC LIMIT ?", (uid, now, ATTEMPTS)).fetchall()):
        for q, d in json.loads(a["detail"] or "{}").items():
            if d.get("chosen"):                                       # bo‘sh qoldirilgani xato hisoblanmaydi
                last[int(q)] = (bool(d.get("is_correct")), a["submitted_at"], a["kind"])
    tried = {r["qid"]: r for r in c.execute("SELECT qid, ok, at FROM xato WHERE user_id=?", (uid,))}
    wrong = {q: at for q, (ok, at, _) in last.items() if not ok and not (q in tried and tried[q]["ok"] and tried[q]["at"] >= at)}
    if not wrong:
        return []
    rows = [{**r, "kind": last[r["id"]][2]} for r in c.execute(
        f"SELECT id, subject FROM questions WHERE id IN ({','.join('?' * len(wrong))}) AND passage_id IS NULL "
        f"AND {exams.center_sql()} AND {exams.open_sql()}", [*wrong])]
    again = {q for q in wrong if q in tried and tried[q]["at"] >= wrong[q]}
    rows.sort(key=lambda r: r["id"])
    rows.sort(key=lambda r: wrong[r["id"]], reverse=True)
    rows.sort(key=lambda r: tried[r["id"]]["at"] if r["id"] in again else "")
    return rows


def check(q, answer: str) -> bool:
    if (q["qtype"] or "mcq") == "text":
        return exams.text_ok(answer, q["answer"]) or exams.number_ok(answer, q["answer"])      # SAT: 0,5 va 1/2 bir xil
    return answer == q["answer"]


def mark_day(c, uid: int, now: str) -> None:
    c.execute("INSERT OR IGNORE INTO faol_kun(user_id,day) VALUES(?,?)", (uid, now[:10]))


def streak(c, uid: int, today: date) -> dict:
    """Ketma-ket mashq kunlari. Bugun hali mashq qilinmagan bo‘lsa, kechagacha bo‘lgan qator uzilmagan hisoblanadi."""
    days = {r[0] for r in c.execute(
        "SELECT day FROM faol_kun WHERE user_id=? UNION SELECT substr(submitted_at,1,10) FROM attempts WHERE user_id=? AND status='submitted' "
        "AND IFNULL(answers,'{}')<>'{}' UNION SELECT substr(created_at,1,10) FROM writings WHERE user_id=? "
        "UNION SELECT substr(submitted_at,1,10) FROM speakings WHERE user_id=? AND submitted_at IS NOT NULL", (uid,) * 4)}
    done = today.isoformat() in days
    d, n = today if done else today - timedelta(days=1), 0
    while d.isoformat() in days:
        n, d = n + 1, d - timedelta(days=1)
    return {"days": n, "today": done}
