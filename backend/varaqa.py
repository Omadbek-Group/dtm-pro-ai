"""Qog‘oz javob varaqasi: PDF chizish va suratdan o‘qish (skaner). Rasmni pymupdf ochadi, qolgani oddiy Python.

Varaqada to‘rt burchakda qora kvadrat bor: surat qiyshiq yoki teskari olinsa ham shular bo‘yicha to‘g‘rilanadi. Test kodi va
o‘quvchi raqami chop etilganda doiracha qilib bo‘yab qo‘yiladi, shuning uchun kimning varaqasi ekani o‘zi aniqlanadi.
"""
import html
import os

SCHEMA = """
CREATE TABLE IF NOT EXISTS sheet_scans(
    id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, test_id INTEGER NOT NULL REFERENCES key_tests(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, answers TEXT NOT NULL, created_at TEXT NOT NULL);
"""      # botda tasdiq kutayotgan varaqalar: javoblar tugmaga sig‘maydi
A4 = (595, 842)
MOST = 90                       # bitta varaqadagi savollar: 3 ustun, 30 qator
CORNERS = ((34, 34), (561, 34), (34, 808), (561, 808))
MARK, SIDE = 20, (64, 34)       # burchak kvadrati; chap yuqoridagisining yonida kichik kvadrat — varaqa boshi shu tomonda
CODE, WHO = 5, 7                # test kodi va o‘quvchi raqami xonalari
FILLED, GAP = 0.3, 0.12         # qoralik ulushi: bo‘yalgan deb hisoblash va eng yaqin raqibidan farqi
TALL = 3                        # bo‘yi enidan shuncha barobar uzun rasm (skrinshot) varaqa emas: o‘qilsa server xotirasi tugaydi
TWO = "?"                       # bitta savolga ikki belgi


def digit(col: int, d: int) -> tuple[float, float]:
    """col: 0–4 test kodi, 5–11 o‘quvchi raqami."""
    return 344 + col * 15 + (22 if col >= CODE else 0), 88 + d * 13.2


def bubble(n: int, k: int) -> tuple[float, float]:
    """n — savol (0 dan), k — variant (0 dan)."""
    return 80 + n // 30 * 172 + k * 21.5, 250 + n % 30 * 18


# ── Chizish ──
def pdf(title: str, code: str, total: int, letters: int, people: list[tuple[int | None, str]]) -> bytes:
    """people — (raqami, ismi); raqami None bo‘lsa ism qo‘lda yoziladi."""
    import pymupdf
    doc = pymupdf.open()
    for uid, name in people:
        p = doc.new_page(width=A4[0], height=A4[1])
        for x, y in CORNERS:
            p.draw_rect(pymupdf.Rect(x - MARK / 2, y - MARK / 2, x + MARK / 2, y + MARK / 2), color=0, fill=0)
        p.draw_rect(pymupdf.Rect(SIDE[0] - 5, SIDE[1] - 5, SIDE[0] + 5, SIDE[1] + 5), color=0, fill=0)
        who = f"<b>{html.escape(name)}</b>" if uid else "Ism: ______________________________"
        p.insert_htmlbox(pymupdf.Rect(34, 62, 318, 226), "<div style='font-family:sans-serif;font-size:10.5px;line-height:1.45'>"
                         f"<div style='font-size:15px'><b>{html.escape(title)}</b></div><p style='font-size:13px'>{who}</p><p>Test kodi: <b>{code}</b>, {total} ta savol</p>"
                         "<p>Doirachani qora yoki ko‘k ruchkada to‘liq bo‘yang. Bitta savolga bitta javob. Varaqani buklamang.</p></div>")
        for label, x in (("Test kodi", 338), ("O‘quvchi", 435)):
            p.insert_htmlbox(pymupdf.Rect(x, 62, x + 110, 80), f"<div style='font-family:sans-serif;font-size:9px'>{label}</div>")
        for col, ch in enumerate(code.zfill(CODE) + (str(uid).zfill(WHO) if uid else " " * WHO)):
            for d in range(10):
                _circle(p, digit(col, d), 5, str(d), ch == str(d))
        for n in range(total):
            x, y = bubble(n, 0)
            p.insert_text((x - 34 + (5 if n < 9 else 0), y + 3.6), str(n + 1), fontname="hebo", fontsize=10)
            for k in range(letters):
                _circle(p, bubble(n, k), 6.8, chr(65 + k), False)
    return doc.tobytes(garbage=3, deflate=True)


