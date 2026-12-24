"""Yozma mashq: matematikadan javobi yoziladigan masalalar (tenglama, geometriya, matnli masala).

Rasmiy DTM faqat yopiq savollardan iborat, shuning uchun bular imtihonga tushmaydi, alohida mashq bo‘lib turadi.
Har bir qolip bir necha son bilan to‘ldiriladi, javob o‘sha sonlardan hisoblanadi: qo‘lda yozilgan javob xatosi bo‘lmaydi.
"""
import random
import re
from fractions import Fraction
from math import isqrt

SUBJECT = "Matematika"
TOPICS = {"tenglama": "Tenglamalar", "geometriya": "Geometriya", "masala": "Matnli masalalar"}
LEVELS = {1: "Boshlang‘ich", 2: "O‘rta", 3: "Kuchli"}
_TASKS: list[tuple] = []      # (qolip, mavzu, daraja, [sonlar], funksiya)


def task(topic: str, level: int, *params: tuple):
    def add(f):
        _TASKS.append((f.__name__, topic, level, params, f))
        return f
    return add


def num(x) -> str:
    """5/2 → 2,5; manfiy son haqiqiy minus bilan."""
    x = Fraction(x)
    s = str(x.numerator) if x.denominator == 1 else f"{float(x):.10f}".rstrip("0").replace(".", ",")
    return s.replace("-", "−")


def poly(*k) -> str:
    """(1, -5, 6) → x² − 5x + 6"""
    out = ""
    for p, a in zip(range(len(k) - 1, -1, -1), k):
        if a:
            x = {0: "", 1: "x"}.get(p) if p < 2 else "x" + "⁰¹²³⁴"[p]
            sign = ("−" if a < 0 else "") if not out else (" − " if a < 0 else " + ")
            out += sign + ("" if abs(a) == 1 and x else num(abs(a))) + x
    return out or "0"


def root(x: int) -> int:
    r = isqrt(x)
    assert r * r == x, x
    return r


# ─────────────── Tenglamalar ───────────────
@task("tenglama", 1, (7, -4, 3, 5), (5, 9, 2, -4), (9, -11, 4, 3), (6, 13, -2, -2))
def chiziqli(a, b, c, x):
    d = a * x + b - c * x
    return (f"Tenglamani yeching:\n{poly(a, b)} = {poly(c, d)}", [x],
            f"x li hadlarni chapga, sonlarni o‘ngga o‘tkazamiz: {poly(a - c, 0)} = {num(d - b)}\nx = {num(x)}")


@task("tenglama", 1, (2, 7), (-3, 8), (-5, -4), (6, -9))
def kvadrat(p, q):
    return (f"Tenglamani yeching, ikkala ildizni yozing:\n{poly(1, -p - q, p * q)} = 0", [p, q],
            f"Viyet teoremasi: ildizlar yig‘indisi {num(p + q)}, ko‘paytmasi {num(p * q)}.\nShunday sonlar: {num(p)} va {num(q)}.")


@task("tenglama", 1, (3, 2, 5, 2), (4, -1, 2, 7), (2, 5, -3, 4), (5, 3, 6, -1))
def sistema(a, b, x, y):
    s1, s2 = a * x + b * y, x - y
    by = f"{'+' if b > 0 else '−'} {'' if abs(b) == 1 else abs(b)}y"
    return (f"Tenglamalar sistemasini yeching va x · y ni toping:\n{a}x {by} = {num(s1)}\nx − y = {num(s2)}", [x * y],
            f"Ikkinchi tenglamadan x = y {'+' if s2 >= 0 else '−'} {abs(s2)}. Birinchisiga qo‘ysak, y = {num(y)}, x = {num(x)}.\nx · y = {num(x * y)}")


