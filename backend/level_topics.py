"""AI ustoz: til darajalari va har daraja uchun alohida mavzular (doskadagi dars). Darajalar Gapir (levels.js) bilan bir xil."""

LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
TOPICS = {
    "en": {
        "A1": ["Oila haqida gapirish", "Present Simple: har kungi ishlar", "a / an / the", "There is va there are", "Vaqtni aytish", "Ovqat va ichimliklar", "can va can’t", "My, your, his, her"],
        "A2": ["Past Simple: kecha nima qildim", "going to va will", "Sifatlarni taqqoslash", "Present Continuous", "much, many, a lot of", "Do‘konda xarid qilish", "must, have to, should", "Sayohat va transport"],
        "B1": ["Present Perfect va Past Simple", "First va Second Conditional", "Passive: oddiy zamonlar", "who, which, that bilan gap", "used to", "Gerund yoki infinitive", "Fikr bildirish va sabab aytish", "Ish va kasb haqida suhbat"],
        "B2": ["Third Conditional", "Reported Speech", "Murakkab Passive", "Bog‘lovchilar: although, despite, however", "Modal perfect: must have done", "Phrasal verbs: ish va o‘qish", "Insho uchun dalil keltirish", "wish va if only"],
        "C1": ["Inversion: Never have I…", "Cleft gaplar: What I need is…", "Mixed Conditionals", "Rasmiy va norasmiy uslub", "Collocations: aniq so‘z birikmalari", "Participle clauses", "Hedging: ehtiyotkor fikr", "Akademik matn tuzish"],
        "C2": ["Yaqin sinonimlar farqi", "Kinoya va kamsitib aytish", "Subjunctive va eski shakllar", "Idiomalar: matn ichida", "Ellipsis va substitution", "Uslubni o‘zgartirib qayta yozish", "Artiklning nozik holatlari", "So‘z o‘yini va ikki ma’nolilik"],
    },
    "de": {
        "A1": ["Oila haqida gapirish", "haben fe’li", "der, die, das", "Hozirgi zamon: muntazam fe’llar", "Vaqt va hafta kunlari", "Ovqat va xarid", "nicht va kein", "Savol berish: wer, was, wo"],
        "A2": ["Perfekt: haben va sein bilan", "Dativ: mit, zu, bei", "Modal fe’llar", "Sifatlarni taqqoslash", "weil va dass bilan gap", "Ajraladigan fe’llar", "Shifokor qabulida", "Yo‘l so‘rash va transport"],
        "B1": ["Präteritum", "wenn va als farqi", "Nisbiy gaplar: der, die, das", "Passiv: hozirgi zamon", "Konjunktiv II: hätte, wäre, würde", "Infinitiv mit zu", "obwohl, trotzdem, deshalb", "Fikr bildirish va xat yozish"],
        "B2": ["Passiv: hamma zamonlar", "Genitiv va predloglari", "Konjunktiv II: o‘tgan zamon", "je … desto, sowohl … als auch", "Fe’l va predlog: abhängen von", "Nominalisierung", "Sifat qo‘shimchalari", "Dalil keltirib bahslashish"],
        "C1": ["Konjunktiv I: birovning gapi", "Partizipialattribute", "Funktionsverbgefüge", "Modal fe’llarning ikkinchi ma’nosi", "Rasmiy uslub: Nominalstil", "Passiv o‘rnini bosuvchi shakllar", "Murakkab bog‘lovchilar", "Akademik matn tuzish"],
        "C2": ["anscheinend va scheinbar", "Modalpartikeln: doch, mal, eben", "Kinoya va uslub", "Redewendungen: matn ichida", "Kam uchraydigan Genitiv holatlari", "So‘z tartibi bilan ta’kidlash", "Yaqin sinonimlar farqi", "Uslubni o‘zgartirib qayta yozish"],
    },
    "zh": {   # HSK 1–6
        "A1": ["Oila haqida gapirish", "是 bilan gap", "吗 bilan savol", "Sonlar va yosh", "Vaqt va sana", "Ovqat va ichimliklar", "有 va 没有", "Sanoq so‘zi 个"],
        "A2": ["了: tugagan ish", "比 bilan taqqoslash", "在 bilan davom etayotgan ish", "想, 要, 会, 能", "Do‘konda xarid qilish", "因为…所以…", "过: tajriba", "Yo‘l so‘rash"],
        "B1": ["把 bilan gap", "Natija to‘ldiruvchisi: 看完, 听懂", "得 bilan daraja", "虽然…但是…", "被 bilan majhul gap", "一边…一边…", "Yo‘nalish to‘ldiruvchisi: 出来, 上去", "如果…就…"],
        "B2": ["Imkoniyat to‘ldiruvchisi: 看得懂", "不但…而且…", "连…都…", "无论…都…", "Sanoq so‘zlari: nozik farqlar", "既然…就…", "Fikrni dalil bilan aytish", "地, 得, 的 farqi"],
        "C1": ["Yozma uslub: 以, 于, 而", "Chengyu: ko‘p ishlatiladiganlari", "与其…不如…", "Yaqin so‘zlar farqi", "Rasmiy xat va nutq", "即使…也… va 哪怕", "Matnda fikrni bog‘lash", "Grafik va ma’lumotni tasvirlash"],
        "C2": ["反而, 却, 倒 farqi", "Chengyu: matn ichida", "Klassik xitoycha unsurlar", "Kinoya va ishora", "Xato gapni topish va tuzatish", "Matnni qisqartirib yozish", "Badiiy va ilmiy uslub", "Ko‘p ma’noli so‘zlar"],
    },
    "ko": {   # TOPIK 1–6
        "A1": ["Oila haqida gapirish", "Hangul: undosh va unlilar", "이에요 / 예요 bilan gap", "은/는 va 이/가", "있어요 va 없어요", "Sonlar: 하나 va 일", "아요/어요: hozirgi zamon", "Ovqat va ichimliklar"],
        "A2": ["았/었: o‘tgan zamon", "고 싶어요: xohish", "(으)ㄹ 수 있다: qila olish", "아서/어서 va (으)니까", "보다 bilan taqqoslash", "(으)ㄹ 거예요: kelasi zamon", "Do‘konda xarid qilish", "(으)세요: hurmat va iltimos"],
        "B1": ["는, (으)ㄴ, (으)ㄹ: aniqlovchi shakllar", "(으)면 va 아/어도", "아/어 보다: tajriba", "반말 va 존댓말", "기 때문에 va 덕분에", "게 되다 va 아/어지다", "는데: holatni tushuntirish", "Fikr bildirish: 것 같다"],
        "B2": ["다고 하다: birovning gapini aytish", "이/히/리/기: majhul nisbat", "이/히/리/기/우: orttirma nisbat", "(으)ㄹ 뿐만 아니라", "더니 va 았/었더니", "느라고 va 는 바람에", "Fikrni dalil bilan aytish", "Hanja asosli so‘zlar"],
        "C1": ["Yozma uslub: -다 bilan tugash", "에 따르면, 에 의하면", "는 반면에 va 는 데 비해", "Yaqin so‘zlar farqi", "사자성어: ko‘p ishlatiladiganlari", "Rasmiy xat va nutq", "Grafik va ma’lumotni tasvirlash", "(으)ㄹ지라도 va 더라도"],
        "C2": ["속담: matn ichida", "관용어 va ko‘chma ma’no", "Kinoya va ishora", "기 마련이다 va 기 십상이다", "Badiiy va ilmiy uslub", "Matnni qisqartirib yozish", "Xato gapni topish va tuzatish", "Hanja so‘zlarning nozik farqi"],
    },
    "ar": {
        "A1": ["Oila haqida gapirish", "Harakatlar: fatha, kasra, damma", "هذا va هذه: bu nima?", "ال artikli", "Kishilik olmoshlari: أنا, أنت, هو", "Egalik qo‘shimchalari: كتابي", "Sonlar: 1 dan 10 gacha", "Ovqat va ichimliklar"],
        "A2": ["O‘tgan zamon: كتبتُ", "Hozirgi zamon: أكتب", "Izofa: كتاب الطالب", "Predloglar: في, على, من, إلى", "Muannas va muzakkar", "Do‘konda xarid qilish", "Soat va kunlar", "Kelasi zamon: سأكتب"],
        "B1": ["Ko‘plik: siniq va to‘g‘ri", "Kelishiklar: raf’, nasb, jar", "لم va لن bilan inkor", "كان va uning turkumi", "إنّ va uning turkumi", "Fe’l boblari: II, III, IV", "الذي va التي bilan gap", "Fikr bildirish: أعتقد أنّ"],
        "B2": ["Majhul nisbat: كُتِبَ", "Shart gaplar: إذا va لو", "Fe’l boblari: V dan X gacha", "Masdar", "Ism foil va ism maf’ul", "Son va sanalmish", "Holat: الحال", "Dalil keltirib yozish"],
        "C1": ["Matbuot tili", "Istisno: إلّا va غير", "Tamyiz", "Kasal fe’llar: قال, رمى", "Bog‘lovchilar: على الرغم من, بينما", "Rasmiy xat va nutq", "Yaqin so‘zlar farqi", "Akademik matn tuzish"],
        "C2": ["Balog‘at: tashbeh va istiora", "Maqollar: matn ichida", "Klassik va zamonaviy til farqi", "Fusha va lahjalar", "She’r tili", "Matnni qisqartirib yozish", "Uslubni o‘zgartirib qayta yozish", "Xato gapni topish va tuzatish"],
    },
    "tr": {
        "A1": ["Oila haqida gapirish", "Unlilar uyg‘unligi", "Ko‘plik: -lar, -ler", "Var va yok", "Hozirgi zamon: -iyor", "Egalik: evim, evin, evi", "Sonlar va vaqt", "Ovqat va ichimliklar"],
        "A2": ["O‘tgan zamon: geldim", "Kelasi zamon: geleceğim", "Kelishiklar: -de, -e, -den", "Belgili tushum: kitabı", "Daha va en: taqqoslash", "Do‘konda xarid qilish", "Gerek, lazım va -meli", "Yo‘l so‘rash"],
        "B1": ["Geniş zaman: gelirim", "Eshitilgan o‘tgan zamon: gelmiş", "-ebilmek: qila olish", "-ince, -ken, -meden", "Sifatdosh: -en va -dik", "Shart: gelirse", "Çünkü, bu yüzden, ama", "Fikr bildirish: bence"],
        "B2": ["Majhul nisbat: yapıldı", "Orttirma nisbat: yaptırmak", "Birovning gapi: geleceğini söyledi", "Keşke va -seydi", "-diği için, -mesine rağmen", "O‘zlik va birgalik nisbati", "Iboralar: göz atmak", "Dalil keltirib yozish"],
        "C1": ["Rasmiy uslub: -mektedir", "Murakkab gaplar", "Deyimler: matn ichida", "Atasözleri", "Yaqin so‘zlar farqi", "Rasmiy xat yozish", "Matbuot tili", "Akademik matn tuzish"],
        "C2": ["Kinoya va ishora", "Badiiy matn tahlili", "Arabcha va forscha o‘zlashmalar", "Uslubni o‘zgartirib qayta yozish", "So‘z o‘yini", "Matnni qisqartirib yozish", "O‘zbekcha bilan yolg‘on o‘xshash so‘zlar", "Bahsda ishontirish san’ati"],
    },
    "ru": {
        "A1": ["Oila haqida gapirish", "Rod: он, она, оно", "Hozirgi zamon: я читаю, ты читаешь", "Мой, моя, моё", "Sonlar va vaqt", "Ovqat va ichimliklar", "Где? — в va на bilan", "У меня есть…"],
        "A2": ["O‘tgan zamon: читал, читала", "Винительный падеж", "Идти va ехать", "Дательный падеж: мне нравится", "Родительный падеж: нет времени", "Do‘konda xarid qilish", "Kelasi zamon: буду читать", "Sifatlarni taqqoslash"],
        "B1": ["Fe’l turlari: делать va сделать", "Творительный падеж", "Harakat fe’llari: ходить, ездить", "Который bilan gap", "Чтобы va что", "Если… то…", "Buyruq mayli: дайте, скажите", "Fikr bildirish: я думаю, что"],
        "B2": ["Old qo‘shimchali harakat fe’llari", "Причастие", "Деепричастие", "Majhul nisbat", "Хотя, несмотря на", "Birovning gapini aytish", "Sonlarning turlanishi", "Dalil keltirib yozish"],
        "C1": ["Ilmiy va rasmiy uslub", "Fe’l turlarining nozik farqlari", "Фразеологизмы", "Yaqin sinonimlar farqi", "Murakkab qo‘shma gaplar", "So‘z tartibi va urg‘u", "Rasmiy xat yozish", "Matnni qisqartirib yozish"],
        "C2": ["Kinoya va ishora", "Maqollar: matn ichida", "Eskirgan so‘zlar", "Uslubni o‘zgartirib qayta yozish", "Badiiy matn tahlili", "So‘z o‘yini", "Jargon va so‘zlashuv nutqi", "Bahsda ishontirish san’ati"],
    },
}

