"""Bot asosiy kanalni o‘zi yuritadi: ertalab kun savoli, kechqurun yangilanish, imtihon sanalari, yangiliklar yoki sayt haqida post.

Post vaqti `sent` jadvalida band qilinadi, shuning uchun server qayta yursa ham takrorlanmaydi. Holat (yoqilgani, aytilgan
yangilanishlar, obunachilar soni) meta jadvalida turadi.
"""
import json
import random
from datetime import datetime, timedelta

import botquiz
import exams
import sanalar
import telegram
import yangilik

KEY = "kanal"
MORNING, EVENING = range(9, 13), range(18, 22)      # server shu payt qisqa o‘chsa ham post keyinroq chiqadi
SITE, BOT = "🌐 Saytni ochish", "🤖 Botni ochish"
WEEK = ("sana", "sayt", "yangilik", "sayt", "sana", "sayt", "yangilik")      # dushanbadan boshlab, yangilanish bo‘lmagan kunlar

# Saytga yangi narsa qo‘shilganda shu ro‘yxat OXIRIGA qator qo‘shing: bot uni kanalda bir marta e’lon qiladi, kuniga bittadan.
YANGILANISH = [
    ("tillar", "Turk va arab tili qo‘shildi: DTM savollari, tayyor darslar, talaffuz mashqi va Multilevel imtihoni."),
    ("topik", "Koreys tilida TOPIK I va II imtihoni: tinglash, o‘qish va yozish. Natijada 1–6-bosqichdan qaysi biriga chiqqaningizni ko‘rasiz."),
    ("nemis", "Nemis tilida yana 80 ta savol va 4 ta dars: artikl, oila, hozirgi zamon va kafeda suhbat."),
    ("fan-sertifikat", "Rus tili, geografiya va huquqshunoslikdan fan sertifikati imtihoni: 45 topshiriq."),
    ("dasturlash", "Dasturlash tillari: Python, JavaScript, C++ va boshqa tillar bo‘yicha savollar. Botda: /dasturlash"),
    ("ustoz-test", "Ustozlar uchun: test faylini yoki rasmini yuklang, sayt savollarni o‘zi o‘qiydi, javobi yo‘q bo‘lsa taklif qiladi. "
                   "Siz tasdiqlaysiz, o‘quvchilar esa botda kod bilan ishlaydi."),
    ("imtihon-korinishi", "Til imtihonlari yangi ko‘rinishda: Listening, Reading, Writing va Speaking endi har biri o‘z rangida va o‘z oynasida."),
    ("bot-kirish", "Saytga parolsiz kirish: Telegram nomingizni yozing, botda saytdagi raqamni bosing, tamom."),
    ("prava", "Prava imtihoniga tayyorlov: yo‘l belgilari, tezlik, chorrahalar va boshqa mavzular, 20 savollik sinov imtihoni. Botda: /prava"),
    ("varaqa", "Ustozlar uchun: javob varaqasini chop eting, o‘quvchilar doirachalarni bo‘yasin, suratini botga yoki saytga tashlang. Natija bir necha soniyada chiqadi."),
]
# Sayt va bot haqida navbatma-navbat chiqadigan postlar
SAYT = [
    "📝 DTM testini haqiqiysidek ishlab ko‘ring: 90 savol, 180 daqiqa, 189 ball. Oxirida balingiz va qaysi mavzu oqsayotgani chiqadi.",
    "👨‍🏫 Tushunmagan mavzuingiz bormi? AI ustoz uni doskada yozib, ovoz bilan tushuntiradi. Istalgan joyda to‘xtatib savol berasiz.",
    "🧩 10 ta savol, 10 daqiqa. Botda /quiz deb yozing, fanni tanlang va javobni darhol biling. Guruhda do‘stlar bilan ham o‘ynasa bo‘ladi.",
    "🎧 Til imtihonlari: IELTS, Multilevel, Goethe, HSK va TOPIK uslubida. Tinglash, o‘qish, yozish. Natija taxminiy, rasmiy sertifikat emas.",
    "👩‍🏫 Ustozmisiz? Guruh oching, test tuzing, kodini o‘quvchilarga yuboring. Kim nechta topganini bot o‘zi sanaydi. Botda: /ustoz",
    "🔁 Xato qilgan savollaringiz yo‘qolmaydi: ularni qayta ishlab, bilmagan mavzularingizni yopasiz.",
    "🎙 Talaffuz mashqi: gapni tinglang, takrorlang, qaysi so‘z tushunarsiz chiqqanini ko‘ring.",
]


