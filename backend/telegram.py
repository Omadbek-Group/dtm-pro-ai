"""Telegram bot: majburiy obunani tekshirish.

TELEGRAM_BOT_TOKEN o‘rnatilsa — obuna haqiqatan tekshiriladi (bot kanalda admin bo‘lishi kerak).
O‘rnatilmasa — o‘quvchi «Obuna bo‘ldim» tugmasi bilan o‘zi tasdiqlaydi (tekshirilmaydi).
"""
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional

import alifbo

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
_me: dict = {}


class TgError(Exception):
    pass


def enabled() -> bool:
    return bool(TOKEN)


def api(method: str, _file: Optional[bytes] = None, _asis: bool = False, _name: str = "photo.jpg", **params) -> dict:
    """Telegram Bot API chaqiruvi (testlarda almashtiriladi). _file — «attach://file» deb ko‘rsatilgan fayl, _name — uning nomi."""
    if method != "sendPoll" and not _asis:                    # quiz savoli chet tilida bo‘lishi mumkin, uni botquiz.poll o‘zi o‘giradi
        params = alifbo.shown(params)
    data, kind = json.dumps(params).encode(), "application/json"
    if _file is not None:
        mark = secrets.token_hex(16)
        fields = "".join(f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{json.dumps(v)}\r\n' for k, v in params.items())
        head = f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="{_name}"\r\nContent-Type: {mimetypes.guess_type(_name)[0] or "application/octet-stream"}\r\n\r\n'
        data, kind = (fields + head).encode() + _file + f"\r\n--{mark}--\r\n".encode(), f"multipart/form-data; boundary={mark}"
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}", data=data, headers={"Content-Type": kind})
    try:
        with urllib.request.urlopen(req, timeout=8 if _file is None else 30) as r:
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


MAX_CHANNELS = 10


def channels(text: str) -> list[str]:
    """Bitta maydonda bir nechta kanal: «@bir, t.me/ikki» → ['@bir', '@ikki']. Takrori va bo‘shi tushib qoladi."""
    out = {ch.lower(): ch for ch in reversed([normalize_channel(t) for t in re.split(r"[\s,;]+", text or "") if t])}
    if len(out) > MAX_CHANNELS:
        raise ValueError(f"Ko‘pi bilan {MAX_CHANNELS} ta kanal ulanadi")
    return list(out.values())[::-1]


def link(channel: str) -> str:
    return "https://t.me/" + channel.lstrip("@")


def add_to_channel(username: str, right: str = "invite_users") -> str:
    """Bosilganda Telegram odamning kanallarini ko‘rsatadi va botni admin qilib qo‘shadi (admin= kanal uchun majburiy). Post chiqarishga post_messages kerak."""
    return f"{link(username)}?startchannel&admin={right}"


def add_to_group(username: str, start: str = "quiz") -> str:
    """Bosilganda Telegram guruhni tanlatadi, botni qo‘shadi va u yerda «/start quiz» yuboradi."""
    return f"{link(username)}?startgroup={start}"


def share(url: str, text: str) -> str:
    """Bosilganda Telegram kimga yuborishni so‘raydi."""
    return "https://t.me/share/url?" + urllib.parse.urlencode({"url": url, "text": text}, quote_via=urllib.parse.quote)


def is_member(channel: str, tg_id: int) -> bool:
    m = api("getChatMember", chat_id=channel, user_id=tg_id)
    st = m.get("status")
    return st in ("creator", "administrator", "member") or (st == "restricted" and m.get("is_member"))


def copy(tg_id: int, chat: int, message_id: int) -> str:
    """Xabarning nusxasi (matn, rasm, video, fayl). Qaytaradi: '' — yetdi, aks holda sababi."""
    for last in (False, True):
        try:
            api("copyMessage", chat_id=tg_id, from_chat_id=chat, message_id=message_id)
            return ""
        except TgError as e:
            wait = re.search(r"retry after (\d+)", str(e))
            if last or not wait:
                return str(e)
            time.sleep(int(wait[1]) + 1)      # Telegram «sekinroq yuboring» dedi
    return ""


