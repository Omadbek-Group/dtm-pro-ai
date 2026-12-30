"""«Yilnoma»: o‘quvchining yil yakuni. Faqat bazadagi haqiqiy ishlardan hisoblanadi, hech narsa to‘qilmaydi.

Hisob uchun natijasi e’lon qilingan urinishlar beriladi: yashirin mock natijasi bu yerdan ham bilinib qolmasligi kerak.
"""
import json
from datetime import date, timedelta

import exams

KUCHLI = 50             # shundan past foizli mavzu «kuchli» deb ko‘rsatilmaydi
MAVZU_ENG_KAM = 3       # shundan kam savol bo‘lsa mavzu haqida xulosa chiqarilmaydi
VARAQ = 600             # ekrandagi doirachalar soni: ko‘pi telefonda ko‘rinmay ketadi
NUQTA = 12              # o‘sish chizig‘idagi natijalar

# o‘quvchi ish qilgan vaqtlar: kun va soat shulardan olinadi
VAQTLAR = """
SELECT started_at FROM attempts WHERE user_id=:u AND status='submitted' AND IFNULL(answers,'{}')<>'{}'
UNION ALL SELECT created_at FROM writings WHERE user_id=:u
UNION ALL SELECT submitted_at FROM speakings WHERE user_id=:u AND submitted_at IS NOT NULL
UNION ALL SELECT at FROM mashq WHERE user_id=:u
UNION ALL SELECT at FROM xato WHERE user_id=:u
UNION ALL SELECT done_at FROM lesson_done WHERE user_id=:u
UNION ALL SELECT day FROM faol_kun WHERE user_id=:u"""


def qaysi_yil(bugun: date) -> int:
    """Yanvar oxirigacha o‘tgan yil yakuni ko‘rsatiladi."""
    return (bugun - timedelta(days=31)).year


def foiz(togri: int, jami: int) -> int:
    return round(100 * togri / jami) if jami else 0


def eng_uzun_qator(kunlar: set[str]) -> int:
    eng, n, oldin = 0, 0, None
    for k in sorted(map(date.fromisoformat, kunlar)):
        n = n + 1 if oldin and k - oldin == timedelta(days=1) else 1
        eng, oldin = max(eng, n), k
    return eng


def javoblar(urinishlar) -> list[tuple[int, bool]]:
    """(savol, to‘g‘rimi) — yechilgan tartibda. Bo‘sh qoldirilgani kirmaydi."""
    return [(int(q), bool(d.get("is_correct"))) for a in urinishlar
            for q, d in json.loads(a["detail"] or "{}").items() if d.get("chosen")]


def guruhla(juftlar) -> list[dict]:
    """[(kalit, to‘g‘rimi)] → har kalit bo‘yicha soni va foizi."""
    hisob: dict = {}
    for k, ok in juftlar:
        soni, togri = hisob.get(k, (0, 0))
        hisob[k] = (soni + 1, togri + ok)
    return [{"kalit": k, "soni": s, "foiz": foiz(t, s)} for k, (s, t) in hisob.items()]


