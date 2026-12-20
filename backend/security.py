"""Xavfsizlik yordamchilari: token xeshi, imzolangan media havolalari, urinishlar cheklovi, parol siyosati.

main.py dan ajratilgan — bosqichma-bosqich refaktor uchun birinchi modul.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import threading
import time
from collections import deque
from typing import Optional

# ───────────────────────── Sessiya tokenlari ─────────────────────────
# Bazada token o‘zi emas, faqat SHA-256 xeshi saqlanadi: baza nusxasi tarqalsa ham sessiyalarni o‘g‘irlab bo‘lmaydi.
TOKEN_PREFIX = "h1$"


def token_hash(token: str) -> str:
    return TOKEN_PREFIX + hashlib.sha256(token.encode()).hexdigest()


def new_token() -> str:
    return secrets.token_urlsafe(32)


# ───────────────────────── Imzolangan media havolalari ─────────────────────────
def sign(secret: str, name: str, exp: int) -> str:
    return hmac.new(secret.encode(), f"{name}:{exp}".encode(), hashlib.sha256).hexdigest()[:32]


def signed_query(secret: str, name: str, ttl: int = 3600, now: Optional[float] = None) -> str:
    exp = int((now or time.time()) + ttl)
    return f"exp={exp}&sig={sign(secret, name, exp)}"


def check_signature(secret: str, name: str, exp: Optional[int], sig: Optional[str], now: Optional[float] = None) -> bool:
    if not exp or not sig or exp < (now or time.time()):
        return False
    return hmac.compare_digest(sign(secret, name, int(exp)), sig)


# ───────────────────────── Urinishlar cheklovi (rate limit) ─────────────────────────
class RateLimiter:
    """Xotirada ishlaydigan oddiy cheklovchi: kalit bo‘yicha `window` soniyada `limit` tagacha hodisa.
    Bitta server jarayoni uchun yetarli (Railway’da bitta konteyner)."""

    def __init__(self, limit: int, window: int):
        self.limit, self.window = limit, window
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()

    def _prune(self, q: deque, t: float) -> None:
        while q and q[0] <= t - self.window:
            q.popleft()

    def blocked(self, key: str) -> int:
        """0 — ruxsat; aks holda necha soniyadan keyin urinish mumkin."""
        t = time.time()
        with self._lock:
            q = self._hits.get(key)
            if not q:
                return 0
            self._prune(q, t)
            if len(q) < self.limit:
                return 0
            return max(1, int(q[0] + self.window - t))

    def hit(self, key: str) -> None:
        t = time.time()
        with self._lock:
            q = self._hits.setdefault(key, deque())
            self._prune(q, t)
            q.append(t)
            if len(self._hits) > 50_000:          # xotira to‘lib ketmasin
                for k in list(self._hits)[:10_000]:
                    self._hits.pop(k, None)

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._hits.clear()


# ───────────────────────── Parol siyosati ─────────────────────────
COMMON = {"12345678", "123456789", "1234567890", "password", "parol123", "qwerty123", "11111111", "00000000",
          "student123", "teacher123", "abcd1234", "password1", "iloveyou"}


def password_problem(pw: str, username: str = "") -> Optional[str]:
    """Yangi parol uchun talab: kamida 8 belgi, harf va raqam, keng tarqalgan yoki loginga teng emas."""
    if len(pw) < 8:
        return "Parol kamida 8 ta belgidan iborat bo‘lsin"
    if not re.search(r"[A-Za-zА-Яа-яЁёЎўҚқҒғҲҳ]", pw) or not re.search(r"\d", pw):
        return "Parolda kamida bitta harf va bitta raqam bo‘lsin"
    if pw.lower() in COMMON or (username and pw.lower() == username.lower()):
        return "Bu parol juda oson — boshqasini tanlang"
    return None
