"""
PDF / Word (.docx) / matn faylidan test savollarini ajratib olish.

Qo‘llab-quvvatlanadigan yozilish usullari:
  * Savol raqami:            "1. Savol matni"  yoki  "1) Savol matni"
  * Variantlar:              "A) ..."  "B. ..."  "(C) ..."  — alohida qatorda yoki bitta qatorda
  * To‘g‘ri javobni belgilash (istalgani):
        - savol ostida:        "Javob: B"   /  "To‘g‘ri javob: B"  /  "Answer: B"
        - variant oldida yulduzcha:  "*B) ..."   yoki variant oxirida  "... *"
        - Word’da variantni rang bilan bo‘yash (highlight)
        - fayl oxirida kalit:  "Javoblar: 1-A 2-C 3-B ..."  (yoki "Kalit", "Answers")
Rasm va formulalar matnga ko‘chmaydi — ular bo‘lgan savollarni ko‘rib chiqish kerak.
"""
from __future__ import annotations

import io
import re

MAX_BYTES = 8 * 1024 * 1024
LETTERS = "ABCDEF"
HL_OPEN, HL_CLOSE = "⟦", "⟧"  # Word’dagi bo‘yalgan matn belgilari

_APOS = "['‘’`ʻʼ]?"
KEY_HEAD = re.compile(
    rf"^\s*(?:to{_APOS}g{_APOS}ri\s+)?(?:javoblar|javob\s+kaliti|kalit(?:lar)?|answers?(?:\s+key)?)\b\s*[:\-–—]?\s*",
    re.I)
INLINE_ANSWER = re.compile(
    rf"^\s*(?:to{_APOS}g{_APOS}ri\s+)?(?:javob|answer|kalit)\s*[:\-–—]\s*\(?([A-Fa-f])\)?\s*\.?\s*$", re.I)
Q_START = re.compile(r"^\s*(\d{1,3})\s*[.)]\s*(.*)$")
KEY_PAIR = re.compile(r"(\d{1,3})\s*[-–—.)=:]?\s*\(?([A-Fa-f])\b")


# ───────────────────────────── Matnni olish ─────────────────────────────
def _docx_text(data: bytes) -> str:
    import docx  # python-docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    d = docx.Document(io.BytesIO(data))

    def para(p: Paragraph) -> str:
        out = []
        for r in p.runs:
            t = r.text
            if not t:
                continue
            if r.font.highlight_color is not None:
                t = HL_OPEN + t + HL_CLOSE
            out.append(t)
        return "".join(out)

    lines: list[str] = []
    for el in d.element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":
            lines.append(para(Paragraph(el, d)))
        elif tag == "tbl":
            for row in Table(el, d).rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        lines.append(para(p))
    return "\n".join(lines)


def _pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    r = PdfReader(io.BytesIO(data))
    if r.is_encrypted:
        try:
            r.decrypt("")
        except Exception as e:  # noqa: BLE001
            raise ValueError("PDF parol bilan himoyalangan") from e
    return "\n".join((p.extract_text() or "") for p in r.pages)


