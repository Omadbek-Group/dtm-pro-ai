"""Bot asosiy kanalni o‘zi yuritadi: kuniga faqat bitta post. Savol, foydali maslahat, imtihon sanalari yoki saytdagi yangilanish.

Har post va unga kelgan ovoz, reaksiyalar kanal_post jadvalida: haftada bir marta adminga tahlil boradi.

Post vaqti `sent` jadvalida band qilinadi, shuning uchun server qayta yursa ham takrorlanmaydi. Holat (yoqilgani, aytilgan
yangilanishlar, obunachilar soni) meta jadvalida turadi.
"""
import json
import random
import re
from datetime import datetime, timedelta

import botquiz
import exams
import sanalar
import telegram
import yangilik

SCHEMA = """
CREATE TABLE IF NOT EXISTS kanal_post(
    message_id INTEGER PRIMARY KEY, at TEXT NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, poll_id TEXT DEFAULT '', votes INTEGER DEFAULT 0, likes INTEGER DEFAULT 0);
"""
KEY = "kanal"
MORNING, EVENING = range(9, 13), range(18, 22)      # server shu payt qisqa o‘chsa ham post keyinroq chiqadi
SITE, BOT = "🌐 Saytni ochish", "🤖 Botni ochish"
WEEK = ("sana", "savol", "maslahat", "savol", "yangilanish", "savol", "maslahat")      # dushanbadan boshlab; kuniga bitta post
KINDS = {"savol": "Kun savoli", "maslahat": "Maslahat", "sana": "Sanalar va yangiliklar", "yangilanish": "Yangilanish", "admin": "Admin posti"}

