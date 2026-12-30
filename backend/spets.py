"""
Imtihon dasturi: qaysi fanda qaysi bo‘limdan qancha savol tushadi va bu ma’lumot qayerdan olingan.

  cert     — Milliy sertifikat: BMBA (Bilim va malakalarni baholash agentligi) e’lon qilgan fan spetsifikatsiyalaridagi
             bo‘limlar va topshiriqlar soni.
  majburiy — DTM majburiy bloki, dtm — DTM mutaxassislik bloki: Tarix, Kimyo, Geografiya, Rus tili va chet tillarida agentlikning rasmiy
             test tafsilotidagi savollar soni, qolganlarida DTM e’lon qilgan foiz taqsimoti (abt.uz orqali).

Savollarning o‘zi rasmiy variantlardan ko‘chirilmagan: platforma tuzgan, faqat bo‘limi va ulushi dasturga mos.
"""
import contextvars
import random

SOURCES = {
    "bmba": {"title": "BMBA: umumta’lim fanlari test spetsifikatsiyalari", "short": "BMBA spetsifikatsiyasi",
             "url": "https://www.uzbmb.uz/page/tafsilot",
             "note": "Milliy sertifikat bo‘limlari va har bo‘limdagi savollar soni (Vazirlar Mahkamasining 646-son qarori asosida). "
                     "Hujjatlar idum.uz saytidagi nusxasidan o‘qilgan."},
    "dtm": {"title": "DTM: fan bo‘limlarining foiz taqsimoti", "short": "DTM taqsimoti",
            "url": "https://abt.uz/blog/mutaxassislik-fanlar-blokidagi-testlar-qaysi-mavzular-boyicha-tuziladi",
            "note": "Mutaxassislik va majburiy fanlar bo‘limlari ulushi. abt.uz va infoedu.uz saytlari DTM ma’lumoti sifatida bergan."},
    "tafsilot": {"title": "Kirish imtihoni: fanlar bo‘yicha test varianti tafsilotlari", "short": "kirish imtihoni test tafsiloti",
                 "url": "https://yep.uz/ru/2021/10/p448/",
                 "note": "Bo‘limlardagi savollar soni Davlat test markazi hujjatidan (2021). Chet tillarida 14 grammatika, 4 leksika, "
                         "12 o‘qib tushunish; tinglash, gapirish va yozish yo‘q (uzbmb.uz/post/view/chet-tili-test). "
                         "Xitoy, koreys, arab va turk tili uchun alohida hujjat topilmadi, ularda ham shu ulush olingan."},
    "platforma": {"title": "Huquqshunoslik: bo‘limlar ulushi platforma taqsimoti", "short": "DTM PRO taqsimoti",
                  "url": "https://www.uzbmb.uz/page/tafsilot",
                  "note": "Bu fanning rasmiy test tafsiloti topilmadi, bo‘limlar va ulushini o‘zimiz belgiladik. Rasmiy hujjatlar agentlik sahifasida chiqadi."},
    "sat": {"title": "College Board: SAT tuzilishi", "short": "College Board",
            "url": "https://satsuite.collegeboard.org/sat/whats-on-the-test/structure",
            "note": "Raqamli SAT: Reading and Writing 54 savol, 64 daqiqa; Math 44 savol, 70 daqiqa. Math bo‘limlari ulushi College Board "
                    "sahifasidagi oraliqqa mos, Reading and Writing bo‘limlari ulushi taxminiy."},
    "format": {"title": "2026/2027 qabul: savollar soni va ballar", "short": "Qabul mezoni",
               "url": "https://talimxabarlari.uz/69060/",
               "note": "Vazirlikning 2026-yil 13-martdagi 105-son buyrug‘i. 90 savol, 189 ball: majburiy fanlar 1,1 balldan, mutaxassislik 3,1 va 2,1 balldan."},
}

