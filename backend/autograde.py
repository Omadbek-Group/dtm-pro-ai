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
    words = WORD_RE.findall(text)
    n = len(words)
    if n < 5:
        return None
    lang = detect_lang(words) if lang == "auto" else lang
    stop = EN_STOP if lang == "en" else UZ_STOP
    low_text = " " + re.sub(r"\s+", " ", text.lower()) + " "
    low = [w.lower() for w in words]

    sentences = [s for s in re.split(r"(?<=[.!?…])\s+|\n+", text.strip()) if len(WORD_RE.findall(s)) >= 2]
    n_sent = max(1, len(sentences))
    sl = [len(WORD_RE.findall(s)) for s in sentences] or [n]
    avg_sl = n / n_sent
    sd_sl = math.sqrt(sum((x - avg_sl) ** 2 for x in sl) / len(sl)) if len(sl) > 1 else 0.0
    paragraphs = len([p for p in re.split(r"\n\s*\n|\n", text) if len(WORD_RE.findall(p)) >= 8]) or 1
    unique = len(set(low))
    guiraud = unique / math.sqrt(n)
    long_ratio = sum(len(w) >= 7 for w in words) / n
    linkers = [l for l in (EN_LINKERS if lang == "en" else UZ_LINKERS) if f" {l}" in low_text]
    complex_words = EN_COMPLEX if lang == "en" else UZ_COMPLEX
    complex_hits = sum(1 for w in low if w in complex_words or (lang == "uz" and w.endswith(("ki", "gan"))))
    caps = sum(1 for s in sentences if s.strip()[:1].isupper()) / n_sent
    content = [w for w in low if w not in stop and len(w) > 3]
    top_share = 0.0
    if content:
        top = max(set(content), key=content.count)
        top_share = content.count(top) / len(content)

    pwords = {w.lower() for w in WORD_RE.findall(prompt or "") if len(w) > 3 and w.lower() not in stop}
    pwords -= {"write", "words", "least", "your", "give", "discuss", "opinion", "letter", "summarise",
               "information", "selecting", "reporting", "features", "comparisons", "relevant", "below", "shows"}
    stem = lambda w: w[:5] if len(w) > 5 else w[:4]     # o‘zak: «suvning» ≈ «suvni», «education» ≈ «educated»
    text_stems = {stem(w) for w in low}
    hits = sum(1 for w in pwords if stem(w) in text_stems)
    overlap = (hits / min(len(pwords), 10)) if pwords else None

    ratio = n / max(1, min_words)
    tips: list[str] = []

    # TR — topshiriqqa javob
    tr = 2.5 if ratio < 0.3 else 3.5 if ratio < 0.5 else 4.5 if ratio < 0.8 else 5.5 if ratio < 1 else 6.0
    tr += min(1.0, overlap) * 2 if overlap is not None else 1.0
    if ratio < 1:
        tips.append(f"Hajm yetarli emas: {n} so‘z, kamida {min_words} so‘z kerak.")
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
                    (", ".join(EN_LINKERS[:4]) if lang == "en" else "birinchidan, bundan tashqari, shuning uchun, xulosa qilib") + "…).")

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