def extract_text(filename: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise ValueError("Fayl juda katta (maksimum 8 MB)")
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        text = _pdf_text(data)
        if len(text.strip()) < 20:
            raise ValueError("PDF ichidan matn topilmadi. Bu skanerlangan (rasm) PDF bo‘lishi mumkin — "
                             "Word (.docx) yoki matnli PDF yuklang")
        return text
    if name.endswith(".docx"):
        return _docx_text(data)
    if name.endswith(".doc"):
        raise ValueError("Eski .doc formati o‘qilmaydi. Word’da «Saqlash → .docx» qilib qayta yuklang")
    if name.endswith(".txt"):
        for enc in ("utf-8-sig", "cp1251"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                continue
        raise ValueError("Matn faylining kodlashi aniqlanmadi")
    raise ValueError("Faqat PDF, Word (.docx) yoki .txt fayl yuklang")


# ───────────────────────────── Ajratish ─────────────────────────────
def _norm(text: str) -> list[str]:
    text = text.replace("\r", "\n").replace("\xa0", " ").replace("\t", " ")
    return [re.sub(r"[ ]{2,}", " ", ln).rstrip() for ln in text.split("\n")]


def _split_key(lines: list[str]) -> tuple[list[str], dict[int, str]]:
    """Fayl oxiridagi javoblar kalitini ajratadi."""
    for i in range(len(lines) - 1, -1, -1):
        m = KEY_HEAD.match(lines[i])
        if not m:
            continue
        rest = lines[i][m.end():] + "\n" + "\n".join(lines[i + 1:])
        pairs = KEY_PAIR.findall(rest)
        if len(pairs) >= 2 or (pairs and not lines[i + 1:]):
            return lines[:i], {int(n): a.upper() for n, a in pairs}
    return lines, {}


def _marker(letter: str) -> re.Pattern:
    return re.compile(rf"(?:^|(?<=[\s{HL_OPEN}*]))\(?{letter}\s*[).]\s*", re.M)


def _parse_options(body: str) -> tuple[str, list[str], int | None]:
    """Savol matnini (stem) va variantlarni ajratadi. Qaytaradi: stem, options, belgilangan_javob_indeksi."""
    a_list = [m for m in _marker("A").finditer(body)]
    b_list = [m for m in _marker("B").finditer(body)]
    a = b = None
    for bm in b_list:
        before = [am for am in a_list if am.end() <= bm.start()]
        if before:
            a, b = before[-1], bm
            break
    if not a:
        return body, [], None
    found = [a, b]
    for letter in LETTERS[2:]:
        nxt = next((m for m in _marker(letter).finditer(body) if m.start() >= found[-1].end()), None)
        if not nxt:
            break
        found.append(nxt)
    stem = body[:a.start()]
    raw = [body[m.end():(found[k + 1].start() if k + 1 < len(found) else len(body))] for k, m in enumerate(found)]
    marked = None
    # "*B)" — yulduzcha oldingi bo‘lakning oxirida qoladi
    pieces = [stem] + raw
    for k in range(1, len(pieces)):
        if pieces[k - 1].rstrip().endswith("*"):
            pieces[k - 1] = pieces[k - 1].rstrip()[:-1]
            marked = k - 1
    stem, raw = pieces[0], pieces[1:]
    opts = []
    for k, o in enumerate(raw):
        o = o.strip()
        # bo‘yoq yopilish belgisi variant matnida turadi (ochilishi oldingi bo‘lak oxiriga tushishi mumkin)
        if o.endswith("*") or o.startswith("*") or HL_CLOSE in o:
            marked = k
        o = o.strip("* ").replace(HL_OPEN, "").replace(HL_CLOSE, "")
        opts.append(re.sub(r"\s+", " ", o).strip())
    stem = stem.replace(HL_OPEN, "").replace(HL_CLOSE, "")
    return stem, opts, marked


def parse_questions(text: str) -> dict:
    lines, key = _split_key(_norm(text))
    chunks: list[tuple[int, list[str]]] = []
    for ln in lines:
        m = Q_START.match(ln.replace(HL_OPEN, "").replace(HL_CLOSE, ""))
        if m:
            num = int(m.group(1))
            if not chunks:
                chunks.append((num, [m.group(2)]))
                continue
            last_num, last_lines = chunks[-1]
            has_opts = bool(_parse_options("\n".join(last_lines))[1])
            # Yangi savol faqat oldingisida variantlar bo‘lsa va raqam ketma-ket kelsa boshlanadi
            # (savol ichidagi "1) ... 2) ..." fikrlar ro‘yxati bo‘linib ketmasligi uchun).
            if has_opts and num == last_num + 1:
                chunks.append((num, [m.group(2)]))
                continue
        if chunks:
            chunks[-1][1].append(ln)

    questions, problems = [], []
    for num, body_lines in chunks:
        inline = None
        keep = []
        for ln in body_lines:
            im = INLINE_ANSWER.match(ln.replace(HL_OPEN, "").replace(HL_CLOSE, ""))
            if im:
                inline = im.group(1).upper()
            else:
                keep.append(ln)
        stem, opts, marked = _parse_options("\n".join(keep))
        prompt = re.sub(r"[ ]+", " ", "\n".join(s.strip() for s in stem.split("\n") if s.strip())).strip()
        answer = inline or (LETTERS[marked] if marked is not None else None) or key.get(num)
        warn = []
        if len(opts) < 2:
            warn.append("variantlar topilmadi")
        if any(not o for o in opts):
            warn.append("bo‘sh variant bor (rasm/formula bo‘lishi mumkin)")
        if not prompt:
            warn.append("savol matni bo‘sh (rasm bo‘lishi mumkin)")
        if answer and opts and LETTERS.index(answer) >= len(opts):
            warn.append(f"javob «{answer}» variantlar ichida yo‘q")
            answer = None
        if not answer:
            warn.append("to‘g‘ri javob belgilanmagan")
        q = {"num": num, "prompt": prompt, "options": opts[:6], "answer": answer, "warnings": warn}
        questions.append(q)
        if warn:
            problems.append(num)
    return {"questions": questions, "key_found": bool(key), "problem_numbers": problems}