# Saytga yangi narsa qo‘shilganda shu ro‘yxat OXIRIGA qator qo‘shing: bot juma kuni aytilmagan 3 tasini bitta postda e’lon qiladi.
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
    ("quiz-yaratish", "O‘z quizingiz: savollarni Word, PDF, rasm yoki matn qilib botga yuboring, quiz tayyor. Hamma yarata oladi. Botda: /yarat"),
    ("himoya", "Guruh egalari uchun: bot reklama va begona havolalarni o‘chiradi. Sozlash guruhning o‘zida: /himoya"),
    ("bot-imtihon", "To‘liq imtihonlar endi botning o‘zida: DTM, sertifikat, IELTS, SAT, olimpiada va boshqalar. Saytda boshlab, botda davom ettirsa ham bo‘ladi. Botda: /imtihon"),
    ("bot-yordamchi", "Mavzu matnini yoki faylini botga yuboring, savollarni AI tuzadi. Quizni o‘z kanalingiz yoki guruhingizga chiqarasiz, istalgan fandan savol berasiz. Botda: /yarat"),
]
# Kanal postlari: «sayt» — nima qila olishi, «maslahat» — o‘qishga foydali gap. Navbat bilan chiqadi.
MASLAHAT = [
    "📓 Xato daftari tuting\n\nKo‘pchilik test ishlaydi, ballini ko‘radi va yopib qo‘yadi. Eng foydali qismi esa shundan keyin boshlanadi.\n\n"
    "Har testdan so‘ng uchta narsani yozing: qaysi savolda adashdim, nega adashdim, to‘g‘ri yo‘li qanday edi. Bir haftadan keyin o‘sha savollarga qaytib, "
    "yozuvga qaramay yechib ko‘ring.\n\nDaftar tutishga erinsangiz, saytda xatolaringiz o‘zi yig‘iladi va qayta ishlashga tayyor turadi.\n\nSiz xatolaringizga qaytasizmi? 👇",
    "⏱ 180 daqiqa, 90 savol\n\nDTM da bitta savolga o‘rtacha 2 daqiqa to‘g‘ri keladi. Shuning uchun tartib muhim:\n\n1️⃣ Avval bilganlaringizni yeching, qiyinini belgilab o‘tib keting.\n"
    "2️⃣ Ikkinchi aylanishda belgilanganlarga qayting.\n3️⃣ Oxirgi 10 daqiqani javoblarni ko‘chirish va tekshirishga qoldiring.\n\n"
    "Buni imtihon kuni birinchi marta sinamang. Saytda vaqt haqiqiysidek yuradi, hozirdan odatlaning.",
    "🌙 Tuni bilan o‘qish yordam beradimi?\n\nBir kecha uxlamay o‘qilgan mavzu ertasiga tez unutiladi: miya o‘rganganini uyquda mustahkamlaydi.\n\n"
    "Yaxshirog‘i shunday: kechqurun 40 daqiqa yangi mavzu, uxlashdan oldin 5 daqiqa qisqa takror, ertalab shu mavzudan 10 ta savol.\n\n"
    "Ertalabki 10 ta savolni botda /quiz bilan ishlab ko‘ring, choy ichguncha tugaydi ☕️",
    "🦉 Savol berishdan uyalasizmi?\n\nSinfda «tushunmadim» deyish oson emas. Shuning uchun ko‘p mavzular ochiq qolib ketadi.\n\n"
    "AI ustozdan bitta narsani o‘n marta so‘rasangiz ham charchamaydi: mavzuni doskada yozib, ovoz bilan tushuntiradi, istalgan joyda to‘xtatib savol berasiz.\n\n"
    "Bugun tushunmay qolgan bitta mavzuni yozib ko‘ring. Javobi aniqmi, o‘zingiz baho bering.",
    "🎯 Kuniga 20 daqiqa\n\nYakshanba kuni 5 soat o‘tirgandan ko‘ra, har kuni 20 daqiqa ko‘proq natija beradi. Sababi oddiy: takrorlangan narsa esda qoladi.\n\n"
    "Bir hafta sinab ko‘ring:\n▫️ Dushanba, chorshanba, juma: birinchi fan\n▫️ Seshanba, payshanba, shanba: ikkinchi fan\n▫️ Yakshanba: bitta to‘liq test\n\nKim boshlaydi? Izohga «boshladim» deb yozing 💪",
    "👥 Do‘stingiz bilan bellashing\n\nYolg‘iz ishlagan 10 ta savol zerikarli, do‘st bilan ishlagani esa o‘yin.\n\n"
    "Botda quiz ishlang va havolasini do‘stingizga yuboring: savollar ikkalangizga bir xil tushadi, natija yonma-yon chiqadi. Sinf guruhida ham ishlaydi: botni qo‘shib /quiz deb yozing.\n\nBugun kimni chaqirasiz?",
    "🎧 Listening nega qiyin?\n\nKo‘pchilik har bir so‘zni tushunishga urinadi va birinchi notanish so‘zda to‘xtab qoladi.\n\n"
    "Boshqacha qiling: avval savolni o‘qing, nima izlayotganingizni biling, keyin tinglang. So‘z emas, javob qidiring.\n\n"
    "Saytda ingliz, nemis, xitoy, koreys va turk tillarida tinglash mashqlari bor. Bittasini ishlab, necha foiz topganingizni ko‘ring.",
    "👩‍🏫 Ustozlarga: test tekshirishga vaqt ketmasin\n\nSavollaringizni Word, PDF yoki rasm qilib botga yuboring. Bot ularni o‘qiydi, javobi yo‘q bo‘lsa taklif qiladi, siz tekshirib tasdiqlaysiz.\n\n"
    "O‘quvchilar kod bilan ishlaydi, kim nechta topgani o‘zi sanaladi. Qog‘ozda o‘tkazsangiz, javob varaqasini suratga olib tashlaysiz.\n\nBoshlash: botda /ustoz",
    "🧠 Yodlash yoki tushunish?\n\nFormulani yodlagan odam tanish savolni yechadi. Qayerdan chiqqanini tushungan odam notanishini ham yechadi.\n\n"
    "O‘zingizni tekshiring: mavzuni 7-sinfda o‘qiydigan ukangizga tushuntirib bera olasizmi? Tiqilib qolgan joyingiz aynan qayta o‘qish kerak bo‘lgan joy.\n\nOxirgi marta kimga nimani tushuntirib bergansiz?",
    "📉 Ball tushib ketdimi?\n\nBu yomon belgi emas. Odatda yangi mavzuga o‘tganda yoki savollar qiyinlashganda shunday bo‘ladi.\n\n"
    "Bitta natijaga emas, oxirgi beshtasiga qarang. Umumiy chiziq yuqoriga ketayotgan bo‘lsa, yo‘lingiz to‘g‘ri. Ketmayotgan bo‘lsa, qaysi mavzu orqaga tortayotganini toping.\n\n"
    "Saytda har testdan keyin mavzular bo‘yicha tahlil chiqadi: aynan o‘sha joydan boshlang.",
    "➕ O‘z savollaringizdan quiz yasang\n\nDaftaringizdagi savollarni suratga olib botga yuboring. Word, PDF yoki oddiy matn ham bo‘ladi. Bot ularni quizga aylantiradi.\n\n"
    "O‘zingiz ishlaysiz, sinf guruhiga tashlaysiz yoki do‘stingizni sinab ko‘rasiz. Ustoz bo‘lish shart emas.\n\nBotda: /yarat",
    "📅 Imtihonga oz qoldimi?\n\nOxirgi haftalarda yangi mavzu ochmang. Bor bilimni mustahkamlang:\n\n"
    "▫️ har kuni bitta qisqa test\n▫️ xato qilgan savollarni qayta yechish\n▫️ haftada bir marta to‘liq imtihon, telefon chetda\n\n"
    "Necha kun qolganini botda /sanalar ko‘rsatadi. Hozir qaysi fandan tayyorlanyapsiz?",
]


