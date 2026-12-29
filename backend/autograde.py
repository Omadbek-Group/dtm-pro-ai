"""
Yozma ishni avtomatik TAXMINIY baholash (sun’iy intellektsiz, matn ko‘rsatkichlari bo‘yicha).

IELTS Writing mezonlariga o‘xshash to‘rt mezon (har biri 0–9 band):
  TR — topshiriqqa javob: hajm (so‘z soni) va mavzuga mosligi (topshiriqdagi kalit so‘zlar)
  CC — izchillik: paragraflar va bog‘lovchi so‘zlar
  LR — so‘z boyligi: turli so‘zlar ulushi (Guiraud ko‘rsatkichi) va uzun so‘zlar
  GRA — grammatika: gap uzunligi, murakkab gaplar, gap bosh harf bilan boshlanishi

Bu faqat taxmin — imlo, grammatik xato va mazmunni o‘qituvchi tekshiradi va yakuniy ballni qo‘yadi.
"""
import math
import re

WORD_RE = re.compile(r"[^\W\d_]+(?:['‘’ʻʼ`][^\W\d_]+)*", re.UNICODE)

HAN_RE = re.compile(r"[\u4e00-\u9fff]")

EN_STOP = set("""a an the and or but if of to in on at for with by from as is are was were be been being it its this that
these those i you he she we they me him her us them my your his our their not no do does did have has had will would
can could should may might must so than then there here what which who whom whose when where why how all any some
more most very also just about into over under after before up down out off again only own same too""".split())
UZ_STOP = set("""va bilan uchun bu u ular biz siz men sen ham esa yoki lekin ammo bir edi emas bor yo‘q ekan deb kabi
eng juda har hamma o‘z shu ana mana qilib bo‘lib""".split())

EN_LINKERS = ["however", "moreover", "furthermore", "in addition", "therefore", "as a result", "for example",
              "for instance", "on the other hand", "in conclusion", "to sum up", "firstly", "secondly", "finally",
              "although", "whereas", "while", "because", "since", "consequently", "nevertheless", "in contrast",
              "similarly", "overall", "in my opinion", "to begin with", "besides", "thus", "hence", "meanwhile"]
UZ_LINKERS = ["chunki", "shuning uchun", "biroq", "lekin", "ammo", "avvalo", "birinchidan", "ikkinchidan",
              "uchinchidan", "xulosa", "natijada", "masalan", "bundan tashqari", "shuningdek", "aksincha",
              "demak", "nihoyat", "fikrimcha", "menimcha", "boshqacha aytganda", "shu bilan birga", "garchi"]
DE_LINKERS = ["außerdem", "deshalb", "trotzdem", "zum beispiel", "erstens", "zweitens", "einerseits", "andererseits", "weil",
              "obwohl", "dann", "danach", "zuerst", "schließlich", "meiner meinung nach", "zusammenfassend", "denn", "jedoch", "aber", "daher"]
ZH_LINKERS = ["因为", "所以", "但是", "可是", "虽然", "而且", "如果", "首先", "其次", "最后", "比如", "另外", "因此", "总之", "我认为", "我觉得",
              "一方面", "不过", "然后", "除了"]
