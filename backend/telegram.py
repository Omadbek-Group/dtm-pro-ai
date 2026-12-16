"""Telegram bot: majburiy obunani tekshirish.

TELEGRAM_BOT_TOKEN o‘rnatilsa — obuna haqiqatan tekshiriladi (bot kanalda admin bo‘lishi kerak).
O‘rnatilmasa — o‘quvchi «Obuna bo‘ldim» tugmasi bilan o‘zi tasdiqlaydi (tekshirilmaydi).
"""
import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from typing import Optional

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
_me: dict = {}


class TgError(Exception):
    pass


def enabled() -> bool:
    return bool(TOKEN)


def api(method: str, **params) -> dict:
    """Telegram Bot API chaqiruvi (testlarda almashtiriladi)."""
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{method}",
        data=json.dumps(params).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            data = json.loads(e.read().decode())
        except Exception:
            raise TgError(f"Telegram xatosi ({e.code})")
    except Exception as e:  # tarmoq
        raise TgError(f"Telegram bilan aloqa yo‘q: {e.__class__.__name__}")
    if not data.get("ok"):
        raise TgError(data.get("description") or "Telegram xatosi")
    return data["result"]


def bot() -> dict:
    if not _me and enabled():
        _me.update(api("getMe"))
    return _me


def webhook_secret() -> str:
    return hashlib.sha256(("dtm-webhook:" + TOKEN).encode()).hexdigest()[:48]


def normalize_channel(text: str) -> str:
    """'@kanal', 'kanal', 't.me/kanal', 'https://t.me/kanal' → '@kanal'. Bo‘sh — ''."""
    t = (text or "").strip()
    if not t:
        return ""
    t = re.sub(r"^(https?://)?(www\.)?(t|telegram)\.me/", "", t, flags=re.I).strip("/")
    if t.startswith("+") or t.lower().startswith("joinchat"):
        raise ValueError("Yopiq kanal havolasi tekshirib bo‘lmaydi — kanalni ochiq (public) qilib, @username kiriting")
    t = t.lstrip("@").split("?")[0].split("/")[0]
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{3,31}", t):
        raise ValueError("Kanal nomi noto‘g‘ri. Masalan: @saminov_school yoki https://t.me/saminov_school")
    return "@" + t


def link(channel: str) -> str:
    return "https://t.me/" + channel.lstrip("@")


def is_member(channel: str, tg_id: int) -> bool:
    m = api("getChatMember", chat_id=channel, user_id=tg_id)
    st = m.get("status")
    return st in ("creator", "administrator", "member") or (st == "restricted" and m.get("is_member"))


def channel_status(channel: str) -> dict:
    """Admin uchun: bot kanalni ko‘ra oladimi va u yerda adminmi."""
    if not channel:
        return {"ok": False, "message": ""}
    if not enabled():
        return {"ok": None, "message": "Bot ulanmagan — o‘quvchilar «Obuna bo‘ldim» tugmasi bilan tasdiqlaydi"}
    try:
        chat = api("getChat", chat_id=channel)
        me = api("getChatMember", chat_id=channel, user_id=bot()["id"])
    except TgError as e:
        return {"ok": False, "message": f"Bot kanalni ko‘ra olmadi: {e}. Botni kanalga admin qilib qo‘shing."}
    if me.get("status") != "administrator":
        return {"ok": False, "message": f"Bot @{bot().get('username')} kanalda admin emas — admin qilib qo‘shing."}
    return {"ok": True, "message": f"Tayyor: «{chat.get('title', channel)}» — obuna avtomatik tekshiriladi", "title": chat.get("title")}


def set_webhook(public_url: str) -> Optional[str]:
    if not enabled() or not public_url:
        return None
    api("setWebhook", url=public_url.rstrip("/") + "/api/telegram/webhook", secret_token=webhook_secret(),
        allowed_updates=["message"])
    return public_url


def send(chat_id: int, text: str) -> None:
    try:
        api("sendMessage", chat_id=chat_id, text=text)
    except TgError:
        pass
