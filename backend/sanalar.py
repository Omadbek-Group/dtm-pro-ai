"""Rasmiy imtihon sanalari va qancha kun qolgani: bosh sahifa tepasida, «Yangiliklar»da va botda (/sanalar).

Sanalar Bilim va malakalarni baholash agentligi (@BaholashUz) e’lonlaridan qo‘lda ko‘chirilgan, har birida manbasi bor.
Agentlik sanani o‘zgartirsa yoki yangi e’lon chiqsa, shu faylning o‘zi tuzatiladi. O‘tib ketgan imtihon o‘zi yo‘qoladi.
shortcut: jadval qo‘lda yangilanadi, 2027-yil 2-yarim yilligi e’loni chiqqanda qatorlar qo‘shilsin.
"""
from datetime import date

import exams

OYLAR = ("yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr")
TIL, FAN, DTM = (f"https://t.me/BaholashUz/{n}" for n in (12555, 12556, 12596))
MAKTAB = "https://gov.uz/oz/ima/news/view/181359"
D = date.fromisoformat
_TIL = ("Ingliz tili", "Nemis tili", "Arab tili", "Turk tili")      # saytdagi fanlardan har oyda bori; koreys va xitoy tili ayrim oylarda

# (nomi, fanlar, ro‘yxat boshi, ro‘yxat oxiri, to‘lov oxiri, imtihon boshi, imtihon oxiri, izoh, manba). Fanlar bo‘sh — hammaga tegishli.
JADVAL = [
    ("Chet tili sertifikati: yanvar", (*_TIL, "Koreys tili"), "2026-12-16", "2026-12-28", "2026-12-29", "2027-01-09", "2027-01-22",
     "Ingliz, turk, arab, koreys, dariy, nemis, fransuz tillari", TIL),
    ("Chet tili sertifikati: fevral", (*_TIL, "Xitoy tili"), "2026-12-22", "2027-01-09", "2027-01-10", "2027-02-06", "2027-02-19",
     "Ingliz, turk, arab, xitoy, fors, urdu, nemis, fransuz tillari", TIL),
    ("Chet tili sertifikati: aprel", (*_TIL, "Xitoy tili", "Koreys tili"), "2026-12-22", "2027-03-24", "2027-03-25", "2027-04-10", "2027-04-30",
     "Ingliz, nemis, fransuz, koreys, xitoy, yapon, arab, turk va boshqa tillar", TIL),
    ("Milliy sertifikat: Fizika, Geografiya", ("Fizika", "Geografiya"), "2026-12-28", "2027-01-11", "2027-01-12", "2027-01-23", "2027-02-05", "", FAN),
    ("Milliy sertifikat: Biologiya, Kimyo", ("Biologiya", "Kimyo"), "2026-12-28", "2027-01-23", "2027-01-24", "2027-02-13", "2027-03-07", "", FAN),
    ("Milliy sertifikat: Ona tili, Huquqshunoslik", ("Ona tili", "Rus tili", "Huquqshunoslik"), "2027-02-05", "2027-02-20", "2027-02-21",
     "2027-03-13", "2027-04-11", "Ona tili va adabiyot: o‘zbek, rus, qoraqalpoq", FAN),
    ("Milliy sertifikat: Matematika, Tarix", ("Matematika", "Tarix"), "2027-02-05", "2027-04-03", "2027-04-04", "2027-04-24", "2027-05-08", "", FAN),
    ("DTM: bakalavriatga qabul 2027", (), "2027-06-05", None, None, None, None, "Test kunlari hali e’lon qilinmagan", DTM),
]
# Sanasi hali e’lon qilinmagan: o‘tgan yilgisi taxmin uchun ko‘rsatiladi. Bu qatorlar yangi sana chiqqanda JADVALga o‘tadi.
KUTILMOQDA = [
    ("Prezident maktablari 2027", "2026-yilda arizalar 25-maydan 14-iyungacha olingan, birinchi bosqich 25-iyunda bo‘lgan", MAKTAB),
    ("Al-Xorazmiy maktabi 2027", "2026-yilda arizalar 15-maydan 4-iyungacha olingan, imtihon iyul boshida bo‘lgan", MAKTAB),
]


def kun(d: date) -> str:
    return f"{d.day}-{OYLAR[d.month - 1]}"


def oraliq(a: date, b: date) -> str:
    return f"{kun(a)} – {kun(b)}" if a.month != b.month else f"{a.day}–{kun(b)}"


