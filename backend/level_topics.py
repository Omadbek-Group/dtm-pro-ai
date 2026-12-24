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
}


def label(code: str, level: str) -> str:
    return f"HSK {LEVELS.index(level) + 1}" if code == "zh" else level


def for_course(code: str) -> list[dict]:
    """Til kursi uchun darajalar; boshqa fanda bo‘sh."""
    return [{"id": lv, "name": label(code, lv), "topics": topics} for lv, topics in TOPICS.get(code, {}).items()]