def load(c) -> dict:
    r = c.execute("SELECT value FROM meta WHERE key=?", (KEY,)).fetchone()
    return {"on": True, "done": [], "asked": [], "turn": 0, "news": 0, "subs": [], "error": "", "last": "", **(json.loads(r["value"]) if r else {})}


def save(c, st: dict) -> None:
    c.execute("INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (KEY, json.dumps(st, ensure_ascii=False)))


def buttons(site: str, bot: str, start: str = "s_kanal") -> dict | None:
    row = ([{"text": BOT, "url": f"{telegram.link(bot)}?start={start}"}] if bot else []) + ([{"text": SITE, "url": f"{site}/?src=kanal"}] if site else [])
    channel = telegram.share(f"{telegram.link(bot)}?start={start}", "DTM va til imtihonlariga shu yerda tayyorlanaman, sen ham kir 👇") if bot else ""
    return {"inline_keyboard": [row, *([[{"text": "📤 Do‘stga yuborish", "url": channel}]] if channel else [])]} if row else None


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
        return {"method": "sendPoll", "params": {**p, "is_anonymous": True}, "start": "quiz", "kind": "savol", "title": r["prompt"][:60]}      # kanalda so‘rovnoma faqat anonim bo‘ladi
    return None


def _matn(text: str, kind: str = "maslahat") -> dict:
    return {"method": "sendMessage", "params": {"text": text}, "start": "s_kanal", "kind": kind, "title": text.split("\n")[0][:60]}


def yangiliklar(c, st: dict, now: datetime) -> dict | None:
    since = (now - timedelta(days=4)).isoformat(timespec="seconds")
    rows = [r for r in yangilik.latest(c, 20) if r["at"] > since and r["id"] > st["news"]][:3]
    if not rows:
        return None
    st["news"] = max(r["id"] for r in rows)
    return _matn("📰 Imtihon va ta’lim yangiliklari\n\n" + "\n\n".join(f"▫️ {r['title']}\n{r['source']}: {r['url']}" for r in rows), "sana")


def sanalar_posti(now: datetime) -> dict | None:
    rows = [r for r in sanalar.royxat(now.date())["rows"] if r["days"]][:3]
    if not rows:
        return None
    return _matn("📅 Necha kun qoldi?\n\n" + "\n\n".join(f"⏳ {r['title']}\n{r['days']} kun, {r['until']}. {r['reg_text']}" for r in rows)
                 + "\n\nManba: @BaholashUz. Sanalar o‘zgarishi mumkin. Botda hammasi: /sanalar", "sana")


def matnli(c, st: dict, now: datetime, kind: str) -> dict:
    """Shu kunning posti. Aytadigan gap bo‘lmasa (yangilanish yoki sana yo‘q) — navbatdagi maslahat."""
    fresh = [(slug, text) for slug, text in YANGILANISH if slug not in st["done"]][:3] if kind == "yangilanish" else []
    if fresh:
        st["done"] += [slug for slug, _ in fresh]
        return _matn("🆕 DTM PRO AI da nima yangi?\n\n" + "\n\n".join("▫️ " + text for _, text in fresh) + "\n\nQaysi biri sizga kerakroq ekan? Yana nima qo‘shaylik? 👇", kind)
    post = (yangiliklar(c, st, now) or sanalar_posti(now)) if kind == "sana" else None
    if not post:
        post = _matn(MASLAHAT[st["turn"] % len(MASLAHAT)])
        st["turn"] += 1
    return post


def navbat(now: datetime) -> str:
    """Kuniga bitta vaqt: savol ertalab, qolgani kechqurun."""
    if WEEK[now.weekday()] == "savol":
        return "tong" if now.hour in MORNING else ""
    return "kech" if now.hour in EVENING else ""


def claim(c, now: datetime, force: bool = False) -> dict | None:
    """Hozir chiqadigan post. Vaqt oralig‘i bir marta band qilinadi. force — admin «Hozir post» bosdi.
    Yangi holat (post["st"]) post chiqqandagina saqlanadi: chiqmagan yangilanish yo‘qolib ketmaydi."""
    st, slot = load(c), "kech" if force else navbat(now)
    if not slot or not (st["on"] or force):
        return None
    if not force and not c.execute("INSERT OR IGNORE INTO sent(key,at) VALUES(?,?)",
                                   (f"kanal:{now.date().isoformat()}:{slot}", now.isoformat(timespec="seconds"))).rowcount:
        return None
    kind = WEEK[now.weekday()]
    post = (savol(c, st, now.date().toordinal()) if slot == "tong" else None) or matnli(c, st, now, "maslahat" if force and kind == "savol" else kind)
    return {**post, "st": st}


def publish(channel: str, post: dict, site: str) -> tuple[str, dict]:
    """(xato matni yoki '', Telegram qaytargan xabar)."""
    kb = buttons(site, telegram.bot().get("username", ""), post["start"])
    try:
        return "", telegram.api(post["method"], chat_id=channel, **post["params"], **({"reply_markup": kb} if kb else {}))
    except telegram.TgError as e:
        return str(e), {}


def log(c, now: datetime, post: dict, sent: dict) -> None:
    if sent.get("message_id"):
        c.execute("INSERT OR REPLACE INTO kanal_post(message_id,at,kind,title,poll_id) VALUES(?,?,?,?,?)",
                  (sent["message_id"], now.isoformat(timespec="minutes"), post["kind"], post["title"], (sent.get("poll") or {}).get("id") or ""))


def votes(c, poll: dict) -> None:
    c.execute("UPDATE kanal_post SET votes=? WHERE poll_id=? AND poll_id<>''", (poll.get("total_voter_count") or 0, poll["id"]))


def likes(c, channel: str, upd: dict) -> None:
    """Postdagi reaksiyalar soni. Boshqa kanaldagi bir xil raqamli post adashmasin."""
    if "@" + (upd["chat"].get("username") or "").lower() == channel.lower():
        c.execute("UPDATE kanal_post SET likes=? WHERE message_id=?", (sum(r["total_count"] for r in upd.get("reactions") or []), upd["message_id"]))


def tahlil(c, now: datetime, st: dict) -> str:
    """Kanal tahlili: o‘sish, kanaldan kelganlar, qaysi post ko‘proq harakat qildirgani va shundan kelib chiqqan maslahat."""
    day = lambda n: (now.date() - timedelta(days=n)).isoformat()      # noqa: E731
    subs, last = st["subs"], st["subs"][-1][1] if st["subs"] else None
    grow = {n: last - old for n in (7, 30) if (old := next((k for d, k in subs if d >= day(n) and d < subs[-1][0]), None)) is not None}
    came = [c.execute("SELECT COUNT(*) FROM users WHERE source='kanal' AND substr(created_at,1,10)>=?", (day(n),)).fetchone()[0] for n in (6, 29)]
    rows = c.execute("SELECT kind, COUNT(*) AS n, AVG(votes+likes) AS act FROM kanal_post WHERE at>=? GROUP BY kind ORDER BY act DESC", (day(29),)).fetchall()
    top = c.execute("SELECT title, votes+likes AS act FROM kanal_post WHERE at>=? AND votes+likes>0 ORDER BY act DESC LIMIT 3", (day(29),)).fetchall()
    out = ["📈 Kanal tahlili\n", f"👥 Obunachilar: {last if last is not None else 'hali sanalmagan'}" + "".join(f", {n} kunda {d:+d}" for n, d in grow.items()),
           f"🚪 Kanaldan saytga kelganlar: 7 kunda {came[0]}, 30 kunda {came[1]}"]
    if rows:
        out += ["\n📝 30 kunlik postlar (o‘rtacha ovoz va reaksiya):"] + [f"▫️ {KINDS.get(r['kind'], r['kind'])}: {r['n']} ta post, {r['act']:.1f}" for r in rows]
    if top:
        out += ["\n🏆 Eng ko‘p harakat bo‘lgani:"] + [f"{i}. {r['title']}: {r['act']}" for i, r in enumerate(top, 1)]
    tips = []
    if len(rows) > 1 and rows[0]["act"] > 0:
        tips.append(f"Odamlar «{KINDS.get(rows[0]['kind'], rows[0]['kind'])}» turidagi postga ko‘proq javob beryapti. Shu mavzuda o‘zingiz ham yozing: /post")
    if rows and not top:
        tips.append("Hozircha ovoz va reaksiya yo‘q. Kanal sozlamasida reaksiyalar va izohlar yoqilganini tekshiring")
    if 7 in grow and grow[7] <= 0:
        tips.append("Bu hafta o‘sish bo‘lmadi. O‘quvchilaringiz guruhlariga kun savolini uzating, u eng oson ulashiladigan post")
    if tips:
        out += ["\n💡 Maslahat:"] + ["▫️ " + x for x in tips]
    return "\n".join(out) + "\n\nKo‘rishlar sonini Telegram botga bermaydi, uni kanalning o‘z statistikasidan ko‘rasiz."


# ── Admin posti: bot xom matnni chiroyli yozib beradi, admin ko‘rib joylaydi ──
POST_ASK = "✍️ Kanalga nima yozamiz? Shu xabarga javob qilib qisqacha yozing, bot chiroyli post qilib beradi. Rasm yoki video bo‘lsa, izohi bilan yuboring"
YOZ = ("Doskada Telegram kanal uchun xom matn. Undan tayyor post yozing. Birinchi qator qisqa sarlavha va bitta smaylik, keyin 2–4 qisqa abzas, oxirida o‘quvchiga bitta savol. "
       "Tirik odam do‘stiga yozgandek sodda bo‘lsin, maqtanchoq so‘zlarsiz. Matnda yo‘q raqam, sana, narx va va’dani qo‘shmang. "
       "Doskaga har abzasni alohida qator qilib yozing: text — abzas, uz bo‘sh.")


def yoz(ask, raw: str, other: bool = False) -> str:
    """Xom matndan post. ask — speaking.api. Javob o‘qilmasa ValueError."""
    reply = ask("/api/ask", {"subject": "Umumiy", "title": "Kanal posti", "level": "DTM", "board": raw[:3000], "text": YOZ + (" Oldingisidan boshqacha yozing." if other else "")}, timeout=65)
    try:
        rows = [str(b["text"]).replace("**", "").strip() for b in json.loads(reply)["board"]]
    except (ValueError, KeyError, TypeError):
        raise ValueError("AI javobini o‘qib bo‘lmadi")
    out = "\n\n".join(x for x in rows if x)[:3500]
    if len(out) < 20:
        raise ValueError("AI post yoza olmadi")
    return out


def yangi_raqamlar(raw: str, post: str) -> list[str]:
    """AI qo‘shib yuborgan raqamlar: admin joylashdan oldin tekshirsin."""
    nums = lambda s: re.findall(r"\d+", re.sub(r"(?<=\d)[ .,](?=\d{3})", "", s))      # noqa: E731
    return [x for x in dict.fromkeys(nums(post)) if x not in nums(raw)]


def post_keys(ai: bool) -> dict:
    return {"inline_keyboard": [[{"text": "✅ Kanalga joylash", "callback_data": "/post joyla"}],
                                *([[{"text": "🔁 Boshqacha yozish", "callback_data": "/post yana"}, {"text": "📝 O‘z matnim", "callback_data": "/post asl"}]] if ai else []),
                                [{"text": "🗑 Bekor qilish", "callback_data": "/post yoq"}]]}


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
            "▶️ Yoqilgan: kuniga bitta post (savol, maslahat, sanalar yoki yangilanish)" if st["on"] else "⏸ To‘xtatilgan: bot kanalga o‘zi yozmaydi"]
    if left:
        out.append(f"🆕 E’lon qilinmagan yangilanish: {left} ta, juma kunlari 3 tadan chiqadi")
    return "\n".join(out)


def tugmalar(st: dict) -> dict:
    return {"inline_keyboard": [[{"text": "✍️ Post yozish", "callback_data": "/post"}, {"text": "📨 Navbatdagisini joylash", "callback_data": "/nazorat post"}],
                                [{"text": "📈 Kanal tahlili", "callback_data": "/nazorat tahlil"}],
                                [{"text": "⏸ To‘xtatish" if st["on"] else "▶️ Yoqish", "callback_data": "/nazorat " + ("toxta" if st["on"] else "yoq")},
                                 {"text": "🔄 Yangilash", "callback_data": "/nazorat"}]]}