@task("tenglama", 2, (1, 3, 2, 4, 7), (4, 2, 5, 3, 11), (3, 1, 4, 5, 21), (5, 4, 3, 2, 10))
def kasrli(a, b, p, q, x):
    s = Fraction(x + a, p) + Fraction(x - b, q)
    return (f"Tenglamani yeching:\n(x + {a})/{p} + (x − {b})/{q} = {num(s)}", [x],
            f"Ikkala tomonni {p * q} ga ko‘paytiramiz: {q}(x + {a}) + {p}(x − {b}) = {num(s * p * q)}\n"
            f"{p + q}x = {num(s * p * q - q * a + p * b)}\nx = {num(x)}")


@task("tenglama", 2, (3, 4), (5, -1), (-7, 2), (9, 3))
def kvadrat_kasr(p, q):
    k = (2, -2 * q - p, p * q)
    d = k[1] ** 2 - 4 * k[0] * k[2]
    return (f"Tenglamani yeching, ikkala ildizni yozing:\n{poly(*k)} = 0", [Fraction(p, 2), q],
            f"D = b² − 4ac = {d}, √D = {root(d)}\nx = ({num(-k[1])} ± {root(d)}) / 4, ildizlar: {num(Fraction(p, 2))} va {num(q)}")


@task("tenglama", 2, (2, 3, 7), (3, 6, 9), (4, 2, 10), (5, 5, 20))
def modul(a, b, c):
    r = [Fraction(b + c, a), Fraction(b - c, a)]
    return (f"Tenglamani yeching, ikkala ildizni yozing:\n|{poly(a, -b)}| = {c}", r,
            f"Modul ichidagi ifoda {c} yoki −{c} ga teng.\n{poly(a, -b)} = {c}, x = {num(r[0])}\n{poly(a, -b)} = −{c}, x = {num(r[1])}")


@task("tenglama", 2, (1, 5, 0), (2, 7, 1), (3, 6, 1), (1, 8, -1))
def ildizli(c, r, other):
    a, b = r + other - 2 * c, c * c - r * other
    return (f"Tenglamani yeching:\n√({poly(a, b)}) = {poly(1, -c)}", [r],
            f"Ikkala tomonni kvadratga ko‘taramiz: {poly(1, -r - other, r * other)} = 0, ildizlari {num(r)} va {num(other)}.\n"
            f"x = {num(other)} da o‘ng tomon manfiy ({num(other - c)}), u chet ildiz. Javob: {num(r)}")


@task("tenglama", 2, (2, 1, 3), (3, 1, 2), (2, 2, 4), (5, 1, 1))
def korsatkichli(b, k, x):
    n = b ** x * (b ** k + 1)
    return (f"Tenglamani yeching:\n{b}^{{x+{k}}} + {b}^{{x}} = {n}", [x],
            f"{b}^{{x}} ni qavsdan chiqaramiz: {b}^{{x}} · ({b ** k} + 1) = {n}\n{b}^{{x}} = {b ** x}, demak x = {x}")


@task("tenglama", 2, (3, 12), (4, 20), (5, 15), (2, 15))
def ildiz_berilgan(r, c):
    p = -(Fraction(c, r) + r)
    return (f"x² + px + {c} = 0 tenglamaning ildizlaridan biri {r} ga teng. p ni toping.", [p],
            f"Ildizni o‘rniga qo‘yamiz: {r * r} + {r}p + {c} = 0\n{r}p = −{r * r + c}\np = {num(p)}")


@task("tenglama", 2, (-3, 4), (2, 9), (-6, -1), (-2, 7))
def butun_yechim(a, b):
    return (f"Tengsizlikning nechta butun yechimi bor?\n{poly(1, -a - b, a * b)} < 0", [b - a - 1],
            f"Ildizlar: {num(a)} va {num(b)}. Tengsizlik {num(a)} < x < {num(b)} oraliqda bajariladi.\n"
            f"Butun sonlar {num(a + 1)} dan {num(b - 1)} gacha: {b - a - 1} ta")


@task("tenglama", 3, (1, 4, 2, 2), (3, 8, 2, 2), (2, 9, 1, 3), (5, 8, 1, 2))
def logarifmli(a, u, v, base):
    x, b, k = a + u, a + u - v, 0
    while base ** k < u * v:
        k += 1
    assert base ** k == u * v
    return (f"Tenglamani yeching:\nlog_{{{base}}}(x − {a}) + log_{{{base}}}(x − {b}) = {k}", [x],
            f"(x − {a})(x − {b}) = {base ** k}, bundan x = {x} yoki x = {num(a - v)}.\n"
            f"Aniqlanish sohasi x > {max(a, b)}, shuning uchun javob: {x}")


