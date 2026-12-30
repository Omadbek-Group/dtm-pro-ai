"""
DTM (davlat imtihoni) savollar banki: majburiy fanlar va mutaxassislik fanlari.

Savollar «pool» ustuni bilan ajratiladi:
  dtm     — faqat DTM mockda ishlatiladi
  cert    — faqat Milliy sertifikat uslubidagi fan mockida
  sat     — faqat SAT imtihonida (bank_sat.py)
  olimp   — faqat olimpiadada (bank_olimp.py)
  maktab  — faqat Prezident va al-Xorazmiy maktabiga tayyorlovda (bank_maktab.py)
  dastur  — faqat dasturlash tillari testida va botdagi quizda (bank_it.py)
  mashq   — Mantiq va IT: olimpiada va botdagi quizda, DTM va sertifikatda emas (bank_olimp.py)
  ''      — umumiy (DTM va sertifikatda ham)
  archive — eski, juda oson namuna savollar: imtihonlarga tushmaydi, eski natijalar uchun saqlanadi
"""
from bank_dtm_fanlar import BIOLOGIYA, FIZIKA, INGLIZ_TILI, KIMYO
from bank_dtm_majburiy import MATEMATIKA, ONA_TILI, TARIX
import bank_arab
import bank_cert_aniq
import bank_cert_gum
import bank_cert_tabiiy
import bank_geografiya
import bank_huquq
import bank_koreys
import bank_it
import bank_maktab
import bank_nemis
import bank_olimp
import bank_sert_yangi
import bank_qoshimcha
import bank_rasmiy
import bank_rus
import bank_spets
import bank_tillar
import bank_turk

SOURCE = "DTM PRO: davlat imtihoni savollari"
CERT_SOURCE = "DTM PRO: Milliy sertifikat savollari"
SPETS_SOURCE = "DTM PRO: rasmiy dastur bo‘yicha savollar"
SAT_SOURCE = "DTM PRO: SAT savollari"
PLATFORM_SOURCES = (SOURCE, CERT_SOURCE, SPETS_SOURCE, SAT_SOURCE, bank_olimp.SOURCE, bank_maktab.SOURCE, bank_it.SOURCE, bank_sert_yangi.SOURCE)
POOL_LABEL = {"": "Umumiy", "dtm": "DTM", "cert": "Sertifikat", "sat": "SAT", "olimp": "Olimpiada", "mashq": "Mashq", "maktab": "Maktabga tayyorlov", "prava": "Prava", "dastur": "Dasturlash tillari", "archive": "Arxiv"}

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


CERT_BY_SUBJECT = {
    "Kimyo": bank_cert_tabiiy.KIMYO, "Biologiya": bank_cert_tabiiy.BIOLOGIYA,
    "Matematika": bank_cert_aniq.MATEMATIKA, "Fizika": bank_cert_aniq.FIZIKA,
    "Tarix": bank_cert_gum.TARIX, "Ona tili": bank_cert_gum.ONA_TILI,
}


SPETS_BY_SUBJECT = {
    "Ona tili": bank_spets.ONA_TILI, "Matematika": bank_spets.MATEMATIKA, "Tarix": bank_spets.TARIX,
    "Kimyo": bank_spets.KIMYO, "Biologiya": bank_spets.BIOLOGIYA, "Fizika": bank_spets.FIZIKA,
    "Ingliz tili": bank_spets.INGLIZ_TILI,
}

# 2-to‘ldirish: Nemis va Xitoy tili, qolgan fanlarning savoli kam bo‘limlari
YANGI_BY_SUBJECT = {
    "Ona tili": bank_qoshimcha.ONA_TILI, "Matematika": bank_qoshimcha.MATEMATIKA, "Tarix": bank_qoshimcha.TARIX,
    "Kimyo": bank_qoshimcha.KIMYO, "Biologiya": bank_qoshimcha.BIOLOGIYA, "Fizika": bank_qoshimcha.FIZIKA,
    "Ingliz tili": bank_qoshimcha.INGLIZ_TILI, "Nemis tili": bank_tillar.NEMIS_TILI, "Xitoy tili": bank_tillar.XITOY_TILI,
}
# 3-to‘ldirish: rasmiy test tafsilotida bor, bizda yo‘q bo‘limlar (faqat DTM)
RASMIY_BY_SUBJECT = {"Tarix": bank_rasmiy.TARIX, "Kimyo": bank_rasmiy.KIMYO, "Ingliz tili": bank_rasmiy.INGLIZ_TILI}
# 4-to‘ldirish: yangi fanlar
FAN_BY_SUBJECT = {"Rus tili": bank_rus.RUS_TILI, "Geografiya": bank_geografiya.GEOGRAFIYA, "Huquqshunoslik": bank_huquq.HUQUQSHUNOSLIK}
KOREYS_BY_SUBJECT = {"Koreys tili": bank_koreys.KOREYS_TILI}      # 5-to‘ldirish
ARAB_BY_SUBJECT = {"Arab tili": bank_arab.ARAB_TILI}      # 6-to‘ldirish
TURK_BY_SUBJECT = {"Turk tili": bank_turk.TURK_TILI, "Nemis tili": bank_nemis.NEMIS_TILI}      # 7-to‘ldirish
# nemis va xitoy tilining sertifikati boshqa formatda, yangi fanlarga esa sertifikat savollari hali yozilmagan
DTM_ONLY = {"Xitoy tili", *FAN_BY_SUBJECT, *KOREYS_BY_SUBJECT, *ARAB_BY_SUBJECT, *TURK_BY_SUBJECT}


def cert_rows() -> list[tuple]:
    """Milliy sertifikat uslubidagi savollar, rows() bilan bir xil ko‘rinishda."""
    return rows(CERT_BY_SUBJECT)


def rows(bank: dict | None = None) -> list[tuple]:
    """(fan, mavzu, savol, variantlar, to‘g‘ri harf, qiyinlik)"""
    out = []
    for subject, items in (bank or BY_SUBJECT).items():
        for topic, prompt, options, diff in items:
            opts, ans = _place(prompt, options)
            out.append((subject, topic, prompt, opts, ans, diff))
    return out
