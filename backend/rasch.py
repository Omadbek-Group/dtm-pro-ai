"""
Rasch (1PL) modeli — Milliy sertifikat uslubidagi baholash imitatsiyasi.

Bosqichlar:
  1. JMLE (Joint Maximum Likelihood) bilan savollar qiyinligi (b) va o‘quvchilar qobiliyati (θ) birga baholanadi.
     Har o‘quvchiga turli savollar tushgan bo‘lsa ham ishlaydi (siyrak matritsa).
  2. Standart ball:  T = 50 + 10·Z,  Z = (θ − o‘rtacha θ) / σθ   (ishtirokchilar soni yetarli bo‘lsa).
     Ishtirokchilar kam bo‘lsa:  T = 50 + 10·θ  (θ savollar o‘rtacha qiyinligiga nisbatan, logit).
  3. Ball 75 ballik shkalada:  min(75, max(0, T)).
  4. Daraja: A+ ≥ 70, A ≥ 65, B+ ≥ 60, B ≥ 55, C+ ≥ 50, C ≥ 46, aks holda «Sertifikatsiz».

Bu rasmiy BMBA hisob-kitobi emas — o‘quvchini haqiqiy imtihon tizimiga tayyorlash uchun imitatsiya.
"""
from __future__ import annotations

import math

MIN_COHORT = 10          # Z-ball uchun kerakli minimal ishtirokchi
GRADES = ((70, "A+"), (65, "A"), (60, "B+"), (55, "B"), (50, "C+"), (46, "C"))
EXTREME = 0.3            # hammasi to‘g‘ri / hammasi xato holatlar uchun tuzatish


def _p(theta: float, b: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, theta - b))))


def estimate_theta(items: list[tuple[float, int]]) -> float | None:
    """Ma’lum qiyinliklar bo‘yicha bitta o‘quvchi θ sini MLE bilan baholaydi."""
    n = len(items)
    if not n:
        return None
    s = sum(y for _, y in items)
    target = min(max(s, EXTREME), n - EXTREME)
    theta = 0.0
    for _ in range(100):
        ps = [_p(theta, b) for b, _ in items]
        grad = target - sum(ps)
        info = sum(p * (1 - p) for p in ps)
        step = max(-1.0, min(1.0, grad / max(info, 1e-6)))
        theta = max(-6.0, min(6.0, theta + step))
        if abs(step) < 1e-6:
            break
    return theta


def calibrate(responses: dict, iterations: int = 300) -> tuple[dict, dict]:
    """
    responses: {shaxs_id: {savol_id: 0|1}}
    Qaytaradi: (thetas {shaxs_id: θ}, difficulties {savol_id: b}); savollar o‘rtacha qiyinligi 0 ga tenglanadi.
    """
    items = sorted({i for r in responses.values() for i in r})
    if not items:
        return {}, {}
    by_item: dict = {i: [] for i in items}
    for p, r in responses.items():
        for i, y in r.items():
            by_item[i].append((p, int(y)))
    b = {}
    for i, rows in by_item.items():
        n, s = len(rows), sum(y for _, y in rows)
        s = min(max(s, EXTREME), n - EXTREME)
        b[i] = math.log((n - s) / s)
    th = {p: 0.0 for p in responses}
    for _ in range(iterations):
        for p, r in responses.items():
            th[p] = estimate_theta([(b[i], y) for i, y in r.items()])
        max_step = 0.0
        for i, rows in by_item.items():
            n, s = len(rows), sum(y for _, y in rows)
            target = min(max(s, EXTREME), n - EXTREME)
            ps = [_p(th[p], b[i]) for p, _ in rows]
            step = (sum(ps) - target) / max(sum(q * (1 - q) for q in ps), 1e-6)
            step = max(-1.0, min(1.0, step))
            b[i] += step
            max_step = max(max_step, abs(step))
        mean = sum(b.values()) / len(b)
        for i in b:
            b[i] -= mean
        if max_step < 1e-4:
            break
    for p, r in responses.items():
        th[p] = estimate_theta([(b[i], y) for i, y in r.items()])
    return th, b


def t_scores(thetas: dict) -> tuple[dict, str]:
    vals = [v for v in thetas.values() if v is not None]
    n = len(vals)
    if n >= MIN_COHORT:
        m = sum(vals) / n
        sd = math.sqrt(sum((v - m) ** 2 for v in vals) / (n - 1)) or 1.0
        return {k: 50 + 10 * (v - m) / sd for k, v in thetas.items()}, "cohort"
    return {k: 50 + 10 * v for k, v in thetas.items()}, "logit"


def ball75(t: float) -> float:
    return round(max(0.0, min(75.0, t)), 1)


def grade(ball: float) -> str:
    for limit, g in GRADES:
        if ball >= limit:
            return g
    return "Sertifikatsiz"
