"""
DTM (davlat imtihoni) savollar banki: majburiy fanlar va mutaxassislik fanlari.

Savollar «pool» ustuni bilan ajratiladi:
  dtm     — faqat DTM mockda ishlatiladi
  cert    — faqat Milliy sertifikat uslubidagi fan mockida
  ''      — umumiy (ikkalasida ham)
  archive — eski, juda oson namuna savollar: imtihonlarga tushmaydi, eski natijalar uchun saqlanadi
"""
from bank_dtm_fanlar import BIOLOGIYA, FIZIKA, INGLIZ_TILI, KIMYO
from bank_dtm_majburiy import MATEMATIKA, ONA_TILI, TARIX

SOURCE = "DTM PRO: davlat imtihoni savollari"
POOLS = ("", "dtm", "cert")
POOL_LABEL = {"": "Umumiy", "dtm": "DTM", "cert": "Sertifikat", "archive": "Arxiv"}

BY_SUBJECT = {
    "Ona tili": ONA_TILI, "Matematika": MATEMATIKA, "Tarix": TARIX,
    "Fizika": FIZIKA, "Kimyo": KIMYO, "Biologiya": BIOLOGIYA, "Ingliz tili": INGLIZ_TILI,
}


def _place(prompt: str, options: list[str]) -> tuple[list[str], str]:
    """To‘g‘ri javob ro‘yxatda birinchi yozilgan; uni barqaror (har safar bir xil) joyga ko‘chiradi."""
    k = sum(map(ord, prompt)) % len(options)
    correct, wrong = options[0], options[1:]
    out = wrong[:k] + [correct] + wrong[k:]
    return out, chr(65 + k)


def rows() -> list[tuple]:
    """(fan, mavzu, savol, variantlar, to‘g‘ri harf, qiyinlik)"""
    out = []
    for subject, items in BY_SUBJECT.items():
        for topic, prompt, options, diff in items:
            opts, ans = _place(prompt, options)
            out.append((subject, topic, prompt, opts, ans, diff))
    return out