def keyingi(bugun: date, ochiladi: date, boshi, oxiri) -> tuple[int, str] | None:
    """(necha kun, nimagacha). Imtihon sanasi bo‘lsa unga, bo‘lmasa ro‘yxat ochilishiga sanaydi; hammasi o‘tgan bo‘lsa None."""
    if boshi:
        return None if bugun > oxiri else (max((boshi - bugun).days, 0), "imtihongacha" if bugun < boshi else "imtihonlar ketmoqda")
    if bugun < ochiladi:
        return (ochiladi - bugun).days, "ro‘yxat ochilguncha"
    return 0, "ro‘yxat ochilgan"


def royxat_holati(bugun: date, ochiladi: date, yopiladi, tolov) -> tuple[str, str]:
    """(holat, matn): soon — hali ochilmagan, open — ochiq, pay — faqat to‘lov qolgan, closed — tugagan."""
    if bugun < ochiladi:
        return "soon", f"Ro‘yxat {kun(ochiladi)}da ochiladi" + (f", {kun(yopiladi)}gacha" if yopiladi else "")
    if not yopiladi:
        return "open", "Ro‘yxat ochiq: my.gov.uz"
    qoldi = (yopiladi - bugun).days
    if qoldi >= 0:
        return "open", f"Ro‘yxat ochiq: {kun(yopiladi)}gacha, " + ("bugun oxirgi kun" if not qoldi else f"{qoldi} kun qoldi")
    return ("pay", f"Ro‘yxat yopilgan, to‘lov {kun(tolov)}gacha") if bugun <= tolov else ("closed", "Ro‘yxat yopilgan")


def royxat(bugun: date, fanlar=()) -> dict:
    """fanlar — foydalanuvchining fanlari: ularniki (va hammaga tegishlisi) mine=True bo‘lib tepada turadi. Fani yo‘qqa (bosh admin) hammasi o‘ziniki."""
    fanlar, rows = [f for f in fanlar if f], []
    for nom, subjects, *sana, izoh, manba in JADVAL:
        ochiladi, yopiladi, tolov, boshi, oxiri = (D(s) if s else None for s in sana)
        if not (left := keyingi(bugun, ochiladi, boshi, oxiri)):
            continue
        holat, matn = royxat_holati(bugun, ochiladi, yopiladi, tolov)
        rows.append({"title": nom, "mine": not subjects or not fanlar or any(s in subjects for s in fanlar), "days": left[0], "until": left[1],
                     "when": oraliq(boshi, oxiri) if boshi else "", "reg": holat, "reg_text": matn, "note": izoh, "url": manba,
                     "_tartib": boshi or ochiladi})
    # yozilib bo‘lmaydigan imtihon hali yozilsa bo‘ladiganidan pastda turadi
    rows.sort(key=lambda r: (not r["mine"], r["reg"] == "closed", r.pop("_tartib")))
    return {"rows": rows, "waiting": [{"title": t, "note": n, "url": u} for t, n, u in KUTILMOQDA]}


def bot_text(d: dict) -> str:
    hammasi = all(r["mine"] for r in d["rows"])      # fan tanlanmagan: hamma qatorga yulduzcha qo‘yishning ma’nosi yo‘q

    def qator(r):
        bosh = f"⏳ {r['days']} kun: {r['until']}" if r["days"] else f"🔔 {r['until'].capitalize()}"
        return "\n".join(x for x in (f"{'⭐️ ' if r['mine'] and not hammasi else ''}{r['title']}", bosh, f"📅 {r['when']}" if r["when"] else "",
                                     f"📝 {r['reg_text']}", r["note"]) if x)
    return ("📅 Imtihon sanalari: necha kun qoldi\n\n" + "\n\n".join(map(qator, d["rows"]))
            + "\n\nSanasi hali e’lon qilinmagan:\n" + "\n".join(f"▫️ {w['title']}: {w['note']}" for w in d["waiting"])
            + "\n\nManba: @BaholashUz. Sanalar o‘zgarishi mumkin, aniq kun imtihon oldidan e’lon qilinadi. Ro‘yxatdan o‘tish: my.gov.uz")


def maktab_text() -> str:
    """/maktab: formatlar exams.MAKTAB dan olinadi, saytdagi bilan bir xil."""
    return ("🏫 Maktabga tayyorlov: Prezident va al-Xorazmiy maktablari, 5-sinfga\n\n"
            + "\n".join(f"▫️ {nom}: {sum(sum(n) for _, _, n in bloklar)} savol, {daqiqa} daqiqa" for nom, daqiqa, bloklar in exams.MAKTAB.values())
            + "\n\nShu yerda 10 savollik mashq qiling yoki to‘liq testni ilovada ishlang. Savollarni o‘zimiz tuzganmiz, rasmiy variant emas.")