def mavzular(c, javob: list[tuple[int, bool]]) -> tuple[list[dict], list[dict]]:
    """(fanlar — ko‘p ishlangani oldin, mavzular — kuchlisi oldin)."""
    ids = [*{q for q, _ in javob}]
    savol = {r["id"]: r for r in c.execute(f"SELECT id, subject, topic FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids)}
    bor = [(savol[q], ok) for q, ok in javob if q in savol]
    fanlar = [{"nom": g["kalit"], "soni": g["soni"], "foiz": g["foiz"]} for g in guruhla((s["subject"], ok) for s, ok in bor)]
    mavzu = [{"fan": g["kalit"][0], "nom": g["kalit"][1], "soni": g["soni"], "foiz": g["foiz"]}
             for g in guruhla(((s["subject"], s["topic"]), ok) for s, ok in bor if s["topic"]) if g["soni"] >= MAVZU_ENG_KAM]
    return (sorted(fanlar, key=lambda f: -f["soni"]), sorted(mavzu, key=lambda m: (-m["foiz"], -m["soni"], m["nom"])))


def osish(urinishlar) -> dict | None:
    """Eng ko‘p topshirilgan bitta imtihon turi: har xil imtihon foizlarini solishtirib bo‘lmaydi."""
    guruh: dict = {}
    for a in urinishlar:
        if a["percent"] is not None:
            guruh.setdefault((a["kind"], a["subject"] or a["pair"] or ""), []).append(a)
    if not guruh:
        return None
    (tur, fan), eng = max(guruh.items(), key=lambda g: (len(g[1]), g[0][0] != "quiz"))
    natija = [round(exams.foiz(tur, a["percent"])) for a in eng]
    return {"tur": tur, "fan": fan.replace("|", " + "), "nuqtalar": natija[-NUQTA:], "birinchi": natija[0], "eng": max(natija), "soni": len(natija)}


def xarakter(vaqtlar: list[str], qator: int, savollar: int, aniqlik: int, o: dict | None, fanlar: int = 1) -> dict:
    """O‘quvchining odati. Birinchi mos kelgani olinadi, `son` — kartadagi isbot."""
    soatlar = [int(v[11:13]) for v in vaqtlar if len(v) > 12]
    ulush = lambda shart: foiz(sum(map(shart, soatlar)), len(soatlar)) if len(soatlar) >= 3 else 0   # noqa: E731
    tun, tong = ulush(lambda s: s >= 21 or s < 5), ulush(lambda s: 5 <= s < 10)
    osgan = o["eng"] - o["birinchi"] if o else 0
    kuniga = round(savollar / max(1, len({v[:10] for v in vaqtlar})))
    for nom, mos, son in (("marafon", qator >= 3, qator), ("raketa", osgan >= 15, osgan), ("mergan", savollar >= 20 and aniqlik >= 70, aniqlik),
                          ("tun", tun >= 50, tun), ("tong", tong >= 50, tong),
                          ("boron", kuniga >= 40, kuniga), ("qirrali", fanlar >= 3, fanlar)):
        if mos:
            return {"tur": nom, "son": son}
    return {"tur": "kashfiyot", "son": savollar}


def ortda(c, uid: int, dan: str, gacha: str) -> int:
    """Shu yili test yechgan o‘quvchilarning necha foizidan ko‘p test yechgan."""
    soni = dict(c.execute("SELECT user_id, COUNT(*) FROM attempts WHERE status='submitted' AND IFNULL(answers,'{}')<>'{}' "
                          "AND started_at>=? AND started_at<? GROUP BY user_id", (dan, gacha)).fetchall())
    meniki = soni.pop(uid, 0)
    return foiz(sum(n < meniki for n in soni.values()), len(soni))


def hisobla(c, uid: int, bugun: date, urinishlar) -> dict:
    """`urinishlar` — natijasi ko‘rinadigan hamma topshirilgan ishlar, eskisi oldin."""
    yil = qaysi_yil(bugun)
    dan, gacha = f"{yil}-01-01", f"{yil + 1}-01-01"
    vaqtlar = sorted(r[0] for r in c.execute(VAQTLAR, {"u": uid}) if r[0] and dan <= r[0] < gacha)
    shu_yil = [a for a in urinishlar if dan <= a["started_at"] < gacha and (a["answers"] or "{}") != "{}"]
    javob = javoblar(shu_yil)
    if not javob:
        return {"yil": yil, "tayyor": False}
    togri = sum(ok for _, ok in javob)
    kunlar = {v[:10] for v in vaqtlar}
    fanlar, mavzu = mavzular(c, javob)
    o, qator = osish(shu_yil), eng_uzun_qator(kunlar)
    return {
        "yil": yil, "tayyor": True, "birinchi_kun": vaqtlar[0][:10], "kunlar": len(kunlar), "qator": qator,
        "testlar": len(shu_yil), "savollar": len(javob), "togri": togri, "aniqlik": foiz(togri, len(javob)),
        "varaq": "".join("1" if ok else "0" for _, ok in javob[-VARAQ:]), "ortda": ortda(c, uid, dan, gacha),
        "fanlar": fanlar[:3], "mavzular": [m for m in mavzu if m["foiz"] >= KUCHLI][:5], "zaif": mavzu[-1] if mavzu and mavzu[-1]["foiz"] < 70 else None,
        "osish": o, "xarakter": xarakter(vaqtlar, qator, len(javob), foiz(togri, len(javob)), o, len(fanlar)),
    }