# Ulush — foiz yoki rasmiy tafsilotdagi savollar soni.
# (dastur, fan): [(bo‘lim, ulush, {bazadagi mavzular})]
PROFILES: dict[tuple[str, str], list[tuple[str, float, set]]] = {
    ("sat", "Ingliz tili"): [      # raqamli SATdagi tartibda
        ("Craft and Structure", 14, {"Words in Context", "Text Structure and Purpose", "Cross-Text Connections"}),
        ("Information and Ideas", 14, {"Central Ideas and Details", "Command of Evidence", "Inferences"}),
        ("Standard English Conventions", 14, {"Boundaries", "Form, Structure, and Sense"}),
        ("Expression of Ideas", 12, {"Transitions", "Rhetorical Synthesis"})],
    ("sat", "Matematika"): [
        ("Algebra", 15, {"Linear Equations in One Variable", "Linear Functions", "Linear Equations in Two Variables",
                         "Systems of Linear Equations", "Linear Inequalities"}),
        ("Advanced Math", 15, {"Equivalent Expressions", "Nonlinear Equations and Systems", "Nonlinear Functions"}),
        ("Problem-Solving and Data Analysis", 7, {"Ratios, Rates, and Units", "Percentages", "Data and Statistics", "Probability and Inference"}),
        ("Geometry and Trigonometry", 7, {"Area and Volume", "Lines, Angles, and Triangles", "Right Triangles and Trigonometry", "Circles"})],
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
        ("Qadimgi davr", 2, {"Qadimgi davr"}),
        ("O‘rta asrlar", 4, {"Arablar davri", "Ilk o‘rta asrlar", "Mo‘g‘ullar bosqini", "Temuriylar davri"}),
        ("Xonliklar davri", 4, {"Shayboniylar va Boburiylar", "Xonliklar davri"}),
        ("Chor Rossiyasi davri", 3, {"Rossiya istilosi", "Jadidchilik"}),
        ("Sovet va mustaqillik davri", 2, {"Sovet davri", "Mustaqillik davri"})],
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
        ("Siyosiy tarix", 18, {"Jahon tarixi", "Qadimgi davr", "Arablar davri", "Ilk o‘rta asrlar", "Mo‘g‘ullar bosqini", "Temuriylar davri",
                               "Shayboniylar va Boburiylar", "Xonliklar davri", "Rossiya istilosi", "Jadidchilik",
                               "Sovet davri", "Mustaqillik davri"}),
        ("Ijtimoiy-iqtisodiy tarix", 4, {"Ijtimoiy-iqtisodiy tarix"}),
        ("Madaniyat tarixi", 4, {"Madaniyat tarixi"}),
        ("Amaliy topshiriqlar", 4, {"Amaliy topshiriqlar"})],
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
        ("Umumiy kimyo", 12, {"Mol tushunchasi", "Gaz qonunlari", "Eritmalar", "Massa ulushi", "Oksidlanish darajasi",
                              "Atom tuzilishi", "Kimyoviy bog‘", "Gidroliz", "Reaksiya bo‘yicha hisob", "Kimyoviy muvozanat",
                              "Reaksiya tezligi", "Elektroliz"}),
        ("Anorganik kimyo", 9, {"Anorganik birikmalar", "Metallar", "Metallmaslar", "Neytrallanish"}),
        ("Organik kimyo", 5, {"Organik kimyo", "Uglevodlar", "Izomeriya", "Oqsillar"}),
        ("Amaliy mashg‘ulot", 4, {"Kimyoviy tahlil"})],
    ("dtm", "Ingliz tili"): [
        ("Grammatika", 14, {"Tenses", "Conditionals", "Passive voice", "Gerund / infinitive", "Articles", "Comparison",
                            "Reported speech", "Modal verbs", "Agreement", "Wishes", "Relative clauses", "Quantifiers",
                            "Prepositions", "Grammar"}),
        ("Leksika", 4, {"Vocabulary", "Phrasal verbs", "Word formation", "Spelling"}),
        ("O‘qib tushunish", 12, {"Reading"})],
    ("dtm", "Nemis tili"): [
        ("Grammatika", 14, {"Ot va artikl", "Predloglar", "Olmoshlar", "Sifat va ravish", "Fe’l", "Gap qurilishi", "Infinitiv"}),
        ("Leksika", 4, {"Leksika", "So‘z yasalishi"}),
        ("O‘qib tushunish", 12, {"O‘qib tushunish"})],
    ("dtm", "Xitoy tili"): [
        ("Grammatika", 14, {"Hisob so‘zlar", "Yuklamalar", "Fe’l", "Gap qurilishi", "Predloglar", "Qiyoslash"}),
        ("Leksika", 4, {"Leksika"}),
        ("O‘qib tushunish", 12, {"O‘qib tushunish"})],
    ("dtm", "Koreys tili"): [
        ("Grammatika", 14, {"Hisob so‘zlar", "Yuklamalar", "Fe’l", "Gap qurilishi", "Predloglar", "Qiyoslash"}),
        ("Leksika", 4, {"Leksika"}),
        ("O‘qib tushunish", 12, {"O‘qib tushunish"})],
    ("dtm", "Arab tili"): [
        ("Grammatika", 14, {"Artikl va jins", "Olmoshlar", "Fe’l", "Izofa va kelishik", "Predloglar", "Sonlar va ko‘plik"}),
        ("Leksika", 4, {"Leksika"}),
        ("O‘qib tushunish", 12, {"O‘qib tushunish"})],
    ("dtm", "Turk tili"): [
        ("Grammatika", 14, {"Qo‘shimchalar", "Kelishiklar", "Olmoshlar", "Fe’l", "Gap qurilishi", "Sifatdosh va ravishdosh"}),
        ("Leksika", 4, {"Leksika"}),
        ("O‘qib tushunish", 12, {"O‘qib tushunish"})],
    ("dtm", "Rus tili"): [
        ("Rus tili", 18, {"Fonetika va orfoepiya", "Orfografiya", "Morfemika va so‘z yasalishi", "Leksika va frazeologiya",
                          "Morfologiya", "Sintaksis va punktuatsiya", "Nutq madaniyati"}),
        ("Rus adabiyoti", 12, {"Adabiyot nazariyasi", "XVIII asr rus adabiyoti", "XIX asr rus adabiyoti", "XX asr rus adabiyoti"})],
    ("dtm", "Geografiya"): [
        ("Tabiiy geografiya", 10, {"Yer va geografik qobiq", "Okeanlar", "Materiklar", "O‘rta Osiyo va O‘zbekiston tabiati"}),
        ("Iqtisodiy-ijtimoiy geografiya", 11, {"O‘zbekiston iqtisodiyoti", "Jahon xo‘jaligi", "Aholi", "Siyosiy xarita"}),
        ("Amaliy topshiriqlar va masalalar", 9, {"Masshtab va koordinatalar", "Vaqtga oid masalalar", "Iqlim va suvga oid masalalar",
                                                 "Aholi va iqtisodiyotga oid masalalar"})],
    ("dtm", "Huquqshunoslik"): [
        ("Davlat va huquq nazariyasi", 8, {"Davlat nazariyasi", "Huquq nazariyasi"}),
        ("Konstitutsiya va inson huquqlari", 10, {"Konstitutsiya asoslari", "Davlat hokimiyati organlari", "Inson huquqlari"}),
        ("Fuqarolik, oila va mehnat huquqi", 8, {"Fuqarolik huquqi", "Oila huquqi", "Mehnat huquqi"}),
        ("Jinoyat va ma’muriy huquq", 4, {"Jinoyat huquqi", "Ma’muriy huquq"})],
    ("cert", "Kimyo"): [
        ("Umumiy kimyo", 13, {"Mol tushunchasi", "Asosiy tushunchalar", "Gaz qonunlari", "Gaz aralashmalari", "Eritmalar",
                              "Massa ulushi", "Oksidlanish darajasi", "Oksidlanish-qaytarilish", "Atom tuzilishi",
                              "Davriy qonun", "Davriy sistema", "Kimyoviy bog‘", "Gidroliz", "Reaksiya bo‘yicha hisob",
                              "Reaksiya turlari", "Kimyoviy muvozanat", "Reaksiya tezligi", "Elektroliz", "Elektrokimyo"}),
        ("Anorganik kimyo", 6, {"Anorganik birikmalar", "Metallar", "Metallmaslar", "Neytrallanish", "Kislota va asoslar",
                                "Oksidlar", "Tuzlar", "Kimyoviy ishlab chiqarish", "Suvning qattiqligi"}),
        ("Organik kimyo", 10, {"Organik kimyo", "Uglevodlar", "Izomeriya", "Oqsillar", "Nomenklatura"}),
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
        ("Tenglama va tengsizliklar", 6, {"Tenglama", "Kvadrat tenglama", "Tenglamalar sistemasi", "Tengsizlik", "Tengsizliklar",
                                         "Modul", "Modulli tenglama", "Parametr", "Ko‘rsatkichli tenglama",
                                         "Ko‘rsatkichli tengsizlik", "Logarifmik tenglama", "Trigonometrik tenglama"}),
        ("Funksiyalar", 2, {"Funksiya", "Kvadrat funksiya", "Funksiya xossalari", "Aniqlanish sohasi"}),
        ("Matematik analiz asoslari", 2, {"Hosila", "Integral", "Limit", "Urinma"}),
        ("Geometriya", 7, {"Planimetriya", "Stereometriya", "Vektorlar", "Koordinatalar", "Analitik geometriya",
                            "Ko‘pburchaklar", "Aylana"}),
        ("To‘plam, kombinatorika va ehtimollik", 2, {"To‘plamlar", "Kombinatorika", "Ehtimollik"})],
    ("cert", "Fizika"): [
        ("Mexanika", 10, {"Kinematika", "Dinamika", "Statika", "Energiya", "Impuls", "Quvvat", "Aylanma harakat", "Tortishish",
                          "Saqlanish qonunlari", "Ish va quvvat", "Gidrostatika", "Tebranishlar", "To‘lqinlar"}),
        ("Molekulyar fizika va termodinamika", 5, {"Molekulyar fizika", "Termodinamika", "Gaz qonunlari", "Issiqlik miqdori"}),
        ("Elektr va magnetizm", 10, {"Elektrostatika", "O‘zgarmas tok", "Elektr zanjiri", "Elektr quvvati", "Kondensator",
                                     "Magnetizm", "Magnit maydon", "O‘zinduksiya", "Transformator",
                                     "Elektromagnit tebranishlar"}),
        ("Optika va nisbiylik nazariyasi", 3, {"Optika", "Linzalar"}),
        ("Kvant, atom va yadro fizikasi", 3, {"Kvant fizikasi", "Atom yadrosi", "Yadro fizikasi"})],
    ("cert", "Ona tili"): [
        ("Imlo qoidalari", 2, {"Imlo"}),
        ("Lug‘at boyligi", 2, {"Leksikologiya", "Leksika", "Frazeologiya"}),
        ("Til birliklari uslubiyati", 2, {"Uslubiyat"}),
        ("Grammatika", 5, {"Fonetika", "So‘z yasalishi", "Juft so‘zlar", "Fe’lning vazifa shakllari", "Fe’l nisbatlari", "Kelishiklar",
                           "Yordamchi so‘zlar", "Undov so‘zlar", "Gap bo‘laklari", "Qo‘shma gap"}),
        ("Punktuatsiya", 1, {"Punktuatsiya"}),
        ("Adabiyot nazariyasi va adabiyot tarixi", 5, {"Adabiyot", "Adabiyot nazariyasi", "Mumtoz adabiyot"})],
    ("cert", "Geografiya"): [
        ("Xarita, masshtab va vaqt", 3, {"Masshtab va koordinatalar", "Vaqtga oid masalalar"}),
        ("Geografik qobiq va okeanlar", 5, {"Yer va geografik qobiq", "Okeanlar", "Iqlim va suvga oid masalalar"}),
        ("Materiklar", 5, {"Materiklar"}),
        ("O‘rta Osiyo va O‘zbekiston tabiati", 5, {"O‘rta Osiyo va O‘zbekiston tabiati"}),
        ("O‘zbekiston iqtisodiyoti", 3, {"O‘zbekiston iqtisodiyoti"}),
        ("Jahon xo‘jaligi va siyosiy xarita", 8, {"Jahon xo‘jaligi", "Siyosiy xarita"}),
        ("Aholi", 3, {"Aholi", "Aholi va iqtisodiyotga oid masalalar"})],
    ("cert", "Huquqshunoslik"): [
        ("Davlat va huquq nazariyasi", 6, {"Davlat nazariyasi", "Huquq nazariyasi"}),
        ("Konstitutsiyaviy huquq", 9, {"Konstitutsiya asoslari", "Inson huquqlari", "Davlat hokimiyati organlari"}),
        ("Fuqarolik va oila huquqi", 6, {"Fuqarolik huquqi", "Oila huquqi"}),
        ("Mehnat huquqi", 3, {"Mehnat huquqi"}),
        ("Ma’muriy va jinoyat huquqi", 7, {"Ma’muriy huquq", "Jinoyat huquqi"}),
        ("Ekologiya huquqi", 1, {"Ekologiya huquqi"})],
    ("cert", "Rus tili"): [
        ("Fonetika va leksika", 2, {"Fonetika va orfoepiya", "Leksika va frazeologiya"}),
        ("Orfografiya", 2, {"Orfografiya"}),
        ("Morfemika va morfologiya", 3, {"Morfemika va so‘z yasalishi", "Morfologiya"}),
        ("Sintaksis va punktuatsiya", 3, {"Sintaksis va punktuatsiya"}),
        ("Nutq madaniyati", 2, {"Nutq madaniyati"}),
        ("Adabiyot", 5, {"Adabiyot nazariyasi", "XVIII asr rus adabiyoti", "XIX asr rus adabiyoti", "XX asr rus adabiyoti"})],
    ("cert", "Tarix"): [
        ("Siyosiy tarix", 20, {"Siyosiy tarix", "Qadimgi davr", "Arablar davri", "Arab istilosi", "Ilk o‘rta asrlar", "Somoniylar",
                               "Mo‘g‘ul bosqini", "Mo‘g‘ullar bosqini", "Sarbadorlar", "Amir Temur", "Temuriylar",
                               "Temuriylar davri", "Boburiylar", "Shayboniylar", "Shayboniylar va Boburiylar", "Xonliklar",
                               "Xonliklar davri", "Rossiya istilosi", "Milliy ozodlik harakatlari", "Jadidchilik",
                               "Sovet davri", "Mustaqillik davri"}),
        ("Ijtimoiy-iqtisodiy tarix", 6, {"Ijtimoiy-iqtisodiy tarix"}),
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


# {savol id yoki yozma topshiriq matni: nechanchi urinishda tushgan} — shu o‘quvchining avvalgi imtihonlari
SEEN: contextvars.ContextVar = contextvars.ContextVar("dtm_seen", default={})


def fresh(items, n: int, key=lambda x: x) -> list:
    """Tasodifiy n ta: avval o‘quvchiga hali tushmaganlari, tugasa eng oldin tushganlari."""
    seen = SEEN.get()
    return sorted(random.sample(list(items), len(items)), key=lambda x: seen.get(key(x), 0))[:n]


def layout(subject: str, n: int) -> list[dict]:
    """O‘quvchiga: DTMning n savollik fan blokida har bo‘limdan nechta savol tushadi."""
    secs = PROFILES.get(("dtm", subject), [])
    return [{"name": name, "count": k} for (name, _, _), k in zip(secs, _quotas([w for _, w, _ in secs], n))]


def pick(rows: list[tuple[int, str]], n: int, profile: str | None, subject: str) -> list[int]:
    """rows — (savol id, mavzu). Rasmiy bo‘lim ulushiga mos n ta savol. Mavzusi dasturda yo‘q savollar (o‘qituvchi
    qo‘shgan) bazadagi ulushicha tushadi; bo‘limda savol yetmasa qolgan joy boshqa bo‘limlardan to‘ladi."""
    secs = PROFILES.get((profile, subject))
    if not secs:
        return fresh([i for i, _ in rows], n)
    own = [i for i, t in rows if t not in _KNOWN[subject]]
    groups = [[i for i, t in rows if t in topics] for _, _, topics in secs]
    inside = sum(map(len, groups))
    n_own = round(n * len(own) / (len(own) + inside)) if own else 0
    picked = fresh(own, n_own)
    for g, k in zip(groups, _quotas([w for _, w, _ in secs], n - len(picked))):
        picked += fresh(g, k)
    # yetmagan joy: avval dastur ichidagi bo‘limlar, keyin o‘qituvchi savollari, oxirida shu fanning qolgan mavzulari
    for reserve in ([i for g in groups for i in g], own, [i for i, _ in rows]):
        have = set(picked)
        rest = [i for i in reserve if i not in have]
        picked += fresh(rest, n - len(picked))
    return picked


# bo‘lim ulushi foiz emas, rasmiy tafsilotdagi savollar soni bo‘lgan bloklar
_TAFSILOT = {("majburiy", "Tarix"), *(("dtm", s) for s in ("Tarix", "Kimyo", "Geografiya", "Rus tili", "Ingliz tili", "Nemis tili", "Xitoy tili", "Koreys tili", "Arab tili", "Turk tili"))}


def source_key(profile: str, subject: str) -> str:
    if profile == "sat":
        return "sat"
    if subject == "Huquqshunoslik" and profile != "cert":
        return "platforma"
    return "bmba" if profile == "cert" else "tafsilot" if (profile, subject) in _TAFSILOT else "dtm"


def sources(subjects) -> list[dict]:
    """Natija sahifasi uchun: shu imtihondagi fanlar dasturlarining manbalari."""
    used = {source_key(p, s) for s in subjects for p, s2 in PROFILES if s2 == s}
    return [SOURCES[k] for k in ("dtm", "tafsilot", "platforma", "bmba") if k in used]


def origin(q, profile: str | None = None) -> str:
    """Savol manbasi, o‘quvchi va o‘qituvchi ko‘radigan bir qator matn. profile — savol tushgan imtihon dasturi."""
    if q["center_id"]:
        return f"O‘qituvchi savoli: {q['author']}" if q["author"] else "O‘qituvchi savoli"
    if q["pool"] in ("olimp", "mashq", "maktab", "dastur", "prava"):      # bu savollar DTM yoki sertifikat dasturi bo‘yicha emas
        return "DTM PRO savoli"
    order = ("sat",) if q["pool"] == "sat" else ("dtm", "majburiy", "cert") if q["pool"] == "dtm" else ("cert", "dtm", "majburiy")
    for p in (profile, *order):
        name = section(p, q["subject"], q["topic"] or "")
        if name:
            return f"DTM PRO savoli. Dastur: {SOURCES[source_key(p, q['subject'])]['short']}, «{name}» bo‘limi"
    return "DTM PRO savoli"


def programs(subject: str) -> list[dict]:
    """Savollar bazasi sahifasi uchun: shu fan dasturlari, bo‘lim ulushlari (foizda) va manbasi."""
    title = {"majburiy": "DTM: majburiy blok", "dtm": "DTM: mutaxassislik", "cert": "Milliy sertifikat", "sat": "SAT"}
    out = []
    for p in ("majburiy", "dtm", "cert", "sat"):
        secs = PROFILES.get((p, subject))
        if secs:
            total = sum(w for _, w, _ in secs)
            sections = [{"name": n, "percent": round(w / total * 100)} for n, w, _ in secs]
            out.append({"title": title[p], "source": SOURCES[source_key(p, subject)], "sections": sections})
    return out