def is_gone(tg_id: int) -> bool:
    """Odam botni bloklaganmi. Xabar yuborilmaydi: «yozmoqda» belgisi so‘raladi, bloklagan bo‘lsa Telegram rad etadi."""
    try:
        api("sendChatAction", chat_id=tg_id, action="typing")
        return False
    except TgError as e:
        return blocked(str(e))


def blocked(error: str) -> bool:
    return any(w in error for w in ("blocked by the user", "user is deactivated"))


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


ABOUT = """DTM PRO AI: fanni tanlang, hamma narsa shu fanga moslashadi.

🎙 Ovozli ustozlar: Qattiqqo‘l, Hazilkash, Tezkor va boshqalar. Mikrofonda savol beradi, xatoni darrov tuzatadi
👨‍🏫 AI ustoz: istalgan mavzuni doskada yozib, ovoz bilan tushuntiradi
📝 Imtihonlar: sertifikat, DTM va xato qilgan mavzularingiz"""


def download(file_id: str) -> bytes:
    """Botga yuborilgan fayl (Telegram 20 MB gacha beradi)."""
    path = api("getFile", file_id=file_id)["file_path"]
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/file/bot{TOKEN}/{path}", timeout=30) as r:
            return r.read()
    except Exception as e:  # tarmoq; manzilda token bor, xabarga chiqmasin
        raise TgError(f"Faylni olib bo‘lmadi: {e.__class__.__name__}")


BOT_ADMIN = "Teacher_texno"      # bot admini: statistika, yangi obunachi xabari, /hammaga. Birinchi yozganda raqami (tg_id) eslab qolinadi
COMMANDS = {
    "start": "Ustozlar, testlar va natijalar",
    "imtihon": "DTM, sertifikat, IELTS, SAT, olimpiada va boshqa to‘liq imtihonlar",
    "natijalar": "Natijalaringiz va xatolar tahlili",
    "xatolarim": "Xato qilgan savollaringizni qayta ishlash",
    "profil": "Fan, o‘quv markazi va ustozni tanlash",
    "hamyon": "Hamyon qoldig‘i va to‘ldirish",
    "yozma": "Yozma ishlar: baho va izoh",
    "yangiliklar": "Imtihon va qabul yangiliklari",
    "sanalar": "DTM va sertifikat sanalari: necha kun qoldi",
    "quiz": "Fan bo‘yicha 10 savollik quiz",
    "yarat": "O‘z quizingizni yaratish: Word, PDF, rasm yoki matndan",
    "quizlarim": "Yaratgan quizlaringiz va natijalari",
    "chatlarim": "Kanal va guruhingizni ulash, quizni o‘sha yerga chiqarish",
    "haqida": "DTM PRO AI: imkoniyatlari, narxi, sayti va kanali",
    "dasturlash": "Dasturlash tillari: Python, JavaScript, C++ va boshqalar",
    "kod": "Ustoz bergan test kodi bilan test boshlash",
    "prava": "Haydovchilik guvohnomasi testiga tayyorlov",
    "himoya": "Guruhni reklamadan himoya qilish, odam qo‘shish sharti",
    "faollik": "Guruhda kunlik savol, quiz, bellashuv va reyting",
    "maktab": "Prezident va al-Xorazmiy maktabiga tayyorlov",
    "reyting": "Guruhdagi o‘rningiz",
    "ustozim": "Ustozingiz va guruhingiz",
    "statistika": "Saytda va botda nechta odam bor",
    "ota": "Ota-onani hisobotga ulash",
    "farzandim": "Ota-ona uchun: farzandim natijalari",
    "ustoz": "O‘qituvchi bo‘lib kirish, guruh ochish",
    "daromad": "Ustozga: pullik testlardan tushgan pul",
    "oquvchilar": "Ustozga: o‘quvchilar va ularning natijasi",
    "mock": "Mock imtihonlar: yozilish, ustozga yaratish",
    "kanal": "Ustoz va adminga: majburiy obuna kanallari, istagancha",
    "eslatma": "Eslatmalarni yoqish",
    "taklif": "Taklif yozish (xato topsangiz: /xato)",
    "help": "Bot nimalarni qila oladi",
}