@task("tenglama", 3, (1, 3), (2, 5), (1, 4), (3, 4))
def bikvadrat(p, q):
    return (f"Tenglamaning barcha ildizlarini yozing:\n{poly(1, 0, -p * p - q * q, 0, p * p * q * q)} = 0", [p, -p, q, -q],
            f"x² = t deb olamiz: t² − {p * p + q * q}t + {p * p * q * q} = 0, t = {p * p} yoki t = {q * q}.\nx = ±{p}, x = ±{q}")


@task("tenglama", 3, (7, 10), (9, 14), (6, 4), (8, 11))
def ayniyat(s, p):
    return (f"x + y = {s} va xy = {p}. x² + y² ni toping.", [s * s - 2 * p],
            f"x² + y² = (x + y)² − 2xy = {s * s} − {2 * p} = {s * s - 2 * p}")


# ─────────────── Geometriya ───────────────
@task("geometriya", 1, (6, 8), (5, 12), (9, 12), (8, 15))
def gipotenuza(a, b):
    c = root(a * a + b * b)
    return (f"To‘g‘ri burchakli uchburchakning katetlari {a} sm va {b} sm. Gipotenuzani toping (sm).", [c],
            f"Pifagor teoremasi: c² = {a * a} + {b * b} = {c * c}, c = {c} sm")


@task("geometriya", 1, (40,), (76,), (110,), (54,))
def teng_yonli(a):
    return (f"Teng yonli uchburchakning uchidagi burchagi {a}°. Asosidagi burchakni toping (gradus).", [Fraction(180 - a, 2)],
            f"Uchburchak burchaklari yig‘indisi 180°, asosidagi ikki burchak teng: (180 − {a}) / 2 = {num(Fraction(180 - a, 2))}°")


@task("geometriya", 1, (8,), (10,), (12,), (9,))
def kopburchak(n):
    return (f"Qavariq ko‘pburchak ichki burchaklarining yig‘indisi {180 * (n - 2)}°. Uning nechta tomoni bor?", [n],
            f"180(n − 2) = {180 * (n - 2)}\nn − 2 = {n - 2}, n = {n}")


@task("geometriya", 1, (13, 5), (17, 8), (25, 7), (10, 6))
def urinma(d, r):
    return (f"Radiusi {r} sm bo‘lgan aylana markazidan {d} sm uzoqdagi nuqtadan urinma o‘tkazildi. Urinma kesmasining uzunligini toping (sm).",
            [root(d * d - r * r)], f"Radius urinmaga perpendikular: {d}² − {r}² = {d * d - r * r}\nUzunligi √{d * d - r * r} = {root(d * d - r * r)} sm")


@task("geometriya", 1, (35,), (48,), (27,), (62,))
def markaziy(a):
    return (f"Aylanaga ichki chizilgan burchak {a}°. Shu yoyga tiralgan markaziy burchakni toping (gradus).", [2 * a],
            f"Markaziy burchak shu yoyga tiralgan ichki burchakdan ikki marta katta: 2 · {a} = {2 * a}°")