DE_STOP = set("""der die das den dem des ein eine einen einem einer und oder aber ich du er sie es wir ihr ihnen ist sind war waren
hat haben in im an am auf mit von zu zum zur für nicht auch als wie so bei nach aus um""".split())
DE_COMPLEX = ["weil", "dass", "wenn", "obwohl", "damit", "als", "ob", "die", "der", "das", "nachdem", "bevor"]
# til: (yordamchi so‘zlar, bog‘lovchilar, ergash gap belgilari, maslahatdagi misollar)
LANGS = {"de": (DE_STOP, DE_LINKERS, DE_COMPLEX, "zuerst, außerdem, deshalb, zusammenfassend"),
         "tr": (set("ve bir bu o da de ki mi ile için ben sen biz siz onlar çok daha en ne gibi var yok ama".split()),
                ["çünkü", "bu yüzden", "bu nedenle", "ayrıca", "örneğin", "ancak", "fakat", "ama", "öncelikle", "ilk olarak", "ikinci olarak",
                 "sonuç olarak", "bununla birlikte", "öte yandan", "bence", "kısacası", "üstelik", "oysa"],
                ["çünkü", "eğer", "ki", "diye", "için", "rağmen", "zaman"], "öncelikle, ayrıca, bu yüzden, sonuç olarak"),
         "ar": (set("في من على إلى عن أن إن هذا هذه ذلك التي الذي هو هي أنا نحن مع كان ما لا لم قد أو ثم كل".split()),
                ["لأن", "لذلك", "لكن", "ولكن", "أولا", "ثانيا", "ثالثا", "أخيرا", "وأخيرا", "مثلا", "على سبيل المثال", "بالإضافة إلى ذلك", "من ناحية أخرى",
                 "في رأيي", "في الختام", "كما أن", "بينما", "ومع ذلك", "أيضا"],
                ["لأن", "الذي", "التي", "الذين", "إذا", "عندما", "أن", "لكي", "حتى", "بينما"], "أولا، بالإضافة إلى ذلك، لذلك، في الختام"),
         "ko": (set("이 그 저 것 수 더 잘 안 못 또 및 등 제가 저는 나는".split()),
                ["그래서", "그러나", "하지만", "그리고", "그런데", "따라서", "예를 들어", "예를 들면", "먼저", "첫째", "둘째", "마지막으로", "또한", "반면에",
                 "왜냐하면", "그러므로", "제 생각에는", "결론적으로"], [], "먼저, 또한, 따라서, 결론적으로"),
         "ru": (set("и в на с по к у о от для из что это как не но а я ты он она мы вы они его её их бы же ли то".split()),
                ["потому что", "поэтому", "однако", "например", "во-первых", "во-вторых", "кроме того", "следовательно", "таким образом", "с одной стороны",
                 "с другой стороны", "по моему мнению", "на мой взгляд", "в заключение", "итак", "наконец", "хотя", "зато"],
                ["что", "чтобы", "который", "которая", "которые", "если", "когда", "потому", "хотя", "где"], "во-первых, кроме того, поэтому, таким образом"),
         "zh": (set("的了是在我你他她们这那有不也都很就和"), ZH_LINKERS, [], "首先, 另外, 因此, 总之")}
EN_COMPLEX = ["which", "that", "who", "although", "because", "if", "when", "while", "whereas", "unless",
              "since", "whose", "where"]
UZ_COMPLEX = ["chunki", "agar", "garchi", "qachonki", "-ki", "shuning", "sababli", "uchun", "holda", "gan"]


def _round_half(x: float) -> float:
    """IELTS qoidasi: .25 → .5, .75 → keyingi butun son."""
    f = math.floor(x)
    d = x - f
    return float(f + (0 if d < 0.25 else 0.5 if d < 0.75 else 1))


def _clamp(x: float, lo: float = 1.0, hi: float = 8.5) -> float:
    return max(lo, min(hi, x))


def detect_lang(words: list[str]) -> str:
    if not words:
        return "en"
    low = [w.lower() for w in words]
    en = sum(w in EN_STOP for w in low) / len(low)
    uz = sum(w in UZ_STOP for w in low) / len(low)
    return "en" if en >= uz else "uz"


def analyze(text: str, min_words: int = 150, prompt: str = "", lang: str = "auto") -> dict | None:
    text = (text or "").replace("\r", "")
    if lang == "zh":
        return _analyze(text, HAN_RE, min_words, prompt, lang)
    if lang == "ar":                     # harakatlar so‘zni bo‘lib yubormasin
        text, prompt = (re.sub("[\u064b-\u0652]", "", x) for x in (text, prompt))
    return _analyze(text, WORD_RE, min_words, prompt, lang)


