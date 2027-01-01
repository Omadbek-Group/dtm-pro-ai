"""Yangi o‘zbek alifbosi (o‘ → ö, g‘ → ğ, sh → ş, ch → ç) bot uchun. Bazadagi matn o‘zgarmaydi, faqat yuborilayotgani.
Qoidalar saytdagi frontend/src/alifbo.js bilan bir xil bo‘lishi shart (tests/test_alifbo.py solishtiradi)."""
import re

_MAP = dict(zip("ogscOGSC", "öğşçÖĞŞÇ"))
# o‘zbekcha bo‘lmagan so‘zlar, login va havolalar, formulalar (CH₄, g'(x)), bot buyruqlari (/dasturlash)
FOREIGN = re.compile(r"^/[a-z]|w|sch|ck|\[\[|^[^a-zа-я]*(english|rasch|chrome|speech|chat|match|french)|\becho\b|\beach\b|scratch|[@_\\]|://|[^\W\d_]\.[^\W\d_]|[a-z][\d₀-₉]"
                     r"|ch[=≡]|≡ch|(^|[^\w])[og][‘’ʻʼ'`]([^\w]|$)", re.I)
# harfning o‘zi haqidagi savollar: yangi yozuvda javobi o‘zgarib qoladi
LETTERS = re.compile(r"harf|tovush|imlo|orfo|alifbo|bo.g.in|talaffuz|yozil|undosh|unli|jarangli|jarangsiz|tutuq|fonet", re.I)
ENGLISH = re.compile(r"\b(the|which|what)\b", re.I)


def to_new(text: str) -> str:
    return re.sub(r"\S+", lambda w: w[0] if FOREIGN.search(w[0]) else
                  re.sub(r"([og])[‘’ʻʼ'`]|([sc])h", lambda m: _MAP[m[1] or m[2]], w[0], flags=re.I), text)


def convertible(subject: str, text: str) -> bool:
    """Savol yangi alifboda ko‘rsatiladimi: chet tili, inglizcha matn va harflar haqidagi ona tili savollari — yo‘q."""
    if ENGLISH.search(text) or (subject.endswith(" tili") and subject != "Ona tili"):
        return False
    return subject != "Ona tili" or not LETTERS.search(text)


SHOWN = ("text", "description", "short_description", "input_field_placeholder")


def shown(x, key: str = ""):
    """Bot API so‘rovida odam o‘qiydigan matnlar. Havola, buyruq va tugma ma’lumoti tegilmaydi."""
    if isinstance(x, dict):
        return {k: shown(v, k) for k, v in x.items()}
    if isinstance(x, list):
        return [shown(v) for v in x]
    return to_new(x) if isinstance(x, str) and key in SHOWN else x