def _circle(p, at, r: float, ch: str, full: bool) -> None:
    p.draw_circle(at, r, color=0 if full else 0.35, fill=0 if full else None, width=0.7)
    if not full:
        p.insert_text((at[0] - r * 0.42, at[1] + r * 0.42), ch, fontname="helv", fontsize=r * 1.2, color=0.62)


# ── O‘qish ──
def _gray(page, width: int):
    import pymupdf
    z = width / page.rect.width
    p = page.get_pixmap(matrix=pymupdf.Matrix(z, z), colorspace=pymupdf.csGRAY, alpha=False)
    return p.samples, p.width, p.height, p.stride


def _dark(img) -> bytearray:
    """Atrofidan ancha qoraroq nuqtalar. Soya va notekis yorug‘likda ham ishlaydi: har nuqta o‘z atrofi bilan solishtiriladi."""
    px, w, h, st = img
    half, out, above = max(14, w // 18), bytearray(w * h), [0] * (w + 1)
    rows = [above]
    for y in range(h):
        s, row = 0, [0]
        for v, up in zip(px[y * st:y * st + w], above[1:]):
            s += v
            row.append(s + up)
        rows.append(row)
        above = row
    for y in range(h):
        y0, y1 = max(0, y - half), min(h, y + half + 1)
        top, low, line = rows[y0], rows[y1], px[y * st:y * st + w]
        for x in range(w):
            x0, x1 = max(0, x - half), min(w, x + half + 1)
            if line[x] * (x1 - x0) * (y1 - y0) < 0.62 * (low[x1] - low[x0] - top[x1] + top[x0]):
                out[y * w + x] = 1
    return out


def _squares(mask: bytearray, w: int, h: int) -> list[tuple[float, float, int]]:
    """To‘liq bo‘yalgan ixcham dog‘lar: (x, y, yuzasi)."""
    out, big = [], (w // 9) ** 2
    for start in range(len(mask)):
        if not mask[start]:
            continue
        mask[start], stack, n, sx, sy = 0, [start], 0, 0, 0
        x0, x1, y0, y1 = w, 0, h, 0
        while stack:
            i = stack.pop()
            y, x = divmod(i, w)
            n, sx, sy = n + 1, sx + x, sy + y
            x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
            for j, ok in ((i - 1, x), (i + 1, x < w - 1), (i - w, y), (i + w, y < h - 1)):
                if ok and mask[j]:
                    mask[j] = 0
                    stack.append(j)
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        if 36 <= n <= big and 0.55 < bw / bh < 1.8 and n > 0.52 * bw * bh:
            out.append((sx / n, sy / n, n))
    return out


def _warp(dst: list[tuple[float, float]]):
    """Varaqadagi nuqtani suratga o‘tkazuvchi funksiya (to‘rt burchak bo‘yicha perspektiva)."""
    m = []
    for (x, y), (u, v) in zip(CORNERS, dst):
        m += [[x, y, 1, 0, 0, 0, -u * x, -u * y, u], [0, 0, 0, x, y, 1, -v * x, -v * y, v]]
    for i in range(8):
        k = max(range(i, 8), key=lambda r: abs(m[r][i]))
        if abs(m[k][i]) < 1e-9:
            return None
        m[i], m[k] = m[k], m[i]
        m[i] = [a / m[i][i] for a in m[i]]
        for r in range(8):
            if r != i:
                m[r] = [a - m[r][i] * b for a, b in zip(m[r], m[i])]
    a, b, c, d, e, f, g, i = (row[8] for row in m)
    return lambda x, y: ((a * x + b * y + c) / (g * x + i * y + 1), (d * x + e * y + f) / (g * x + i * y + 1))


def _shade(img, at, x: float, y: float, r: float) -> float:
    """Varaqadagi (x, y) atrofidagi r radiusli doiraning o‘rtacha yorug‘ligi."""
    px, w, h, st = img
    s = n = 0
    for i in range(-3, 4):
        for j in range(-3, 4):
            if i * i + j * j <= 10:
                u, v = at(x + i * r / 3, y + j * r / 3)
                u, v = int(u + 0.5), int(v + 0.5)
                if not (0 <= u < w and 0 <= v < h):
                    return 255.0
                s, n = s + px[v * st + u], n + 1
    return s / n


def _pick(img, at, places: list[tuple[float, float]], r: float, white: float) -> int:
    """Qaysi doiracha bo‘yalgan: raqami, -1 — hech biri, -2 — bittadan ko‘p."""
    ink = sorted(((1 - _shade(img, at, x, y, r) / white, k) for k, (x, y) in enumerate(places)), reverse=True)
    if ink[0][0] < FILLED or ink[0][0] - ink[-1][0] < GAP:
        return -1
    return -2 if ink[1][0] >= FILLED and ink[0][0] - ink[1][0] < GAP * 2 else ink[0][1]


def _locate(page):
    """Suratdagi varaqa: (rasm, o‘tkazgich) yoki None."""
    small = _gray(page, 620)
    spots = _squares(_dark(small), small[1], small[2])
    if len(spots) < 5:
        return None
    largest = sorted(s[2] for s in spots)[-min(6, len(spots))]
    spots = [s for s in spots if s[2] >= largest * 0.45]
    ends = [sorted(spots, key=f)[:3] for f in (lambda s: s[0] + s[1], lambda s: s[1] - s[0], lambda s: s[0] - s[1], lambda s: -s[0] - s[1])]
    img, best = _gray(page, 1500), None
    k = img[1] / small[1]
    for tl in ends[0]:
        for tr in ends[1]:
            for bl in ends[2]:
                for br in ends[3]:
                    if len({tl, tr, bl, br}) < 4:
                        continue
                    sizes = [s[2] for s in (tl, tr, bl, br)]
                    if min(sizes) < 0.4 * max(sizes):
                        continue
                    for turn in ((tl, tr, bl, br), (tr, br, tl, bl), (br, bl, tr, tl), (bl, tl, br, tr)):      # 0, 90, 180, 270 daraja
                        at = _warp([(x * k, y * k) for x, y, _ in turn])
                        if not at:
                            continue
                        paper = _shade(img, at, 300, 40, 6)
                        if paper < 60 or _shade(img, at, *SIDE, 3) > 0.6 * paper or any(
                                _shade(img, at, x, y, 6) < 0.72 * paper for x, y in ((531, 34), (64, 808), (531, 808), (34, 64), (561, 778))):
                            continue
                        score = sum(sizes)
                        if not best or score > best[0]:
                            best = (score, at)
    return (img, best[1]) if best else None


def _white(img, at, x: float, y: float) -> float:
    return max(_shade(img, at, x + dx, y + dy, 1.2) for dx, dy in ((0, 9), (0, -9), (10.7, 9), (10.7, -9)))


def read(name: str, data: bytes, test) -> list[dict]:
    """Har sahifa: {} — varaqa topilmadi, yoki {code, student, answers, total}. test(code) → (savollar soni, variantlar) yoki None."""
    import pymupdf
    out = []
    doc = pymupdf.open(stream=data, filetype=os.path.splitext(name.lower())[1].lstrip(".") or "jpg")
    for page in list(doc)[:40]:
        found = _locate(page) if page.rect.height <= TALL * page.rect.width else None
        if not found:
            out.append({})
            continue
        img, at = found
        nums = [_pick(img, at, [digit(c, d) for d in range(10)], 3.2, _white(img, at, *digit(c, 4)) or 255) for c in range(CODE + WHO)]
        code, who = nums[:CODE], nums[CODE:]
        row = {"code": "".join(map(str, code)) if min(code) >= 0 else "", "student": int("".join(map(str, who))) if min(who) >= 0 else None, "answers": "", "total": 0}
        if row["code"] and (size := test(row["code"])):
            total, letters = size
            picks = [_pick(img, at, [bubble(n, k) for k in range(letters)], 4.4, max(_white(img, at, *bubble(n, 0)), _white(img, at, *bubble(n, letters - 1)), 1)) for n in range(total)]
            row.update(total=total, answers="".join("-" if p == -1 else TWO if p == -2 else chr(65 + p) for p in picks))
        out.append(row)
    return out