def _analyze(text: str, word_re, min_words: int, prompt: str, lang: str) -> dict | None:
    unit = "belgi" if lang == "zh" else "so‘z"        # xitoycha matn hajmi belgilar bilan o‘lchanadi
    words = word_re.findall(text)
    n = len(words)
    if n < (2 if lang == "ko" else 5):      # TOPIK 51–52: ikkita qisqa jumla
        return None
    lang = detect_lang(words) if lang == "auto" else lang
    stop, linker_list, complex_words, linker_hint = LANGS.get(lang) or (
        (EN_STOP, EN_LINKERS, EN_COMPLEX, ", ".join(EN_LINKERS[:4])) if lang == "en" else
        (UZ_STOP, UZ_LINKERS, UZ_COMPLEX, "birinchidan, bundan tashqari, shuning uchun, xulosa qilib"))
    short, long = {"zh": (1, 7), "ko": (2, 4), "ar": (3, 6)}.get(lang, (4, 7))      # mazmunli va uzun so‘zning eng kam harfi
    low_text = " " + re.sub(r"\s+", " ", text.lower()) + " "
    low = [w.lower() for w in words]

    sentences = [s for s in re.split(r"(?<=[.!?…])\s+|(?<=[。！？])|\n+", text.strip()) if len(word_re.findall(s)) >= 2]
    n_sent = max(1, len(sentences))
    sl = [len(word_re.findall(s)) for s in sentences] or [n]
    avg_sl = n / n_sent
    sd_sl = math.sqrt(sum((x - avg_sl) ** 2 for x in sl) / len(sl)) if len(sl) > 1 else 0.0
    paragraphs = len([p for p in re.split(r"\n\s*\n|\n", text) if len(word_re.findall(p)) >= 8]) or 1
    unique = len(set(low))
    guiraud = unique / math.sqrt(n)
    long_ratio = 0.15 if lang == "zh" else sum(len(w) >= long for w in words) / n
    linkers = [l for l in linker_list if (l if lang == "zh" else f" {l}") in low_text]
    complex_hits = sum(1 for w in low if w in complex_words or (lang == "uz" and w.endswith(("ki", "gan")))) or (len(linkers) if lang in ("zh", "ko") else 0)
    caps = 1 if lang in ("zh", "ko", "ar") else sum(1 for s in sentences if s.strip()[:1].isupper()) / n_sent
    content = [w for w in low if w not in stop and len(w) >= short]
    top_share = 0.0
    if content:
        top = max(set(content), key=content.count)
        top_share = content.count(top) / len(content)

    pwords = {w.lower() for w in word_re.findall(prompt or "") if len(w) >= short and w.lower() not in stop}
    pwords -= {"write", "words", "least", "your", "give", "discuss", "opinion", "letter", "summarise",
               "information", "selecting", "reporting", "features", "comparisons", "relevant", "below", "shows"}
    stem = lambda w: w[:2] if lang == "ko" else w.removeprefix("ال")[:4] if lang == "ar" else w[:5] if len(w) > 5 else w[:4]     # o‘zak: «suvning» ≈ «suvni», «education» ≈ «educated»
    text_stems = {stem(w) for w in low}
    hits = sum(1 for w in pwords if stem(w) in text_stems)
    overlap = (hits / min(len(pwords), 10)) if pwords else None

    ratio = n / max(1, min_words)
    tips: list[str] = []

    # TR — topshiriqqa javob
    tr = 2.5 if ratio < 0.3 else 3.5 if ratio < 0.5 else 4.5 if ratio < 0.8 else 5.5 if ratio < 1 else 6.0
    tr += min(1.0, overlap) * 2 if overlap is not None else 1.0
    if ratio < 1:
        tips.append(f"Hajm yetarli emas: {n} {unit}, kamida {min_words} {unit} kerak.")
    if overlap is not None and overlap < 0.4:
        tips.append("Mavzudan chetga chiqmang: topshiriqdagi asosiy tushunchalarga to‘liq javob bering.")

    # CC — izchillik
    cc = {1: 4.5, 2: 5.5}.get(paragraphs, 6.5)
    cc += min(1.5, len(linkers) * 100 / n * 0.6)
    if avg_sl > 35:
        cc -= 1
    if paragraphs < 3:
        tips.append("Matnni paragraflarga ajrating: kirish, asosiy qism va xulosa.")
    if len(linkers) < 3:
        tips.append("Bog‘lovchi so‘zlarni ko‘proq ishlating (" +
                    linker_hint + "…).")

    # LR — so‘z boyligi
    lr = 3.8 + (guiraud - 4) * 0.6 + max(-1.0, min(1.0, (long_ratio - 0.15) * 5))
    if top_share > 0.08 and n > 60:
        lr -= 0.5
        tips.append("Bir so‘zni ko‘p takrorlamang — sinonimlardan foydalaning.")
    if guiraud < 5.5:
        tips.append("So‘z boyligini oshiring: turli so‘z va iboralarni qo‘llang.")

    # GRA — grammatika
    gra = 6.0 if 10 <= avg_sl <= 25 else 5.0
    if sd_sl >= 5:
        gra += 0.5
    per_sent = complex_hits / n_sent
    gra += 1.0 if per_sent >= 0.5 else 0.5 if per_sent >= 0.25 else 0
    if caps < 0.8:
        gra -= 1
        tips.append("Har bir gapni bosh harf bilan boshlang va oxirida tinish belgisi qo‘ying.")
    if avg_sl > 30:
        tips.append("Gaplar juda uzun — ularni qisqaroq gaplarga bo‘ling.")
    elif avg_sl < 8:
        tips.append("Gaplar juda qisqa — bog‘langan qo‘shma gaplardan foydalaning.")
    if n < 50:
        gra -= 1

    crit = [("TR", "Topshiriqqa javob", tr), ("CC", "Izchillik va bog‘lanish", cc),
            ("LR", "So‘z boyligi", lr), ("GRA", "Grammatika", gra)]
    crit = [(k, name, _round_half(_clamp(v))) for k, name, v in crit]
    band = _round_half(sum(v for _, _, v in crit) / 4)
    if ratio < 0.5:
        band = min(band, 4.0)
    elif ratio < 1:                      # hajm yetmasa — yuqori band berilmaydi
        band = min(band, 5.5 if ratio < 0.8 else 6.5)
    band = _clamp(band, 1.0, 8.5)
    return {
        "band": band,
        "score": round(band / 9 * 100),
        "lang": lang,
        "criteria": [{"key": k, "name": name, "band": v} for k, name, v in crit],
        "stats": {"words": n, "min_words": min_words, "sentences": n_sent, "paragraphs": paragraphs,
                  "unique": unique, "linkers": len(linkers)},
        "tips": tips[:5],
        "note": "Avtomatik taxmin: matn ko‘rsatkichlari bo‘yicha. Yakuniy ballni o‘qituvchi qo‘yadi.",
    }


_SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹ᴴʰ", "01234567890123456789hh")


def _plain(text: str) -> str:
    """Formula va hisobni solishtirish uchun: kichik harf, bo‘shliqsiz, 0,5 = 0.5, H₂O = h2o."""
    text = re.sub(r"\s+", "", (text or "").translate(_SUB).lower().replace("−", "-"))
    return re.sub(r"(?<=\d),(?=\d)", ".", text)


def _found(alt: str, text: str) -> bool:
    left = r"(?<![\d.])" if alt[0].isdigit() else ""
    right = r"(?!\d|\.\d)" if alt[-1].isdigit() else ""
    return re.search(left + re.escape(alt) + right, text) is not None


def check_points(text: str, keys: list) -> dict | None:
    """Masala yechimi: har band uchun to‘g‘ri natija yozilganmi. keys — [(ball, band nomi, «|» bilan variantlar)].
    shortcut: faqat natijalarni qidiradi, yechish yo‘lini o‘qituvchi tekshiradi."""
    plain = _plain(text)
    if not plain:
        return None
    got = [(name, ball if any(_found(a, plain) for a in alts.split("|")) else 0, ball) for ball, name, alts in keys]
    total, mx = sum(g for _, g, _ in got), sum(m for _, _, m in got)
    return {"band": round(total / mx * 9, 1), "score": round(total / mx * 100, 1), "lang": "uz", "points": total, "max": mx,
            "criteria": [{"key": f"b{i}", "name": name, "band": g} for i, (name, g, _) in enumerate(got)],
            "stats": {"words": len(text.split()), "paragraphs": len([x for x in text.split("\n") if x.strip()]), "sentences": len(keys)},
            "tips": [f"«{name}» natijasi topilmadi: yechimni namuna bilan solishtiring." for name, g, _ in got if not g],
            "note": "Avtomatik taxmin: har bandning natijasi bo‘yicha. Yechish yo‘lini va yakuniy ballni o‘qituvchi tekshiradi."}