@task("geometriya", 1, (1, 2, 4, 6), (-2, 3, 4, 11), (-1, -5, 4, 7), (3, -4, -3, 4))
def masofa(x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    return (f"A({num(x1)}; {num(y1)}) va B({num(x2)}; {num(y2)}) nuqtalar orasidagi masofani toping.", [root(dx * dx + dy * dy)],
            f"AB² = {abs(dx)}² + {abs(dy)}² = {dx * dx + dy * dy}\nAB = {root(dx * dx + dy * dy)}")


@task("geometriya", 2, (13, 5), (17, 8), (25, 7), (26, 10))
def togri_tortburchak(d, a):
    b = root(d * d - a * a)
    return (f"To‘g‘ri to‘rtburchakning diagonali {d} sm, bir tomoni {a} sm. Yuzini toping (sm²).", [a * b],
            f"Ikkinchi tomon: √({d * d} − {a * a}) = {b} sm\nYuzi: {a} · {b} = {a * b} sm²")


@task("geometriya", 2, (13, 14, 15), (9, 10, 17), (7, 15, 20), (10, 13, 13))
def geron(a, b, c):
    p = (a + b + c) // 2
    s = root(p * (p - a) * (p - b) * (p - c))
    return (f"Uchburchakning tomonlari {a}, {b} va {c} sm. Yuzini toping (sm²).", [s],
            f"Geron formulasi: p = {p}\nS = √({p} · {p - a} · {p - b} · {p - c}) = {s} sm²")


@task("geometriya", 2, (3, 4), (5, 12), (8, 15), (9, 12))
def ichki_radius(a, b):
    c = root(a * a + b * b)
    r = Fraction(a + b - c, 2)
    return (f"Katetlari {a} sm va {b} sm bo‘lgan to‘g‘ri burchakli uchburchakka ichki chizilgan aylana radiusini toping (sm).", [r],
            f"c = {c} sm\nr = (a + b − c) / 2 = ({a} + {b} − {c}) / 2 = {num(r)} sm")


@task("geometriya", 2, (2, 3, 12), (3, 5, 27), (1, 4, 6), (4, 5, 32))
def oxshash(m, n, s):
    return (f"Ikki o‘xshash uchburchakning mos tomonlari nisbati {m} : {n}. Kichigining yuzi {s} sm². Kattasining yuzini toping (sm²).",
            [Fraction(s * n * n, m * m)],
            f"Yuzlar nisbati tomonlar nisbatining kvadratiga teng: {m * m} : {n * n}\nS = {s} · {n * n} / {m * m} = {num(Fraction(s * n * n, m * m))} sm²")


@task("geometriya", 2, (12, 16), (10, 24), (18, 24), (30, 40))
def romb(d, e):
    a = root((d * d + e * e) // 4)
    h = Fraction(d * e, 2 * a)
    if h.denominator in (13,):      # 120/13 kabi cheksiz kasr chiqsa, balandlik emas, tomon so‘raladi
        return (f"Rombning diagonallari {d} sm va {e} sm. Tomonini toping (sm).", [a],
                f"Diagonallar perpendikular va teng ikkiga bo‘linadi: a² = {d // 2}² + {e // 2}² = {a * a}, a = {a} sm")
    return (f"Rombning diagonallari {d} sm va {e} sm. Balandligini toping (sm).", [h],
            f"Tomoni: √({d // 2}² + {e // 2}²) = {a} sm\nYuzi: {d} · {e} / 2 = {d * e // 2} sm²\nBalandligi: {d * e // 2} / {a} = {num(h)} sm")


@task("geometriya", 2, (16, 10, 5), (20, 8, 10), (25, 15, 13), (30, 14, 17))
def trapetsiya(a, b, c):
    k = (a - b) // 2
    h = root(c * c - k * k)
    return (f"Teng yonli trapetsiyaning asoslari {a} sm va {b} sm, yon tomoni {c} sm. Yuzini toping (sm²).", [(a + b) * h // 2],
            f"Balandlik: √({c}² − {k}²) = {h} sm\nS = ({a} + {b}) / 2 · {h} = {(a + b) * h // 2} sm²")


@task("geometriya", 2, (13, 5), (10, 6), (17, 15), (25, 24))
def vatar(r, d):
    h = root(r * r - d * d)
    return (f"Radiusi {r} sm bo‘lgan aylanada vatar markazdan {d} sm uzoqlikda joylashgan. Vatar uzunligini toping (sm).", [2 * h],
            f"Vatarning yarmi: √({r}² − {d}²) = {h} sm\nVatar: 2 · {h} = {2 * h} sm")


@task("geometriya", 2, (6, 9, 10), (8, 12, 15), (10, 15, 20), (12, 9, 14))
def bissektrisa(a, b, c):
    x = Fraction(c * a, a + b)
    return (f"ABC uchburchakda AB = {a} sm, AC = {b} sm, BC = {c} sm. A burchak bissektrisasi BC ni D nuqtada kesadi. BD ni toping (sm).", [x],
            f"BD : DC = AB : AC = {a} : {b}\nBD = {c} · {a} / {a + b} = {num(x)} sm")


@task("geometriya", 2, (2, 3, 6), (1, 4, 8), (2, 6, 9), (3, 4, 12))
def parallelepiped(a, b, c):
    d = root(a * a + b * b + c * c)
    return (f"To‘g‘ri burchakli parallelepipedning o‘lchamlari {a}, {b} va {c} sm. Diagonalini toping (sm).", [d],
            f"d² = {a * a} + {b * b} + {c * c} = {d * d}, d = {d} sm")


@task("geometriya", 3, (13, 14, 15), (5, 5, 6), (9, 10, 17), (7, 15, 20))
def tashqi_radius(a, b, c):
    p = (a + b + c) // 2
    s = root(p * (p - a) * (p - b) * (p - c))
    r = Fraction(a * b * c, 4 * s)
    return (f"Tomonlari {a}, {b} va {c} sm bo‘lgan uchburchakka tashqi chizilgan aylana radiusini toping (sm).", [r],
            f"Geron formulasi bo‘yicha S = {s} sm²\nR = abc / (4S) = {a * b * c} / {4 * s} = {num(r)} sm")


@task("geometriya", 3, (3, 5), (5, 13), (6, 10), (9, 15))
def konus(r, l):
    h = root(l * l - r * r)
    return (f"Konus asosining radiusi {r} sm, yasovchisi {l} sm. Hajmi necha π sm³ ga teng? (π oldidagi sonni yozing)", [Fraction(r * r * h, 3)],
            f"Balandlik: √({l}² − {r}²) = {h} sm\nV = πr²h / 3 = {r * r} · {h} / 3 π = {num(Fraction(r * r * h, 3))}π sm³")


@task("geometriya", 3, (6, 5), (10, 13), (16, 10), (24, 15))
def piramida(a, apo):
    h = root(apo * apo - (a // 2) ** 2)
    return (f"Muntazam to‘rtburchakli piramida asosining tomoni {a} sm, apofemasi {apo} sm. Hajmini toping (sm³).", [Fraction(a * a * h, 3)],
            f"Balandlik: √({apo}² − {a // 2}²) = {h} sm\nV = {a}² · {h} / 3 = {num(Fraction(a * a * h, 3))} sm³")


# ─────────────── Matnli masalalar ───────────────
@task("masala", 1, (300, 70, 80), (360, 50, 70), (450, 85, 65), (210, 40, 44))
def uchrashuv(s, v, w):
    return (f"Oralig‘i {s} km bo‘lgan ikki shahardan bir vaqtda ikki mashina bir-biriga qarab yo‘lga chiqdi. Tezliklari {v} km/soat va {w} km/soat. "
            "Ular necha soatdan keyin uchrashadi?", [Fraction(s, v + w)],
            f"Yaqinlashish tezligi: {v} + {w} = {v + w} km/soat\nVaqt: {s} / {v + w} = {num(Fraction(s, v + w))} soat")


@task("masala", 1, (6, 3), (12, 6), (20, 5), (15, 10))
def birga_ish(a, b):
    t = Fraction(a * b, a + b)
    return (f"Bir usta ishni {a} kunda, ikkinchisi {b} kunda tugatadi. Ikkalasi birga ishlasa, ish necha kunda tugaydi?", [t],
            f"Bir kunda birga 1/{a} + 1/{b} = {Fraction(a + b, a * b)} qismini bajaradi.\nJami {num(t)} kun")


@task("masala", 1, (40, 10, 3), (44, 12, 3), (38, 8, 3), (45, 9, 4))
def yosh(f, s, k):
    t = Fraction(f - k * s, k - 1)
    return (f"Ota {f} yoshda, o‘g‘li {s} yoshda. Necha yildan keyin ota o‘g‘lidan {k} marta katta bo‘ladi?", [t],
            f"{f} + x = {k}({s} + x)\n{f - k * s} = {k - 1}x\nx = {num(t)}")


@task("masala", 1, (15, 45), (35, 84), (12, 30), (8, 26))
def foizdan_son(p, q):
    return (f"Sonning {p} foizi {q} ga teng. Shu sonni toping.", [Fraction(q * 100, p)],
            f"x = {q} · 100 / {p} = {num(Fraction(q * 100, p))}")


@task("masala", 1, (4, 15, 16), (5, 20, 22), (9, 12, 11), (7, 30, 31))
def ortacha(n, m, k):
    return (f"{n} ta sonning o‘rta arifmetigi {m}. Yana bitta son qo‘shilgach, o‘rta arifmetik {k} bo‘ldi. Qo‘shilgan sonni toping.", [(n + 1) * k - n * m],
            f"Avvalgi yig‘indi {n * m}, yangisi {(n + 1) * k}.\nQo‘shilgan son: {(n + 1) * k} − {n * m} = {(n + 1) * k - n * m}")


@task("masala", 2, (60, 3, 5), (48, 2, 3), (72, 4, 6), (90, 5, 9))
def daryo(s, t, u):
    v = (Fraction(s, t) - Fraction(s, u)) / 2
    return (f"Kater {s} km masofani oqim bo‘yicha {t} soatda, oqimga qarshi {u} soatda bosib o‘tdi. Daryo oqimining tezligini toping (km/soat).", [v],
            f"Oqim bo‘yicha {num(Fraction(s, t))} km/soat, qarshi {num(Fraction(s, u))} km/soat.\n"
            f"Oqim tezligi ayirmaning yarmi: ({num(Fraction(s, t))} − {num(Fraction(s, u))}) / 2 = {num(v)} km/soat")


@task("masala", 2, (20, 10), (50, 20), (40, 10), (60, 25))
def narx(p, q):
    r = Fraction((100 + p) * (100 - q), 100) - 100
    return (f"Tovar narxi avval {p}% oshirildi, keyin {q}% tushirildi. Oxirgi narx dastlabkisidan necha foiz yuqori?", [r],
            f"Narx 100 so‘m bo‘lsin. {100 + p} so‘mga chiqdi, keyin {100 + p} · {num(Fraction(100 - q, 100))} = {num(100 + r)} so‘m bo‘ldi.\nFarqi {num(r)}%")


@task("masala", 2, (200, 30, 300, 20), (400, 10, 100, 60), (150, 40, 450, 20), (250, 12, 750, 8))
def aralashma(m, p, n, q):
    r = Fraction(m * p + n * q, m + n)
    return (f"{m} g {p}% li tuz eritmasi {n} g {q}% li eritma bilan aralashtirildi. Hosil bo‘lgan eritmaning konsentratsiyasini toping (%).", [r],
            f"Tuz massasi: {num(Fraction(m * p, 100))} + {num(Fraction(n * q, 100))} = {num(Fraction(m * p + n * q, 100))} g\n"
            f"Konsentratsiya: {num(Fraction(m * p + n * q, 100))} / {m + n} = {num(r)}%")


@task("masala", 2, (200, 15, 10), (300, 20, 12), (400, 25, 20), (150, 30, 18))
def suv_qoshish(m, p, q):
    x = Fraction(m * (p - q), q)
    return (f"{m} g {p}% li tuz eritmasiga necha gramm suv qo‘shilsa, {q}% li eritma hosil bo‘ladi?", [x],
            f"Tuz o‘zgarmaydi: {num(Fraction(m * p, 100))} g\nYangi eritma: {num(Fraction(m * p, 100))} · 100 / {q} = {num(m + x)} g\nSuv: {num(m + x)} − {m} = {num(x)} g")


@task("masala", 2, (4, 7), (2, 7), (5, 7), (6, 7))
def ikki_xonali(a, b):
    return (f"Ikki xonali son raqamlarining yig‘indisi {a + b}. Raqamlari o‘rni almashsa, son {9 * (b - a)} taga ortadi. Dastlabki sonni toping.", [10 * a + b],
            f"Raqamlar a va b bo‘lsin: a + b = {a + b}, 9(b − a) = {9 * (b - a)}, b − a = {b - a}.\nb = {b}, a = {a}. Son: {10 * a + b}")


@task("masala", 2, (12, 2, 15), (10, 3, 11), (20, 2, 20), (8, 4, 10))
def teatr(a, d, n):
    last = a + d * (n - 1)
    return (f"Zalning birinchi qatorida {a} ta o‘rin bor, har keyingi qatorda oldingisidan {d} ta ko‘p. Zalda {n} qator bo‘lsa, jami nechta o‘rin bor?",
            [(a + last) * n // 2], f"Arifmetik progressiya: oxirgi qatorda {a} + {d} · {n - 1} = {last} ta o‘rin.\nJami ({a} + {last}) · {n} / 2 = {(a + last) * n // 2}")


@task("masala", 2, (200, 400, 30), (150, 450, 40), (250, 500, 50), (180, 420, 24))
def poyezd(length, bridge, t):
    v = Fraction(length + bridge, t) * Fraction(18, 5)
    return (f"Uzunligi {length} m bo‘lgan poyezd {bridge} m li ko‘prikdan {t} sekundda to‘liq o‘tdi. Poyezd tezligini toping (km/soat).", [v],
            f"Poyezd {length} + {bridge} = {length + bridge} m yurdi.\n{length + bridge} / {t} = {num(Fraction(length + bridge, t))} m/s, 3,6 ga ko‘paytirsak {num(v)} km/soat")


@task("masala", 2, (4, 12), (6, 12), (10, 15), (12, 20))
def hovuz(a, b):
    t = Fraction(a * b, b - a)
    return (f"Birinchi quvur bo‘sh hovuzni {a} soatda to‘ldiradi, ikkinchisi to‘la hovuzni {b} soatda bo‘shatadi. "
            "Ikkalasi birga ochilsa, bo‘sh hovuz necha soatda to‘ladi?", [t],
            f"Bir soatda 1/{a} − 1/{b} = {Fraction(b - a, a * b)} qismi to‘ladi.\nJami {num(t)} soat")


@task("masala", 2, (10,), (12,), (8,), (14,))
def salomlashish(n):
    k = n * (n - 1) // 2
    return (f"Uchrashuvda har bir kishi qolganlarning hammasi bilan bir martadan qo‘l berib so‘rashdi. Jami {k} marta qo‘l berildi. Uchrashuvda necha kishi bo‘lgan?", [n],
            f"n(n − 1) / 2 = {k}\nn(n − 1) = {2 * k} = {n} · {n - 1}, n = {n}")


@task("masala", 3, (30, 10, 120), (45, 15, 180), (40, 20, 240), (50, 25, 300))
def ikki_mashina(v, d, s):
    h = Fraction(s, v) - Fraction(s, v + d)
    return (f"Ikki mashina {s} km masofaga bir vaqtda yo‘lga chiqdi. Birinchisining tezligi {d} km/soat katta, u manzilga {num(h)} soat oldin yetib bordi. "
            "Ikkinchi mashinaning tezligini toping (km/soat).", [v],
            f"{s}/x − {s}/(x + {d}) = {num(h)}\nx² + {d}x − {num(Fraction(s * d) / h)} = 0\nMusbat ildiz: x = {v}")


@task("masala", 3, (12, 6, 3), (10, 15, 5), (20, 30, 5), (12, 4, 4))
def ish_davomi(a, b, k):
    t = (1 - Fraction(k, a)) / (Fraction(1, a) + Fraction(1, b))
    return (f"Birinchi ishchi ishni {a} kunda, ikkinchisi {b} kunda tugatadi. Birinchisi {k} kun yolg‘iz ishladi, keyin ikkinchisi qo‘shildi. "
            "Qolgan ishni ular birga necha kunda tugatadi?", [t],
            f"Birinchisi {Fraction(k, a)} qismini bajardi, {1 - Fraction(k, a)} qismi qoldi.\nBirga bir kunda {Fraction(1, a) + Fraction(1, b)} qismini bajaradi: {num(t)} kun")


@task("masala", 3, (40, 10, 20, 30), (60, 30, 50, 12), (70, 40, 50, 15), (25, 5, 10, 40))
def qotishma(p, q, r, m):
    x = Fraction(m * (r - q), p - q)
    return (f"Birinchi qotishmada {p}%, ikkinchisida {q}% mis bor. {r}% misli {m} kg qotishma olish uchun birinchisidan necha kg kerak?", [x],
            f"{num(Fraction(p, 100))}x + {num(Fraction(q, 100))}({m} − x) = {num(Fraction(r * m, 100))}\n{num(Fraction(p - q, 100))}x = {num(Fraction(m * (r - q), 100))}\nx = {num(x)} kg")


def _build() -> dict[str, dict]:
    out = {}
    for name, topic, level, params, f in _TASKS:
        for i, p in enumerate(params, 1):
            prompt, right, solution = f(*p)
            out[f"{name}-{i}"] = {"id": f"{name}-{i}", "topic": topic, "level": level, "prompt": prompt,
                                  "right": [Fraction(x) for x in right], "solution": solution}
    return out


BANK = _build()


def answer_text(q: dict) -> str:
    return " va ".join(num(x) for x in q["right"]) if len(q["right"]) < 3 else "; ".join(num(x) for x in q["right"])


_UNIT = re.compile(r"(?<=\d)\s*(?:[a-z‘’ʻ']+(?:/[a-z]+)?|°|%|π)\s*(?:\^?[23²³])?(?![\d])", re.I)


def _numbers(text: str, comma: str) -> list[Fraction] | None:
    """«x₁ = 3, x₂ = −2,5» → sonlar; tushunib bo‘lmasa None. comma — vergul nima: kasr nuqtasi yoki ajratgich."""
    t = re.sub(r"[−–—]", "-", text.lower())
    t = re.sub(r"\b[xy]\s*[\d₁₂₃₄]?\s*=", " ", t)                       # x = , x₁ = , x1 =
    t = re.sub(r"\b(?:va|yoki|javob|x|y)\b|[=:]", " ", t)
    t = re.sub(r"±\s*(\d+)", r"\1 -\1", t)
    t = _UNIT.sub(" ", t)
    t = re.sub(r"-\s+(?=\d)", "-", t)
    t = re.sub(r"\s*/\s*", "/", t)
    parts = t.replace(",", comma).replace(";", " ").split()
    parts = [p.strip(".") for p in parts if p.strip(".")]
    if not parts or not all(re.fullmatch(r"-?\d{1,9}(?:\.\d{1,9})?(?:/\d{1,9})?", p) for p in parts):
        return None
    try:
        return sorted(Fraction(a) / Fraction(b or 1) for a, _, b in (p.partition("/") for p in parts))
    except ZeroDivisionError:
        return None


def check(q: dict, answer: str) -> bool | None:
    """True/False; None — yozuvda son yo‘q yoki o‘qib bo‘lmadi (xato hisoblanmaydi)."""
    ways = [w for w in (_numbers(answer, "."), _numbers(answer, " ")) if w is not None]
    return any(w == sorted(q["right"]) for w in ways) if ways else None


def pick(topic: str, level: int, solved: set[str], skip: str = "") -> dict | None:
    """Shu mavzu va darajadagi yechilmagan masala; tugasa keyingi, so‘ng oldingi daraja. Hammasi yechilgan bo‘lsa None."""
    left = [q for q in BANK.values() if q["topic"] == topic and q["id"] not in solved]
    for lv in sorted(LEVELS, key=lambda x: (x < level, abs(x - level))):
        here = [q for q in left if q["level"] == lv]
        if here:
            return random.choice([q for q in here if q["id"] != skip] or here)
    return None


def public(q: dict) -> dict:
    return {**{k: q[k] for k in ("id", "topic", "level", "prompt")}, "level_name": LEVELS[q["level"]], "answers": len(q["right"])}
