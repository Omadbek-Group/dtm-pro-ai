"""
Imtihon dasturi: qaysi fanda qaysi bo‘limdan qancha savol tushadi va bu ma’lumot qayerdan olingan.

  cert     — Milliy sertifikat: BMBA (Bilim va malakalarni baholash agentligi) e’lon qilgan fan spetsifikatsiyalaridagi
             bo‘limlar va topshiriqlar soni.
  majburiy — DTM majburiy bloki, dtm — DTM mutaxassislik bloki: DTM e’lon qilgan foiz taqsimoti (abt.uz orqali).

Savollarning o‘zi rasmiy variantlardan ko‘chirilmagan: platforma tuzgan, faqat bo‘limi va ulushi dasturga mos.
"""
import random

SOURCES = {
    "bmba": {"title": "BMBA: umumta’lim fanlari test spetsifikatsiyalari", "short": "BMBA spetsifikatsiyasi",
             "url": "https://www.uzbmb.uz/page/tafsilot",
             "note": "Milliy sertifikat bo‘limlari va har bo‘limdagi savollar soni (Vazirlar Mahkamasining 646-son qarori asosida). "
                     "Hujjatlar idum.uz saytidagi nusxasidan o‘qilgan."},
    "dtm": {"title": "DTM: fan bo‘limlarining foiz taqsimoti", "short": "DTM taqsimoti",
            "url": "https://abt.uz/blog/mutaxassislik-fanlar-blokidagi-testlar-qaysi-mavzular-boyicha-tuziladi",
            "note": "Mutaxassislik va majburiy fanlar bo‘limlari ulushi. abt.uz va infoedu.uz saytlari DTM ma’lumoti sifatida bergan."},
    "tillar": {"title": "Kirish imtihoni: nemis tili test varianti tafsiloti", "short": "kirish imtihoni test tafsiloti (chet tili)",
               "url": "https://yep.uz/wp-content/uploads/2021/10/jazyk-1-3.pdf",
               "note": "30 savol: 14 grammatika, 4 leksika, 12 o‘qib tushunish. Xitoy tili uchun alohida hujjat topilmadi, "
                       "shuning uchun unda ham shu ulush olingan."},
    "format": {"title": "2026/2027 qabul: savollar soni va ballar", "short": "Qabul mezoni",
               "url": "https://talimxabarlari.uz/69060/",
               "note": "90 savol, 189 ball: majburiy fanlar 1,1 balldan, mutaxassislik 3,1 va 2,1 balldan."},
}

