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
Rasmlar ([[img:fayl]] belgisi bilan) va Word formulalari (x², √(…), a/b, ^{…}, _{…}) ham olinadi.
MathType (WMF/EMF) formulalari brauzerda ko‘rinmaydi — ular haqida ogohlantirish beriladi.
"""
from __future__ import annotations

import glob
import io
import os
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
CYR = str.maketrans("АВСДЕ", "ABCDE")      # kirill klaviaturasida yozilgan bir xil ko‘rinishli harflar
KEY_PAIR = re.compile(r"(\d{1,3})\s*[-–—.)=:]?\s*\(?([A-Fa-f])\b")


# ───────────────────────────── Rasm va formulalar ─────────────────────────────
IMG_RE = re.compile(r"\[\[img:([A-Za-z0-9_.-]+)\]\]")
UNSUPPORTED = "[[nofmt]]"            # ko‘rsatib bo‘lmaydigan obyekt (WMF/EMF, MathType OLE)
WEB_EXT = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_IMAGE = 3 * 1024 * 1024
_SUP = str.maketrans("0123456789+-−=()niox", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿⁱᵒˣ")
_SUB = str.maketrans("0123456789+-−=()", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎")
_SUP_OK, _SUB_OK = set("0123456789+-−=()niox"), set("0123456789+-−=()")


def tidy_math(text: str) -> str:
    """^{2} → ², _{2} → ₂ (iloji bo‘lsa). Qolganlari ^{…}/_{…} ko‘rinishida qoladi — sayt ularni yuqori/quyi indeks qiladi."""
    text = re.sub(r"\^\{([^{}]*)\}", lambda m: m.group(1).translate(_SUP) if m.group(1) and set(m.group(1)) <= _SUP_OK
                  else m.group(0), text)
    return re.sub(r"_\{([^{}]*)\}", lambda m: m.group(1).translate(_SUB) if m.group(1) and set(m.group(1)) <= _SUB_OK
                  else m.group(0), text)


def to_web_image(blob: bytes, ext: str):
    """Rasmni brauzer ko‘rsata oladigan formatga keltiradi. Bo‘lmasa None."""
    ext = (ext or "").lower().lstrip(".")
    if ext in WEB_EXT:
        return blob, "jpg" if ext == "jpeg" else ext
    if ext in ("wmf", "emf", "x-wmf", "x-emf"):
        return None  # vektor formulalar (MathType) — serverda aylantirib bo‘lmaydi
    try:
        import pymupdf
        pix = pymupdf.Pixmap(blob)
        if pix.alpha or pix.n > 3:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        return pix.tobytes("png"), "png"
    except Exception:  # noqa: BLE001
        return None


def _image_marker(blob: bytes, ext: str, save) -> str:
    if save is None:
        return ""
    conv = to_web_image(blob, ext)
    if not conv or len(conv[0]) > MAX_IMAGE:
        return UNSUPPORTED
    name = save(*conv)
    return f"[[img:{name}]]" if name else ""


# ── Word formulalari (OMML) → matn ──
_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_V = "urn:schemas-microsoft-com:vml"
_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"


def _wrap(x: str) -> str:
    return x if re.fullmatch(r"[\w.,²³⁰¹⁴-⁹]+", x or "") else f"({x})"


def omml_text(el) -> str:
    tag = el.tag.rsplit("}", 1)[-1]
    find = lambda n: el.find(f"{{{_M}}}{n}")
    sub = lambda n: omml_text(find(n)) if find(n) is not None else ""

    def prop(n, default):
        pr = el.find(f"{{{_M}}}{tag}Pr")
        node = pr.find(f"{{{_M}}}{n}") if pr is not None else None
        return default if node is None else node.get(f"{{{_M}}}val", "")

    if el.tag == f"{{{_M}}}t":
        return el.text or ""
    if tag.endswith("Pr"):
        return ""
    if tag == "f":
        return f"{_wrap(sub('num'))}/{_wrap(sub('den'))}"
    if tag == "sSup":
        return sub("e") + "^{" + sub("sup") + "}"
    if tag == "sSub":
        return sub("e") + "_{" + sub("sub") + "}"
    if tag == "sSubSup":
        return sub("e") + "_{" + sub("sub") + "}^{" + sub("sup") + "}"
    if tag == "sPre":
        return "_{" + sub("sub") + "}^{" + sub("sup") + "}" + sub("e")
    if tag == "rad":
        deg = sub("deg").strip()
        return ("^{" + deg + "}" if deg else "") + "√" + _wrap(sub("e"))
    if tag == "d":
        parts = [omml_text(x) for x in el.findall(f"{{{_M}}}e")]
        return prop("begChr", "(") + prop("sepChr", ",").join(parts) + prop("endChr", ")")
    if tag == "nary":
        lo, hi = sub("sub").strip(), sub("sup").strip()
        return (prop("chr", "∫") + ("_{" + lo + "}" if lo else "") + ("^{" + hi + "}" if hi else "") + " "
                + sub("e"))
    if tag == "acc":
        return sub("e") + prop("chr", "\u0302")
    if tag == "func":
        return sub("fName") + _wrap(sub("e"))
    return "".join(omml_text(ch) for ch in el)


# ───────────────────────────── Matnni olish ─────────────────────────────
def _docx_text(data: bytes, save=None) -> str:
    import docx  # python-docx

    d = docx.Document(io.BytesIO(data))
    rels = d.part.related_parts
    ext_of = {"image/png": "png", "image/jpeg": "jpg", "image/gif": "gif", "image/bmp": "bmp",
              "image/tiff": "tiff", "image/webp": "webp", "image/x-wmf": "wmf", "image/x-emf": "emf"}

    def image(rid) -> str:
        part = rels.get(rid)
        if part is None:
            return ""
        return _image_marker(part.blob, ext_of.get(getattr(part, "content_type", ""), "bin"), save)

    def highlighted(r) -> bool:
        rpr = r.find(f"{{{_W}}}rPr")
        if rpr is None:
            return False
        if rpr.find(f"{{{_W}}}highlight") is not None:
            return True
        shd = rpr.find(f"{{{_W}}}shd")
        return shd is not None and (shd.get(f"{{{_W}}}fill") or "auto").lower() not in ("auto", "ffffff", "")

    def txt(el) -> str:
        tag = el.tag
        if tag == f"{{{_MC}}}Fallback" or tag in (f"{{{_W}}}rPr", f"{{{_W}}}pPr", f"{{{_W}}}instrText",
                                                   f"{{{_W}}}delText"):
            return ""
        if tag == f"{{{_W}}}t":
            return el.text or ""
        if tag == f"{{{_W}}}tab":
            return " "
        if tag in (f"{{{_W}}}br", f"{{{_W}}}cr"):
            return "\n"
        if tag == f"{{{_A}}}blip":
            return image(el.get(f"{{{_R}}}embed"))
        if tag == f"{{{_V}}}imagedata":
            return image(el.get(f"{{{_R}}}id"))
        if tag in (f"{{{_M}}}oMath", f"{{{_M}}}oMathPara"):
            return tidy_math(omml_text(el))
        s = "".join(txt(ch) for ch in el)
        if tag == f"{{{_W}}}r" and s.strip() and highlighted(el):
            s = HL_OPEN + s + HL_CLOSE
        return s

    lines: list[str] = []
    for el in d.element.body.iterchildren():
        if el.tag == f"{{{_W}}}p":
            lines.append(txt(el))
        elif el.tag == f"{{{_W}}}tbl":
            for p in el.iter(f"{{{_W}}}p"):
                lines.append(txt(p))
    return "\n".join(lines)


def _pdf_text_pypdf(data: bytes) -> str:
    from pypdf import PdfReader

    r = PdfReader(io.BytesIO(data))
    if r.is_encrypted:
        try:
            r.decrypt("")
        except Exception as e:  # noqa: BLE001
            raise ValueError("PDF parol bilan himoyalangan") from e
    return "\n".join((p.extract_text() or "") for p in r.pages)


def _pdf_text(data: bytes, save=None) -> str:
    """PDF: matn qatorlari va rasmlar sahifadagi joylashuv tartibida; yuqori indekslar ^{…} bo‘ladi."""
    try:
        import pymupdf
    except ImportError:
        return _pdf_text_pypdf(data)
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as e:  # noqa: BLE001
        raise ValueError("PDF buzilgan yoki o‘qib bo‘lmaydi") from e
    if doc.needs_pass and not doc.authenticate(""):
        raise ValueError("PDF parol bilan himoyalangan")
    lines: list[str] = []
    for page in doc:
        for b in page.get_text("dict", sort=True)["blocks"]:
            if b["type"] == 1:
                x0, y0, x1, y1 = b["bbox"]
                if x1 - x0 >= 12 and y1 - y0 >= 8:
                    m = _image_marker(b["image"], b.get("ext", "png"), save)
                    if m and m != UNSUPPORTED:
                        lines.append(m)
                continue
            for ln in b.get("lines", []):
                parts = []
                for sp in ln["spans"]:
                    t = sp["text"]
                    if sp["flags"] & 1 and t.strip():      # yuqori indeks (daraja)
                        t = "^{" + t.strip() + "}"
                    parts.append(t)
                lines.append(tidy_math("".join(parts)))
    return "\n".join(lines)


def extract_text(filename: str, data: bytes, save=None, least: int = 20) -> str:
    """save(blob, ext) -> fayl nomi: rasmlarni saqlash uchun (berilmasa rasmlar tashlab yuboriladi). least — PDF dagi eng kam belgi."""
    if len(data) > MAX_BYTES:
        raise ValueError("Fayl juda katta (maksimum 8 MB)")
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        text = _pdf_text(data, save)
        if len(IMG_RE.sub("", text).strip()) < least:
            raise ValueError("PDF ichidan matn topilmadi, u skanerlangan (rasm) bo‘lishi mumkin. Savollarni surat qilib yuklang "
                             "yoki shu PDF bilan «Kalitli test» yarating")
        return text
    if name.endswith(".docx"):
        return _docx_text(data, save)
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


# ───────────────────────────── Rasmdan o‘qish (OCR) ─────────────────────────────
OCR_LANGS = ("uzb", "eng", "rus")
OCR_PAGES = 10


_LOOK = str.maketrans("АВСЕНКМОРТХасеорхуЅІі", "ABCEHKMOPTXaceopxySIi")


def one_script(text: str) -> str:
    """OCR lotincha matnga bir xil ko‘rinishli kirill harf aralashtiradi («С)» varianti yo‘qolib qoladi). Ruscha matn tegilmaydi."""
    latin, cyr = len(re.findall("[A-Za-z]", text)), len(re.findall("[А-яЁё]", text))
    text = re.sub("[ʻʼ`´]", "‘", text)
    return text.translate(_LOOK) if latin > cyr else text


def ocr_dir() -> str:
    """Tesseract til fayllari turgan papka (Dockerfile o‘rnatadi); yo‘q bo‘lsa ''. Dvigatelning o‘zi pymupdf ichida."""
    for d in filter(None, (os.environ.get("TESSDATA_PREFIX"), *sorted(glob.glob("/usr/share/tesseract-ocr/*/tessdata")))):
        if os.path.isfile(os.path.join(d, "uzb.traineddata")):
            return d
    return ""


def is_image(filename: str) -> bool:
    return os.path.splitext((filename or "").lower())[1].lstrip(".") in WEB_EXT


def ocr(filename: str, data: bytes) -> str:
    """Rasm yoki skanerlangan PDF dagi matn. Formulali va qo‘lyozma sahifa yomon o‘qiladi: natijani ustoz tekshiradi."""
    if len(data) > MAX_BYTES:
        raise ValueError("Fayl juda katta (maksimum 8 MB)")
    folder = ocr_dir()
    if not folder:
        raise ValueError("Rasmdan o‘qish bu serverda yoqilmagan. Savollarni Word yoki PDF qilib yuklang")
    import pymupdf
    langs = "+".join(x for x in OCR_LANGS if os.path.isfile(os.path.join(folder, x + ".traineddata")))
    try:
        doc, out = pymupdf.open(stream=data, filetype=os.path.splitext(filename.lower())[1].lstrip(".") or "jpg"), []
        for page in list(doc)[:OCR_PAGES]:
            zoom = min(max(2200 / max(page.rect.width, 1), 0.5), 6)      # Telegram rasmi 1280 nuqtagacha: mayda harf kattalashtiriladi
            pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
            out.append(_pdf_text(pix.pdfocr_tobytes(language=langs, tessdata=folder)))
    except ValueError:
        raise
    except Exception as e:  # noqa: BLE001 — buzuq rasm yoki OCR xatosi
        print("Rasmdan o‘qilmadi:", repr(e)[:200])
        raise ValueError("Rasmni o‘qib bo‘lmadi. Yorug‘ joyda, tik va yaqindan qayta suratga oling")
    return one_script("\n".join(out))


# ───────────────────────────── Ajratish ─────────────────────────────
def _norm(text: str) -> list[str]:
    text = text.replace("\r", "\n").replace("\xa0", " ").replace("\t", " ")
    return [re.sub(r"[ ]{2,}", " ", ln).rstrip() for ln in text.split("\n")]


def key_pairs(text: str) -> dict[int, str]:
    """Faqat kalitdan iborat matn: «1-A 2-B», «1a2b», raqamsiz «ABCD» yoki jadval (bir qatorda raqamlar, ostida harflar).
    So‘zli qatorlar (sarlavha, ism) tashlab yuboriladi. Raqam va harflar mos kelmasa ValueError."""
    lines = [KEY_HEAD.sub("", ln).upper().translate(CYR) for ln in _norm(text)]
    toks = [t for ln in lines if not any(re.search("[^A-F]", w) for w in re.findall(r"[^\W\d_]{2,}", ln))
            for t in re.findall(r"(?<!\d)\d{1,3}(?!\d)|[A-F]", ln)]
    if not any(t.isdigit() for t in toks):
        return dict(enumerate(toks, 1))
    wait, out = [], {}
    for t in toks:
        if t.isdigit():
            wait.append(int(t))
        elif not wait or wait[0] in out:
            raise ValueError("Kalitdagi savol raqamlari va harflar mos kelmadi")
        else:
            out[wait.pop(0)] = t
    if wait:
        raise ValueError(f"Kalitda {wait[0]}-savolning javobi topilmadi")
    return out


def read_key(text: str) -> dict[int, str]:
    """Kalit fayli: toza kalit yoki javoblari belgilangan savollar."""
    qs = [q for q in parse_questions(text)["questions"] if len(q["options"]) > 1]
    key = {q["num"]: q["answer"] for q in qs if q["answer"]} if qs else key_pairs(text)
    if not key:
        raise ValueError("Javoblar topilmadi. Kalit «1-A 2-B 3-C» ko‘rinishida bo‘lsin")
    return key


def _split_key(lines: list[str]) -> tuple[list[str], dict[int, str]]:
    """Fayl oxiridagi javoblar kalitini ajratadi."""
    for i in range(len(lines) - 1, -1, -1):
        m = KEY_HEAD.match(lines[i])
        if not m:
            continue
        rest = lines[i][m.end():] + "\n" + "\n".join(lines[i + 1:])
        pairs = KEY_PAIR.findall(rest)
        try:                                   # jadval kalit: avval raqamlar qatori, keyin harflar qatori
            table = key_pairs(rest)
        except ValueError:
            table = {}
        if len(table) > 1 and len(table) >= len(pairs):
            return lines[:i], table
        if len(pairs) >= 2 or (pairs and not lines[i + 1:]):
            return lines[:i], {int(n): a.upper() for n, a in pairs}
    return lines, {}


def _marker(letter: str) -> re.Pattern:
    return re.compile(rf"(?:^|(?<=[\s{HL_OPEN}*\]]))\(?{letter}\s*[).]\s*", re.M)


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
        if UNSUPPORTED in prompt or any(UNSUPPORTED in o for o in opts):
            warn.append("ko‘rsatib bo‘lmaydigan formula/rasm bor (MathType/WMF) — uni rasm (PNG) qilib qo‘ying")
            prompt = prompt.replace(UNSUPPORTED, "[formula]")
            opts = [o.replace(UNSUPPORTED, "[formula]") for o in opts]
        q = {"num": num, "prompt": prompt, "options": opts[:6], "answer": answer, "warnings": warn}
        questions.append(q)
        if warn:
            problems.append(num)
    return {"questions": questions, "key_found": bool(key), "problem_numbers": problems}