def load(c) -> dict:
    r = c.execute("SELECT value FROM meta WHERE key=?", (KEY,)).fetchone()
    return {"on": True, "done": [], "asked": [], "turn": 0, "news": 0, "subs": [], "error": "", "last": "", **(json.loads(r["value"]) if r else {})}


def save(c, st: dict) -> None:
    c.execute("INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (KEY, json.dumps(st, ensure_ascii=False)))


def buttons(site: str, bot: str, start: str = "s_kanal") -> dict | None:
    row = ([{"text": BOT, "url": f"{telegram.link(bot)}?start={start}"}] if bot else []) + ([{"text": SITE, "url": f"{site}/?src=kanal"}] if site else [])
    return {"inline_keyboard": [row]} if row else None


def savol(c, st: dict, day: int) -> dict | None:
    """Kun savoli: har kuni boshqa fandan. Faqat umumiy baza, markazlarning o‘z savoli kanalga chiqmaydi."""
    with exams.center_scope(None):
        pool = {s: ids for s, ids in botquiz.pool(c).items() if s == botquiz.base(s)}
    if not pool:
        return None
    subject = sorted(pool)[day % len(pool)]
    ids = [i for i in pool[subject] if i not in st["asked"]] or pool[subject]
    for qid in random.sample(ids, min(len(ids), 20)):
        r = c.execute("SELECT prompt, options, answer FROM questions WHERE id=?", (qid,)).fetchone()
        if len(r["prompt"]) > 250:      # savol oldiga fan nomi yoziladi, Telegram chegarasi 300 belgi
            continue
        opts = json.loads(r["options"])
        order = random.sample(range(len(opts)), len(opts))
        q = {"prompt": r["prompt"], "options": [opts[i] for i in order], "answer": chr(65 + order.index(ord(r["answer"]) - 65))}
        p = botquiz.poll(q, 1, 1, subject)
        p["question"] = f"🧠 {exams.label(subject)}. " + p["question"].removeprefix("1/1. ")
        del p["open_period"]
        st["asked"] = (st["asked"] + [qid])[-300:]
        return {"method": "sendPoll", "params": {**p, "is_anonymous": True}, "start": "quiz"}      # kanalda so‘rovnoma faqat anonim bo‘ladi
    return None


def _matn(text: str) -> dict:
    return {"method": "sendMessage", "params": {"text": text}, "start": "s_kanal"}


def yangiliklar(c, st: dict, now: datetime) -> dict | None:
    since = (now - timedelta(days=4)).isoformat(timespec="seconds")
    rows = [r for r in yangilik.latest(c, 20) if r["at"] > since and r["id"] > st["news"]][:3]
    if not rows:
        return None
    st["news"] = max(r["id"] for r in rows)
    return _matn("📰 Imtihon va ta’lim yangiliklari\n\n" + "\n\n".join(f"▫️ {r['title']}\n{r['source']}: {r['url']}" for r in rows))


def sanalar_posti(now: datetime) -> dict | None:
    rows = [r for r in sanalar.royxat(now.date())["rows"] if r["days"]][:3]
    if not rows:
        return None
    return _matn("📅 Necha kun qoldi?\n\n" + "\n\n".join(f"⏳ {r['title']}\n{r['days']} kun, {r['until']}. {r['reg_text']}" for r in rows)
                 + "\n\nManba: @BaholashUz. Sanalar o‘zgarishi mumkin. Botda hammasi: /sanalar")


def kechki(c, st: dict, now: datetime) -> dict:
    """Aytilmagan yangilanish birinchi chiqadi, bo‘lmasa hafta kuniga qarab."""
    for slug, text in YANGILANISH:
        if slug not in st["done"]:
            st["done"].append(slug)
            return _matn("🆕 Yangilanish\n\n" + text)
    kind = WEEK[now.weekday()]
    post = yangiliklar(c, st, now) if kind == "yangilik" else sanalar_posti(now) if kind == "sana" else None
    if not post:
        post = _matn(SAYT[st["turn"] % len(SAYT)])
        st["turn"] += 1
    return post


def navbat(now: datetime) -> str:
    return "tong" if now.hour in MORNING else "kech" if now.hour in EVENING else ""


def claim(c, now: datetime, force: bool = False) -> dict | None:
    """Hozir chiqadigan post. Vaqt oralig‘i bir marta band qilinadi. force — admin «Hozir post» bosdi.
    Yangi holat (post["st"]) post chiqqandagina saqlanadi: chiqmagan yangilanish yo‘qolib ketmaydi."""
    st, slot = load(c), "kech" if force else navbat(now)
    if not slot or not (st["on"] or force):
        return None
    if not force and not c.execute("INSERT OR IGNORE INTO sent(key,at) VALUES(?,?)",
                                   (f"kanal:{now.date().isoformat()}:{slot}", now.isoformat(timespec="seconds"))).rowcount:
        return None
    post = (savol(c, st, now.date().toordinal()) if slot == "tong" else None) or kechki(c, st, now)
    return {**post, "st": st}


def publish(channel: str, post: dict, site: str) -> str:
    """Xato matni yoki '' (chiqdi)."""
    kb = buttons(site, telegram.bot().get("username", ""), post["start"])
    try:
        telegram.api(post["method"], chat_id=channel, **post["params"], **({"reply_markup": kb} if kb else {}))
        return ""
    except telegram.TgError as e:
        return str(e)


def check(channel: str) -> dict:
    """Kanal nazorati: bot yoza oladimi va nechta obunachi bor."""
    st = telegram.channel_status(channel)
    if not st["ok"]:
        return {"ok": False, "message": st["message"], "subs": None}
    try:
        me = telegram.api("getChatMember", chat_id=channel, user_id=telegram.bot()["id"])
        subs = telegram.api("getChatMemberCount", chat_id=channel)
    except telegram.TgError as e:
        return {"ok": False, "message": str(e), "subs": None}
    if not me.get("can_post_messages"):
        return {"ok": False, "message": "Bot admin, lekin yozish huquqi yo‘q. Kanal sozlamalarida botga «Xabar joylash» huquqini bering.", "subs": subs}
    return {"ok": True, "message": "Bot kanalga yoza oladi", "subs": subs}


def note(c, now: datetime, info: dict, error: str = "", post: dict | None = None) -> bool:
    """Kunlik obunachilar soni va oxirgi holat yoziladi; post — hozir chiqqani. True — xato endi paydo bo‘ldi, adminga aytish kerak."""
    st, day = post["st"] if post else load(c), now.date().isoformat()
    if info["subs"] is not None:
        st["subs"] = ([x for x in st["subs"] if x[0] != day] + [[day, info["subs"]]])[-40:]
    error = error or ("" if info["ok"] else info["message"])
    fresh = bool(error) and error != st["error"]
    st["error"] = error
    if post:
        st["last"] = now.isoformat(timespec="minutes")
    save(c, st)
    return fresh


def holat(channel: str, st: dict, info: dict, now: datetime) -> str:
    out = [f"📢 Asosiy kanal: {channel}", ("✅ " if info["ok"] else "⚠️ ") + info["message"]]
    if info["subs"] is not None:
        since = (now.date() - timedelta(days=7)).isoformat()
        old = next((n for d, n in st["subs"] if d >= since and d != now.date().isoformat()), None)
        out.append(f"👥 Obunachilar: {info['subs']}" + (f" (shu hafta {info['subs'] - old:+d})" if old is not None else ""))
    left = sum(slug not in st["done"] for slug, _ in YANGILANISH)
    out += [f"🕘 Oxirgi post: {st['last'].replace('T', ', ') or 'hali yo‘q'}",
            "▶️ Yoqilgan: ertalab kun savoli, kechqurun yangilanish, sanalar, yangilik yoki sayt haqida" if st["on"] else "⏸ To‘xtatilgan: bot kanalga o‘zi yozmaydi"]
    if left:
        out.append(f"🆕 E’lon qilinmagan yangilanish: {left} ta, har kuni bittadan chiqadi")
    return "\n".join(out)


def tugmalar(st: dict) -> dict:
    return {"inline_keyboard": [[{"text": "📨 Hozir post joylash", "callback_data": "/nazorat post"}],
                                [{"text": "⏸ To‘xtatish" if st["on"] else "▶️ Yoqish", "callback_data": "/nazorat " + ("toxta" if st["on"] else "yoq")},
                                 {"text": "🔄 Yangilash", "callback_data": "/nazorat"}]]}