# DTM foizlari yig‘indisi 100 dan kam bo‘lsa, qolgani manbada «aralash/amaliy» savollar: ular bo‘limlarga ulushicha tarqaladi.
# (dastur, fan): [(bo‘lim, ulush, {bazadagi mavzular})]
PROFILES: dict[tuple[str, str], list[tuple[str, float, set]]] = {
    ("majburiy", "Ona tili"): [
        ("Imlo va tinish belgilari", 40, {"Imlo", "Punktuatsiya"}),
        ("Leksikologiya va uslubiyat", 40, {"Leksikologiya", "Leksika", "Frazeologiya", "Uslubiyat"}),
        ("Grammatika", 20, {"Morfemika", "Fonetika", "Morfologiya", "Sintaksis"})],
    ("majburiy", "Matematika"): [
        ("Sonlar va amallar", 40, {"Sonlar", "Kasrlar", "Ildiz"}),
        ("Foiz, proporsiya va tenglama", 30, {"Foiz", "Proporsiya", "Tenglama", "Kvadrat tenglama", "Matnli masala",
                                             "Tenglamalar sistemasi", "Ish masalasi", "Harakat masalasi"}),
        ("Geometriya", 30, {"Planimetriya", "Stereometriya"})],
    ("majburiy", "Tarix"): [
        ("Qadimgi davr va o‘rta asrlar", 40, {"Qadimgi davr", "Arablar davri", "Ilk o‘rta asrlar", "Mo‘g‘ullar bosqini",
                                              "Temuriylar davri"}),
        ("XVI asr – XX asr boshi", 40, {"Shayboniylar va Boburiylar", "Xonliklar davri", "Rossiya istilosi", "Jadidchilik"}),
        ("Sovet va mustaqillik davri", 20, {"Sovet davri", "Mustaqillik davri"})],
    ("dtm", "Ona tili"): [
        ("Ona tili", 60, {"Leksikologiya", "Leksika", "Frazeologiya", "Morfemika", "Fonetika", "Imlo", "Morfologiya",
                          "Sintaksis", "Punktuatsiya", "Uslubiyat", "So‘z yasalishi", "Yordamchi so‘zlar", "Undov so‘zlar",
                          "Fe’l nisbatlari", "Fe’lning vazifa shakllari", "Kelishiklar", "Gap bo‘laklari", "Qo‘shma gap",
                          "Juft so‘zlar"}),
        ("Adabiyot", 40, {"Adabiyot", "Adabiyot nazariyasi", "Mumtoz adabiyot"})],
    ("dtm", "Matematika"): [
        ("Sonlar va ular ustida amallar", 25, {"Sonlar", "Kasrlar", "Ildiz", "Foiz", "Proporsiya", "Matnli masala",
                                              "Ish masalasi", "Harakat masalasi", "To‘plamlar", "Kombinatorika", "Ehtimollik"}),
        ("Funksiya va algebraik ifodalar", 35, {"Tenglama", "Kvadrat tenglama", "Tenglamalar sistemasi", "Tengsizlik", "Modul",
                                               "Funksiya", "Kvadrat funksiya", "Algebraik ifoda", "Ko‘rsatkichli ifoda",
                                               "Ko‘rsatkichli tenglama", "Logarifm", "Progressiya", "Trigonometriya"}),
        ("Hosila va integral", 10, {"Hosila", "Integral", "Limit"}),
        ("Geometriya", 30, {"Planimetriya", "Stereometriya", "Vektorlar", "Koordinatalar"})],
    ("dtm", "Tarix"): [
        ("Siyosiy tarix", 55, {"Qadimgi davr", "Arablar davri", "Ilk o‘rta asrlar", "Mo‘g‘ullar bosqini", "Temuriylar davri",
                               "Shayboniylar va Boburiylar", "Xonliklar davri", "Rossiya istilosi", "Jadidchilik",
                               "Sovet davri", "Mustaqillik davri"}),
        ("Ijtimoiy-iqtisodiy tarix", 15, {"Ijtimoiy-iqtisodiy tarix"}),
        ("Madaniy hayot", 12, {"Madaniyat tarixi"})],
    ("dtm", "Fizika"): [
        ("Mexanika", 35, {"Kinematika", "Dinamika", "Statika", "Saqlanish qonunlari", "Ish va quvvat", "Gidrostatika",
                          "Tebranishlar", "To‘lqinlar"}),
        ("Molekulyar fizika va termodinamika", 25, {"Molekulyar fizika", "Termodinamika"}),
        ("Elektromagnetizm", 30, {"Elektrostatika", "O‘zgarmas tok", "Magnetizm"}),
        ("Optika, atom va yadro fizikasi", 10, {"Optika", "Kvant fizikasi", "Atom yadrosi"})],
    ("dtm", "Biologiya"): [
        ("Botanika, zoologiya, odam va salomatlik", 40, {"Botanika", "Zoologiya", "Odam anatomiyasi", "Mikrobiologiya"}),
        ("Sitologiya, genetika, biotexnologiya", 30, {"Hujayra", "Molekulyar biologiya", "Hujayra bo‘linishi", "Genetika",
                                                     "Fotosintez"}),
        ("Evolyutsiya, ekologiya va biosfera", 30, {"Evolyutsiya", "Ekologiya"})],
    ("dtm", "Kimyo"): [
        ("Umumiy kimyo", 40, {"Mol tushunchasi", "Gaz qonunlari", "Eritmalar", "Massa ulushi", "Oksidlanish darajasi",
                              "Atom tuzilishi", "Kimyoviy bog‘", "Gidroliz", "Reaksiya bo‘yicha hisob", "Kimyoviy muvozanat",
                              "Reaksiya tezligi", "Elektroliz"}),
        ("Anorganik kimyo", 25, {"Anorganik birikmalar", "Metallar", "Metallmaslar", "Neytrallanish", "Kimyoviy tahlil"}),
        ("Organik kimyo", 15, {"Organik kimyo", "Uglevodlar", "Izomeriya", "Oqsillar"})],
    ("dtm", "Ingliz tili"): [
        ("Grammatika", 45, {"Tenses", "Conditionals", "Passive voice", "Gerund / infinitive", "Articles", "Comparison",
                            "Reported speech", "Modal verbs", "Agreement", "Wishes", "Relative clauses", "Quantifiers",
                            "Prepositions", "Inversion", "Subjunctive", "Grammar"}),
        ("O‘qib tushunish", 45, {"Reading"}),
        ("Leksika", 10, {"Vocabulary", "Phrasal verbs", "Word formation", "Spelling"})],
    ("dtm", "Nemis tili"): [
        ("Grammatika", 47, {"Ot va artikl", "Predloglar", "Olmoshlar", "Sifat va ravish", "Fe’l", "Gap qurilishi", "Infinitiv"}),
        ("Leksika", 13, {"Leksika", "So‘z yasalishi"}),
        ("O‘qib tushunish", 40, {"O‘qib tushunish"})],
    ("dtm", "Xitoy tili"): [
        ("Grammatika", 47, {"Hisob so‘zlar", "Yuklamalar", "Fe’l", "Gap qurilishi", "Predloglar", "Qiyoslash"}),
        ("Leksika", 13, {"Leksika"}),
        ("O‘qib tushunish", 40, {"O‘qib tushunish"})],
    ("cert", "Kimyo"): [
        ("Umumiy kimyo", 15, {"Mol tushunchasi", "Asosiy tushunchalar", "Gaz qonunlari", "Gaz aralashmalari", "Eritmalar",
                              "Massa ulushi", "Oksidlanish darajasi", "Oksidlanish-qaytarilish", "Atom tuzilishi",
                              "Davriy qonun", "Davriy sistema", "Kimyoviy bog‘", "Gidroliz", "Reaksiya bo‘yicha hisob",
                              "Reaksiya turlari", "Kimyoviy muvozanat", "Reaksiya tezligi", "Elektroliz", "Elektrokimyo"}),
        ("Anorganik kimyo", 7, {"Anorganik birikmalar", "Metallar", "Metallmaslar", "Neytrallanish", "Kislota va asoslar",
                                "Oksidlar", "Tuzlar", "Kimyoviy ishlab chiqarish", "Suvning qattiqligi"}),
        ("Organik kimyo", 12, {"Organik kimyo", "Uglevodlar", "Izomeriya", "Oqsillar", "Nomenklatura"}),
        ("Kimyoviy tahlil", 3, {"Kimyoviy tahlil"})],
    ("cert", "Biologiya"): [
        ("Tiriklik xilma-xilligi, o‘simlik va hayvonot dunyosi", 9, {"Mikrobiologiya", "Mikologiya", "Botanika", "Zoologiya"}),
        ("Hujayra, genetika va biotexnologiya", 10, {"Hujayra", "Sitologiya", "Biokimyo", "Molekulyar biologiya",
                                                    "Energiya almashinuvi", "Fotosintez", "Hujayra bo‘linishi", "Genetika"}),
        ("Odam organizmi", 4, {"Odam anatomiyasi", "Odam fiziologiyasi"}),
        ("Tur va populyatsiya darajasi, evolyutsiya", 5, {"Evolyutsiya"}),
        ("Ekosistema va biosfera", 4, {"Ekologiya"})],
    ("cert", "Matematika"): [
        ("Sonlar va amallar", 2, {"Sonlar", "Kasrlar", "Sonlar nazariyasi"}),
        ("Algebraik shakl almashtirishlar", 11, {"Ildiz", "Foiz", "Foizlar", "Proporsiya", "Matnli masala", "Ish masalasi",
                                                "Harakat masalasi", "Algebraik ifoda", "Ko‘rsatkichli ifoda", "Logarifm",
                                                "Logarifmlar", "Progressiya", "Progressiyalar", "Trigonometriya"}),
        ("Tenglama va tengsizliklar", 8, {"Tenglama", "Kvadrat tenglama", "Tenglamalar sistemasi", "Tengsizlik", "Tengsizliklar",
                                         "Modul", "Modulli tenglama", "Parametr", "Ko‘rsatkichli tenglama",
                                         "Ko‘rsatkichli tengsizlik", "Logarifmik tenglama", "Trigonometrik tenglama"}),
        ("Funksiyalar", 3, {"Funksiya", "Kvadrat funksiya", "Funksiya xossalari", "Aniqlanish sohasi"}),
        ("Matematik analiz asoslari", 4, {"Hosila", "Integral", "Limit", "Urinma"}),
        ("Geometriya", 14, {"Planimetriya", "Stereometriya", "Vektorlar", "Koordinatalar", "Analitik geometriya",
                            "Ko‘pburchaklar", "Aylana"}),
        ("To‘plam, kombinatorika va ehtimollik", 3, {"To‘plamlar", "Kombinatorika", "Ehtimollik"})],
    ("cert", "Fizika"): [
        ("Mexanika", 13, {"Kinematika", "Dinamika", "Statika", "Energiya", "Impuls", "Quvvat", "Aylanma harakat", "Tortishish",
                          "Saqlanish qonunlari", "Ish va quvvat", "Gidrostatika", "Tebranishlar", "To‘lqinlar"}),
        ("Molekulyar fizika va termodinamika", 7, {"Molekulyar fizika", "Termodinamika", "Gaz qonunlari", "Issiqlik miqdori"}),
        ("Elektr va magnetizm", 12, {"Elektrostatika", "O‘zgarmas tok", "Elektr zanjiri", "Elektr quvvati", "Kondensator",
                                     "Magnetizm", "Magnit maydon", "O‘zinduksiya", "Transformator",
                                     "Elektromagnit tebranishlar"}),
        ("Optika va nisbiylik nazariyasi", 5, {"Optika", "Linzalar"}),
        ("Kvant, atom va yadro fizikasi", 4, {"Kvant fizikasi", "Atom yadrosi", "Yadro fizikasi"})],
    ("cert", "Tarix"): [
        ("Siyosiy tarix", 29, {"Qadimgi davr", "Arablar davri", "Arab istilosi", "Ilk o‘rta asrlar", "Somoniylar",
                               "Mo‘g‘ul bosqini", "Mo‘g‘ullar bosqini", "Sarbadorlar", "Amir Temur", "Temuriylar",
                               "Temuriylar davri", "Boburiylar", "Shayboniylar", "Shayboniylar va Boburiylar", "Xonliklar",
                               "Xonliklar davri", "Rossiya istilosi", "Milliy ozodlik harakatlari", "Jadidchilik",
                               "Sovet davri", "Mustaqillik davri"}),
        ("Ijtimoiy-iqtisodiy tarix", 7, {"Ijtimoiy-iqtisodiy tarix"}),
        ("Madaniy tarix", 6, {"Madaniyat tarixi"})],
}