def set_webhook(public_url: str) -> Optional[str]:
    if not enabled() or not public_url:
        return None
    api("setWebhook", url=public_url.rstrip("/") + "/api/telegram/webhook", secret_token=webhook_secret(),
        allowed_updates=["message", "edited_message", "callback_query", "my_chat_member", "poll", "poll_answer", "message_reaction_count", "chat_member"])
    if public_url.startswith("https://"):
        api("setChatMenuButton", menu_button={"type": "web_app", "text": "Ilova", "web_app": {"url": public_url.rstrip("/") + "/"}})
    api("setMyCommands", scope={"type": "all_group_chats"}, commands=[{"command": "quiz", "description": "Guruhda quiz boshlash"},
                                                                      {"command": "kod", "description": "Test kodi bilan test boshlash"},
                                                                      {"command": "stop", "description": "Quizni to‘xtatish"},
                                                                      {"command": "savol", "description": "AI ustozga savol berish"},
                                                                      {"command": "reyting", "description": "Guruhning eng faollari"},
                                                                      {"command": "qoidalar", "description": "Guruh qoidalari"},
                                                                      {"command": "faollik", "description": "Kunlik savol, quiz va bellashuv (admin uchun)"},
                                                                      {"command": "himoya", "description": "Reklama va havolalardan himoya (admin uchun)"}])
    api("setMyCommands", commands=[{"command": k, "description": v} for k, v in COMMANDS.items()])
    api("setMyDescription", description=ABOUT)
    api("setMyShortDescription", short_description="DTM test va har bir fandan ovozli AI ustozlar")
    return public_url


PHOTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot_rasm.jpg")


def set_photo(done: str) -> str:
    """Botning profil rasmi. done — oxirgi qo‘yilgan rasm xeshi; rasm o‘zgarmagan bo‘lsa qayta yuklanmaydi. Yangi xeshni qaytaradi."""
    with open(PHOTO, "rb") as f:
        img = f.read()
    sha = hashlib.sha1(img).hexdigest()
    if sha != done:
        api("setMyProfilePhoto", _file=img, photo={"type": "static", "photo": "attach://file"})
    return sha


INIT_DATA_SECONDS = 24 * 3600


def verify_init_data(init_data: str) -> Optional[dict]:
    """Mini App initData imzosini tekshiradi; to‘g‘ri bo‘lsa Telegram foydalanuvchisini, aks holda None qaytaradi."""
    try:
        d = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True, strict_parsing=True))
        given = d.pop("hash")
        check = "\n".join(f"{k}={d[k]}" for k in sorted(d))
        key = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
        good = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(good.encode(), given.encode()) or time.time() - int(d["auth_date"]) > INIT_DATA_SECONDS:
            return None
        user = json.loads(d["user"])
        return user if isinstance(user["id"], int) and not user.get("is_bot") else None
    except (KeyError, ValueError, TypeError):
        return None


def app_buttons(public_url: str, buttons) -> Optional[dict]:
    """Bot xabari ostidagi tugmalar: ilova Telegram ichida ochiladi (faqat https manzilda ishlaydi)."""
    if not public_url.startswith("https://"):
        return None
    return {"inline_keyboard": [[{"text": text, "web_app": {"url": f"{public_url}/?{query}"}}] for text, query in buttons]}


def app_menu(public_url: str, source: str = "") -> Optional[dict]:
    """Botning asosiy tugmalari, qolgani more_menu da va /help buyruqlarida. Ilovada faqat ovozli va doskali dars ochiladi."""
    src = f"&src={source}" if source else ""
    kb = app_buttons(public_url, (("👨‍🏫 AI ustoz", "page=speaking" + src),))
    if kb:
        kb["inline_keyboard"] = [[*kb["inline_keyboard"][0], {"text": "📝 Imtihon", "callback_data": "/im"}],
                                 [{"text": "📂 Natijalarim", "callback_data": "/natijalar"}, {"text": "👤 Profilim", "callback_data": "/profil"}],
                                 [{"text": "☰ Boshqa bo‘limlar", "callback_data": "/yana"}]]
    return kb


