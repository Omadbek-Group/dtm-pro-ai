"""Gemini API sarfi: bugun nechta so‘rov ketdi va necha foiz qoldi.

Google qolgan kvotani API orqali bermaydi. Gapir serveri so‘rovlarni o‘zi sanaydi (usage.js), bu yerda esa hisob
bazada saqlanadi: Gapir qayta ishga tushsa ham kunlik son yo‘qolmaydi. Kunlik chegarani Google 429 javobida aytadi
yoki dasturchi uni AI Studio sahifasidan kiritadi.
"""
import json

import speaking

KEY = "ai_usage"
# Tekin tarifda Google 429 javobida aytgan kunlik sonlar (2026-yil dekabr). Yangisi kelsa yoki qo‘lda yozilsa, almashadi.
VOICE = "gemini-3.8-flash-tts"
KNOWN = {"gemini-flash-latest": 20, VOICE: 10}
LABELS = {
    "gemini-4-live": "Ovozli ustoz (jonli suhbat)",
    "gemini-live-1": "Ovozli ustoz (yangi model)",
    "gemini-flash-latest": "Dars yaratish va imtihon baholash",
    "gemini-3.1-flash-lite": "Darsdagi savollarga javob",
    "gemini-3.8-flash-tts": "Savollarni ovozda o‘qish",
    "gemini-3.8-flash-lite-tts": "Savollarni ovozda o‘qish (zaxira)",
}


def load(c) -> dict:
    row = c.execute("SELECT value FROM meta WHERE key=?", (KEY,)).fetchone()
    data = json.loads(row["value"]) if row else {"day": "", "boots": {}, "limits": {}, "live": None}
    return {**data, "limits": {**KNOWN, **data["limits"]}}


def save(c, data: dict) -> None:
    c.execute("INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
              (KEY, json.dumps(data)))


def fetch() -> dict:
    return json.loads(speaking.api("/api/usage", {}, timeout=8))


def merge(old: dict, snap: dict) -> dict:
    """Bir kun ichida Gapir har qayta ishga tushganda (boot) sanoq noldan boshlanadi: bootlar yig‘indisi — kunlik son."""
    boots = old["boots"] if old["day"] == snap["day"] else {}
    learned = {m: v["limit"] for m, v in snap["models"].items() if v["limit"]}
    return {"day": snap["day"], "boots": {**boots, snap["boot"]: snap["models"]},
            "limits": {**old["limits"], **learned}, "live": snap["live"]}


def report(data: dict) -> dict:
    names = {m for models in data["boots"].values() for m in models} | set(data["limits"])
    rows = []
    for m in names:
        seen = [models[m] for models in data["boots"].values() if m in models]
        used, limit = sum(x["requests"] for x in seen), data["limits"].get(m)
        full = any(x["full"] for x in seen)
        left = 0 if full else max(0, round(100 - used / limit * 100)) if limit else None
        rows.append({"model": m, "name": LABELS.get(m, m), "used": used, "limit": limit, "left": left,
                     "tokens": sum(x["tokens"] for x in seen), "errors": sum(x["errors"] for x in seen)})
    live = data["live"]
    minute = live and {"talks": live["talks"], "refused_at": live["refusedAt"],
                       "left": max(0, round(100 - live["minuteTokens"] / live["minuteLimit"] * 100))}
    return {"rows": sorted(rows, key=lambda r: (r["left"] is None, r["left"] or 0, -r["used"])), "live": minute}