_KNOWN: dict[str, set] = {}
for (_p, _s), _secs in PROFILES.items():
    _KNOWN.setdefault(_s, set()).update(*(t for _, _, t in _secs))


def section(profile: str, subject: str, topic: str) -> str | None:
    return next((name for name, _, topics in PROFILES.get((profile, subject), []) if topic in topics), None)


def _quotas(weights: list[float], n: int) -> list[int]:
    """n ta savolni ulushga qarab bo‘ladi, yig‘indi aniq n (eng katta qoldiq usuli)."""
    total = sum(weights)
    if not total:
        return [0] * len(weights)
    exact = [n * w / total for w in weights]
    out = [int(x) for x in exact]
    for i in sorted(range(len(exact)), key=lambda i: out[i] - exact[i])[:n - sum(out)]:
        out[i] += 1
    return out


def pick(rows: list[tuple[int, str]], n: int, profile: str | None, subject: str) -> list[int]:
    """rows — (savol id, mavzu). Rasmiy bo‘lim ulushiga mos n ta savol. Mavzusi dasturda yo‘q savollar (o‘qituvchi
    qo‘shgan) bazadagi ulushicha tushadi; bo‘limda savol yetmasa qolgan joy boshqa bo‘limlardan to‘ladi."""
    secs = PROFILES.get((profile, subject))
    if not secs:
        return random.sample([i for i, _ in rows], min(n, len(rows)))
    own = [i for i, t in rows if t not in _KNOWN[subject]]
    groups = [[i for i, t in rows if t in topics] for _, _, topics in secs]
    inside = sum(map(len, groups))
    n_own = round(n * len(own) / (len(own) + inside)) if own else 0
    picked = random.sample(own, min(n_own, len(own)))
    for g, k in zip(groups, _quotas([w for _, w, _ in secs], n - len(picked))):
        picked += random.sample(g, min(k, len(g)))
    # yetmagan joy: avval dastur ichidagi bo‘limlar, keyin o‘qituvchi savollari, oxirida shu fanning qolgan mavzulari
    for reserve in ([i for g in groups for i in g], own, [i for i, _ in rows]):
        have = set(picked)
        rest = [i for i in reserve if i not in have]
        picked += random.sample(rest, min(n - len(picked), len(rest)))
    return picked