def more_menu() -> dict:
    return {"inline_keyboard": [[{"text": text, "callback_data": data} for text, data in row] for row in (
        (("🧩 Quiz", "/quiz"), ("➕ Quiz yaratish", "/yarat")),
        (("🔁 Xatolarim", "/xatolarim"), ("🔑 Test kodi", "/kod")),
        (("📅 Sanalar", "/sanalar"), ("📰 Yangiliklar", "/yangiliklar")),
        (("💰 Hamyon", "/hamyon"), ("🛡 Guruh himoyasi", "/himoya")),
        (("⚡️ Guruh faolligi", "/faollik"), ("🏆 Reyting", "/reyting")),
        (("📡 Kanal va guruhlarim", "/chatlarim"), ("ℹ️ DTM PRO AI haqida", "/haqida")),
        (("👪 Ota-onam uchun", "/ota"), ("👨‍🏫 O‘qituvchiman", "/ustoz")),
        (("⬅️ Orqaga", "/menyu"),))]}


def ask_subscribe(chat_id: int, channels: list[str], start: str, reply_to: Optional[int] = None) -> Optional[int]:
    """start — asl «/start …» yoki «/quiz …» matni: tekshiruv tugmasida saqlanadi, bellashuv yoki ulash havolasi yo‘qolmaydi.
    Tugmaga sig‘magan matn (oddiy savol) reply_to orqali topiladi. Yuborilgan xabar raqamini qaytaradi."""
    data = start if start.startswith("/") and len(start.encode()) <= 64 else "/start"      # Telegram chegarasi: 64 bayt
    markup = {"inline_keyboard": [*([{"text": f"📢 {ch}", "url": link(ch)}] for ch in channels), [{"text": "✅ Obuna bo‘ldim", "callback_data": data}]]}
    try:
        return api("sendMessage", chat_id=chat_id, reply_markup=markup,
                   text="Botdagi testlar bepul. Avval kanalga obuna bo‘ling, so‘ng «Obuna bo‘ldim» tugmasini bosing. Shunda bot ishni davom ettiradi 👇",
                   **({"reply_parameters": {"message_id": reply_to, "allow_sending_without_reply": True}} if reply_to and data != start else {})).get("message_id")
    except TgError:
        return None


def is_ask_subscribe(cb: Optional[dict]) -> bool:
    """Bosilgan tugma obuna so‘rovinikimi. «Obuna b…» eski va yangi alifboda bir xil."""
    return bool(cb) and ("«Obuna b" in ((cb.get("message") or {}).get("text") or "") or (cb.get("data") or "").startswith("/start"))


def delete(chat_id: int, message_id: int) -> bool:
    try:
        api("deleteMessage", chat_id=chat_id, message_id=message_id)
        return True
    except TgError as e:       # 48 soatdan eski xabarni Telegram o‘chirtirmaydi
        print("Bot xabari o‘chmadi:", e)
        return False


def send_file(chat_id: int, url: str) -> None:
    """Telegram faylni havoladan o‘zi oladi: rasm va PDF. Boshqa fayl yoki xato bo‘lsa havola yuboriladi."""
    end = url.split("?")[0]
    kind = "photo" if end.endswith((".png", ".jpg", ".gif", ".webp")) else "audio" if end.endswith(".mp3") else "document"
    try:
        api("send" + kind.capitalize(), chat_id=chat_id, **{kind: url})
    except TgError:
        send(chat_id, url)


def send(chat_id: int, text: str, markup: Optional[dict] = None, asis: bool = False, reply_to: Optional[int] = None) -> None:
    """asis — odam yozgan matn: yangi alifboga o‘girilmaydi (ichida inglizcha so‘z bo‘lishi mumkin)."""
    try:
        api("sendMessage", chat_id=chat_id, text=text, **({"reply_markup": markup} if markup else {}), **({"_asis": True} if asis else {}),
            **({"reply_parameters": {"message_id": reply_to, "allow_sending_without_reply": True}} if reply_to else {}))
    except TgError:
        pass