# Tilni nima uchun o‘rganadi: {id: (nomi, [boshlang‘ich A1–A2, o‘rta B1–B2, yuqori C1–C2 mavzulari])}. Nomlari frontendda ham bor (Goal.jsx)
PURPOSES = {
    "dtm": ("DTM imtihoni", []),
    "ish": ("Ish", [
        ["Ishga kelganda salomlashish", "Kasbingizni aytish", "Ish jadvali va vaqt", "Oddiy topshiriqni tushunish", "Telefonda qisqa javob berish", "Ish qurollari nomi"],
        ["Ish suhbati savollari", "Rezyume yozish", "Mijoz bilan gaplashish", "Rasmiy xat va email", "Mehnat shartnomasi so‘zlari", "Yig‘ilishda fikr aytish"],
        ["Muzokara olib borish", "Taqdimot qilish", "Hisobot yozish", "Rahbar va xodim suhbati", "Xodimga fikr bildirish", "Kasbiy atamalar"]]),
    "muloqot": ("Kundalik muloqot", [
        ["Tanishuv va oila", "Bozorda savdolashish", "Telefon raqami va manzil", "Mehmonda", "Sevimli mashg‘ulot", "Kunlik ishlar"],
        ["Kelishmovchilikni hal qilish", "Voqeani hikoya qilish", "Kino va kitob haqida", "Shifokor qabulida", "Rozi bo‘lish va e’tiroz", "So‘zlashuv iboralari"],
        ["Maqol va iboralar", "Bahsda dalil keltirish", "His-tuyg‘ularni aniq aytish", "Yangiliklarni muhokama qilish", "Hazil va kinoya", "Nutqni boyitadigan so‘zlar"]]),
    "sayohat": ("Sayohat", [
        ["Aeroportda", "Mehmonxonaga joylashish", "Yo‘l so‘rash", "Taksi va avtobus", "Kafeda buyurtma berish", "Chipta sotib olish"],
        ["Reys kechiksa", "Yo‘qolgan yuk", "Dorixonada", "Ekskursiyada savol berish", "Uyni ijaraga olish", "Bank va valyuta almashtirish"],
        ["Madaniy farqlar haqida suhbat", "Shikoyat xati yozish", "Shahar tarixini hikoya qilish", "Sug‘urta va hujjatlar", "Sayohat haqida maqola", "Mahalliy so‘zlashuv"]]),
    "oqish": ("Shu tilda o‘qish", [
        ["Dars va o‘quv qurollari", "Raqam, sana va jadval", "O‘qituvchiga savol berish", "Kutubxonada", "Yotoqxonada", "Ariza to‘ldirish"],
        ["Ma’ruzani tushunish", "Konspekt yozish", "Matnni qisqacha aytib berish", "Seminarda gapirish", "Motivatsion xat", "Grafik va jadvalni tasvirlash"],
        ["Ilmiy uslub", "Kurs ishi yozish", "Manbaga havola berish", "Ilmiy bahs", "Annotatsiya yozish", "Murakkab matn tahlili"]]),
}


EXAMS = {"zh": "HSK", "ko": "TOPIK"}      # daraja shu imtihon nomi bilan ko‘rsatiladi


def label(code: str, level: str) -> str:
    return f"{EXAMS[code]} {LEVELS.index(level) + 1}" if code in EXAMS else level


def for_course(code: str) -> list[dict]:
    """Til kursi uchun darajalar; boshqa fanda bo‘sh."""
    return [{"id": lv, "name": label(code, lv), "topics": topics} for lv, topics in TOPICS.get(code, {}).items()]


def purposes(code: str) -> list[dict]:
    """O‘rganish maqsadlari va har darajaga mos mavzulari; til bo‘lmagan fanda bo‘sh."""
    return [{"id": k, "name": name, "topics": {lv: bands[i // 2] for i, lv in enumerate(LEVELS)} if bands else {}}
            for k, (name, bands) in PURPOSES.items()] if code in TOPICS else []