def source_key(profile: str, subject: str) -> str:
    return "bmba" if profile == "cert" else "tillar" if subject in ("Nemis tili", "Xitoy tili") else "dtm"


def sources(subjects) -> list[dict]:
    """Natija sahifasi uchun: shu imtihondagi fanlar dasturlarining manbalari."""
    used = {source_key(p, s) for s in subjects for p, s2 in PROFILES if s2 == s}
    return [SOURCES[k] for k in ("dtm", "tillar", "bmba") if k in used]


def origin(q, profile: str | None = None) -> str:
    """Savol manbasi, o‘quvchi va o‘qituvchi ko‘radigan bir qator matn. profile — savol tushgan imtihon dasturi."""
    if q["center_id"]:
        return "O‘quv markazi savoli"
    order = ("dtm", "majburiy", "cert") if q["pool"] == "dtm" else ("cert", "dtm", "majburiy")
    for p in (profile, *order):
        name = section(p, q["subject"], q["topic"] or "")
        if name:
            return f"DTM PRO savoli. Dastur: {SOURCES[source_key(p, q['subject'])]['short']}, «{name}» bo‘limi"
    return "DTM PRO savoli"


def programs(subject: str) -> list[dict]:
    """Savollar bazasi sahifasi uchun: shu fan dasturlari, bo‘lim ulushlari (foizda) va manbasi."""
    title = {"majburiy": "DTM: majburiy blok", "dtm": "DTM: mutaxassislik", "cert": "Milliy sertifikat"}
    out = []
    for p in ("majburiy", "dtm", "cert"):
        secs = PROFILES.get((p, subject))
        if secs:
            total = sum(w for _, w, _ in secs) if p == "cert" else 100     # cert — savollar soni, qolganlari — foiz
            sections = [{"name": n, "percent": round(w / total * 100)} for n, w, _ in secs]
            rest = 100 - sum(s["percent"] for s in sections)
            if p != "cert" and rest > 0:
                sections.append({"name": "Aralash va amaliy savollar", "percent": rest})
            out.append({"title": title[p], "source": SOURCES[source_key(p, subject)], "sections": sections})
    return out
