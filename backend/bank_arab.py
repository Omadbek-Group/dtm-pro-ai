"""
Arab tili savollari (pool='dtm'): grammatika, leksika, o‘qib tushunish. Savollar platforma uchun yozilgan, rasmiy variantlardan ko‘chirilmagan.
Har bir yozuv: (mavzu, savol, [TO‘G‘RI javob, xato, xato, xato], qiyinlik).
"""

_GRAMMATIKA = [
    # Artikl va jins
    ("Artikl va jins", "___ جديد. (Bu kitob yangi.)", ["هذا الكتاب", "هذه الكتاب", "هذه كتاب", "تلك الكتاب"], -0.8),
    ("Artikl va jins", "Qaysi so‘z muannas (ayol jinsida)?", ["مدرسة", "كتاب", "قلم", "بيت"], -1.0),
    ("Artikl va jins", "السيارة ___.", ["جديدة", "جديد", "الجديد", "جديدون"], -0.6),
    ("Artikl va jins", "Qaysi so‘zda «ال» dagi ل o‘qilmaydi (shamsiy harf)?", ["الشمس", "القمر", "الكتاب", "البيت"], -0.4),
    ("Artikl va jins", "Qaysi so‘zda «ال» dagi ل o‘qiladi (qamariy harf)?", ["القمر", "الشمس", "النور", "السلام"], -0.3),
    ("Artikl va jins", "هذه ___ كبيرة.", ["مدينة", "بيت", "كتاب", "شارع"], -0.5),
    ("Artikl va jins", "«Bitta katta uy» (noaniq) qaysi?", ["بيت كبير", "بيت كبيرة", "البيت كبير", "كبير بيت"], -0.3),
    ("Artikl va jins", "«البيت كبير» nima degani?", ["Uy katta.", "o‘sha katta uy", "katta uylar", "katta uyda"], 0.1),
    # Olmoshlar
    ("Olmoshlar", "___ طالبة مجتهدة.", ["هي", "هو", "هم", "هذا"], -0.9),
    ("Olmoshlar", "___ طلاب من أوزبكستان.", ["نحن", "أنا", "هو", "هي"], -0.7),
    ("Olmoshlar", "«Mening kitobim» qaysi?", ["كتابي", "كتابك", "كتابه", "كتابها"], -0.9),
    ("Olmoshlar", "«Uning (ayolning) uyi» qaysi?", ["بيتها", "بيته", "بيتهم", "بيتك"], -0.6),
    ("Olmoshlar", "«Bizning maktabimiz» qaysi?", ["مدرستنا", "مدرستكم", "مدرستهم", "مدرستي"], -0.6),
    ("Olmoshlar", "«ذلك» ko‘rsatish olmoshi nimaga ishlatiladi?", ["uzoqdagi muzakkar otga", "yaqindagi muannas otga", "ikkita narsaga", "faqat ayollarga"], 0.0),
    ("Olmoshlar", "___ السيارة لأبي. (Anavi mashina otamniki.)", ["تلك", "ذلك", "هذا", "هؤلاء"], 0.1),
    ("Olmoshlar", "Bir ayolga «sen» deb murojaat qilish qaysi?", ["أنتِ", "أنتَ", "أنتم", "هي"], -0.5),
    # Fe’l
    ("Fe’l", "أنا ___ العربية كل يوم.", ["أدرس", "يدرس", "تدرس", "ندرس"], -0.8),
    ("Fe’l", "هو ___ في المكتبة الآن.", ["يقرأ", "أقرأ", "نقرأ", "تقرئين"], -0.7),
    ("Fe’l", "نحن ___ إلى المدرسة بالحافلة.", ["نذهب", "أذهب", "يذهب", "تذهبين"], -0.7),
    ("Fe’l", "أمس ___ رسالة إلى صديقي. (men)", ["كتبتُ", "أكتب", "سأكتب", "يكتب"], -0.5),
    ("Fe’l", "فاطمة ___ التفاح أمس.", ["أكلتْ", "أكلَ", "يأكل", "أكلوا"], -0.3),
    ("Fe’l", "غداً ___ إلى طشقند. (men)", ["سأسافر", "سافرتُ", "لم أسافر", "كنت أسافر"], -0.3),
    ("Fe’l", "أنا لا ___ اللحم.", ["آكل", "أكلتُ", "كُلْ", "يأكل"], 0.0),
    ("Fe’l", "هو لم ___ الدرس.", ["يفهمْ", "فهمَ", "يفهمون", "سيفهم"], 0.4),
    ("Fe’l", "«كَتَبَ» fe’lining hozirgi zamoni («u», erkak) qaysi?", ["يكتب", "كتبتْ", "اكتبْ", "كاتب"], -0.3),
    ("Fe’l", "«Yoz!» (bir erkakka buyruq) qaysi?", ["اكتبْ", "يكتب", "كتبَ", "كاتب"], 0.0),
    ("Fe’l", "الطلاب ___ من المدرسة قبل ساعة.", ["خرجوا", "خرجَ", "خرجتْ", "يخرج"], 0.5),
    ("Fe’l", "Hozirgi zamon fe’lini inkor qiladigan yuklama qaysi?", ["لا", "لم", "لن", "قد"], 0.1),
    ("Fe’l", "«لن أذهب» qanday tarjima qilinadi?", ["Bormayman (kelajakda)", "Bormadim", "Boryapman", "Borar edim"], 0.4),
    ("Fe’l", "كان الجو ___ أمس.", ["بارداً", "باردٌ", "الباردُ", "باردٍ"], 0.6),
    # Izofa va kelishik
    ("Izofa va kelishik", "«Talabaning kitobi» qaysi?", ["كتاب الطالب", "الكتاب الطالب", "الكتاب طالب", "الطالب كتاب"], 0.0),
    ("Izofa va kelishik", "هذا ___ المدرسة.", ["بابُ", "البابُ", "بابٌ", "بابي"], 0.1),
    ("Izofa va kelishik", "قرأتُ ___.", ["الكتابَ", "الكتابُ", "الكتابِ", "كتابٌ"], 0.4),
    ("Izofa va kelishik", "Ism gapning egasi (mubtado) qaysi kelishikda turadi?", ["raf’ (–u, –un)", "nasb (–a, –an)", "jar (–i, –in)", "jazm (sukun)"], 0.3),
    ("Izofa va kelishik", "ذهبتُ إلى ___.", ["السوقِ", "السوقَ", "السوقُ", "سوقٌ"], 0.3),
    ("Izofa va kelishik", "«مفتاح باب البيت» nima degani?", ["uy eshigining kaliti", "uyning kaliti va eshigi", "kalitli uy", "eshikli uy"], 0.2),
    ("Izofa va kelishik", "إنّ ___ مجتهدٌ.", ["الطالبَ", "الطالبُ", "الطالبِ", "طالبٌ"], 0.7),
    ("Izofa va kelishik", "Izofada birinchi so‘z (muzof) haqida qaysi gap to‘g‘ri?", ["«ال» ham, tanvin ham olmaydi", "doim «ال» oladi", "doim tanvin oladi", "faqat ko‘plikda bo‘ladi"], 0.6),
    # Predloglar
    ("Predloglar", "الكتاب ___ الطاولة. (stol ustida)", ["على", "في", "من", "إلى"], -0.8),
    ("Predloglar", "أنا ___ أوزبكستان. (O‘zbekistondanman)", ["من", "إلى", "على", "عن"], -0.9),
    ("Predloglar", "أذهب ___ العمل كل صباح. (ishga)", ["إلى", "من", "على", "عن"], -0.7),
    ("Predloglar", "أدرس ___ الجامعة. (universitetda)", ["في", "على", "إلى", "عن"], -0.7),
    ("Predloglar", "شربتُ القهوة ___ صديقي. (do‘stim bilan)", ["مع", "من", "على", "تحت"], -0.6),
    ("Predloglar", "نتحدث ___ السفر. (sayohat haqida)", ["عن", "على", "مع", "إلى"], 0.0),
    ("Predloglar", "القطة ___ الكرسي. (stul tagida)", ["تحت", "فوق", "أمام", "خلف"], -0.5),
    ("Predloglar", "___ سيارة جديدة. (Mening yangi mashinam bor.)", ["عندي", "عندك", "عنده", "عندنا"], -0.6),
    # Sonlar va ko‘plik
    ("Sonlar va ko‘plik", "Arab raqami ٥ qaysi son?", ["5", "0", "6", "4"], -0.9),
    ("Sonlar va ko‘plik", "«كتاب» so‘zining ko‘pligi qaysi?", ["كتب", "كتابات", "كاتبون", "مكاتب"], -0.4),
    ("Sonlar va ko‘plik", "«معلّم» so‘zining ko‘pligi (erkaklar) qaysi?", ["معلّمون", "معلّمات", "معلّمة", "معلّمتان"], -0.2),
    ("Sonlar va ko‘plik", "«طالبة» so‘zining ko‘pligi qaysi?", ["طالبات", "طلاب", "طالبون", "طالبتان"], -0.1),
    ("Sonlar va ko‘plik", "«Ikkita kitob» qaysi?", ["كتابان", "كتب", "كتاب", "كتابات"], 0.1),
    ("Sonlar va ko‘plik", "عندي ثلاثة ___.", ["كتبٍ", "كتابٍ", "كتابان", "كتاباً"], 0.3),
    ("Sonlar va ko‘plik", "في الصف ___ طالبات. (uch nafar)", ["ثلاث", "ثلاثة", "ثلاثون", "الثالث"], 0.7),
    ("Sonlar va ko‘plik", "عندي عشرون ___.", ["كتاباً", "كتبٍ", "كتابان", "كتابٍ"], 0.8),
    ("Sonlar va ko‘plik", "Qaysi qator «bir, ikki, uch» degani?", ["واحد، اثنان، ثلاثة", "واحد، ثلاثة، اثنان", "اثنان، واحد، ثلاثة", "ثلاثة، أربعة، خمسة"], -0.9),
    ("Sonlar va ko‘plik", "هذه الكتب ___.", ["جديدة", "جديد", "جديدون", "جديدان"], 0.6),
]

_LEKSIKA = [("Leksika", *row) for row in [
    ("«ماء» nima degani?", ["suv", "sut", "choy", "non"], -1.0),
    ("«خبز» nima degani?", ["non", "go‘sht", "guruch", "tuz"], -0.9),
    ("«مستشفى» nima degani?", ["kasalxona", "maktab", "bozor", "kutubxona"], -0.3),
    ("«طبيب» kim?", ["shifokor", "muhandis", "haydovchi", "oshpaz"], -0.6),
    ("«غداً» qachon?", ["ertaga", "kecha", "bugun", "hozir"], -0.5),
    ("«سفر» nima degani?", ["sayohat", "dam olish", "uyqu", "bayram"], -0.2),
    ("«Kutubxona» arabcha qaysi?", ["مكتبة", "مكتب", "كتاب", "كاتب"], -0.1),
    ("«Oshxona» (uydagi) arabcha qaysi?", ["مطبخ", "مطار", "مسجد", "ملعب"], 0.0),
    ("«Aeroport» arabcha qaysi?", ["مطار", "قطار", "مطر", "طائرة"], 0.0),
    ("«كبير» so‘zining aksi qaysi?", ["صغير", "طويل", "جديد", "جميل"], -0.7),
    ("«قديم» so‘zining aksi qaysi?", ["جديد", "كبير", "قصير", "قريب"], -0.4),
    ("«سهل» so‘zining aksi qaysi?", ["صعب", "سريع", "بعيد", "بارد"], 0.1),
    ("«الأحد» dan keyin haftaning qaysi kuni keladi?", ["الاثنين", "السبت", "الثلاثاء", "الجمعة"], 0.0),
    ("Qaysi biri rang nomi?", ["أخضر", "أكبر", "أول", "أمس"], -0.1),
    ("Qaysi biri meva?", ["تفاح", "جزر", "خبز", "جبن"], 0.0),
    ("«السلام عليكم» ga qanday javob beriladi?", ["وعليكم السلام", "مع السلامة", "إلى اللقاء", "عفواً"], -1.0),
    ("«شكراً» ga qanday javob beriladi?", ["عفواً", "نعم", "آسف", "أهلاً"], -0.5),
    ("«كيف حالك؟» savoliga mos javob qaysi?", ["بخير، الحمد لله", "اسمي علي", "أنا من سمرقند", "الساعة الخامسة"], -0.8),
    ("«مدرّس» kim?", ["o‘qituvchi", "o‘quvchi", "yozuvchi", "sotuvchi"], -0.1),
    ("«مفتاح» nima?", ["kalit", "eshik", "deraza", "stol"], 0.0),
    ("«خال» kim?", ["tog‘a (onaning aka-ukasi)", "amaki (otaning aka-ukasi)", "bobo", "jiyan"], 0.6),
    ("«الشتاء» qaysi fasl?", ["qish", "yoz", "bahor", "kuz"], -0.1),
    ("«مريض» kimga aytiladi?", ["kasal odamga", "shifokorga", "boy odamga", "mehmonga"], 0.0),
    ("«رخيص» so‘zining aksi qaysi?", ["غالٍ", "قليل", "ثقيل", "ضعيف"], 0.4),
    ("«اشترى» fe’lining aksi qaysi?", ["باع", "أخذ", "دفع", "فتح"], 0.5),
    ("«يوم» so‘zining ko‘pligi qaysi?", ["أيام", "يومان", "أعوام", "أشهر"], 0.4),
    ("«الساعة الثالثة والنصف» soat necha?", ["3:30", "3:15", "2:30", "3:45"], 0.3),
]]

# (matn, qiyinlik, [(savol, variantlar)])
_MATNLAR = [
    ("اسمي خالد. أنا طالب في جامعة طشقند. أدرس اللغة العربية واللغة الإنجليزية. أسكن مع عائلتي في بيت صغير قريب من الجامعة.", -0.6, [
        ("Xolid qayerda o‘qiydi?", ["Toshkent universitetida", "maktabda", "til kursida", "kollejda"]),
        ("Xolid kim bilan yashaydi?", ["oilasi bilan", "do‘stlari bilan", "yolg‘iz", "buvisi bilan"]),
        ("Xolidning uyi qanday?", ["kichik va universitetga yaqin", "katta va universitetga yaqin", "kichik va universitetdan uzoq", "katta va universitetdan uzoq"])]),
    ("تستيقظ مريم في الساعة السادسة صباحاً. تشرب الشاي وتأكل الخبز والجبن، ثم تذهب إلى المدرسة بالحافلة. بعد المدرسة تساعد أمها في المطبخ.", -0.4, [
        ("Maryam soat nechada uyg‘onadi?", ["6 da", "5 da", "7 da", "8 da"]),
        ("Maryam maktabga nimada boradi?", ["avtobusda", "mashinada", "piyoda", "velosipedda"]),
        ("Maryam maktabdan keyin nima qiladi?", ["oshxonada onasiga yordam beradi", "do‘stlari bilan o‘ynaydi", "uxlaydi", "bozorga boradi"])]),
    ("ذهب أحمد أمس إلى السوق. اشترى كيلو من التفاح وكيلوين من البطاطس. دفع عشرين ألف سوم، ثم رجع إلى البيت ماشياً.", 0.0, [
        ("Ahmad qancha kartoshka oldi?", ["2 kilo", "1 kilo", "3 kilo", "20 kilo"]),
        ("Ahmad qancha pul to‘ladi?", ["20 ming so‘m", "12 ming so‘m", "10 ming so‘m", "200 ming so‘m"]),
        ("Ahmad uyga qanday qaytdi?", ["piyoda", "avtobusda", "taksida", "velosipedda"])]),
    ("الجو اليوم حار جداً، ودرجة الحرارة أربعون. لذلك لا يلعب الأولاد في الشارع، بل يسبحون في المسبح.", 0.1, [
        ("Bugun havo qanday?", ["juda issiq", "sovuq", "yomg‘irli", "shamolli"]),
        ("Bolalar nega ko‘chada o‘ynamayapti?", ["havo juda issiq", "dars bor", "kech bo‘lgan", "yomg‘ir yog‘yapti"]),
        ("Bolalar hozir nima qilyapti?", ["basseynda suzyapti", "futbol o‘ynayapti", "dars qilyapti", "uxlayapti"])]),
    ("في مدينتنا مكتبة كبيرة. تفتح أبوابها من الساعة التاسعة صباحاً حتى الساعة السابعة مساءً، ولكنها مغلقة يوم الجمعة. القراءة فيها مجانية.", 0.2, [
        ("Kutubxona kechqurun soat nechagacha ochiq?", ["7 gacha", "9 gacha", "6 gacha", "8 gacha"]),
        ("Kutubxona qaysi kuni yopiq?", ["juma", "shanba", "yakshanba", "dushanba"]),
        ("Kutubxonada o‘qish uchun qancha to‘lanadi?", ["hech qancha, bepul", "kuniga 9 ming so‘m", "faqat kattalar to‘laydi", "matnda aytilmagan"])]),
    ("جدي عمره سبعون سنة، وكان طبيباً. الآن لا يعمل، ولكنه يزرع الورد في الحديقة ويقرأ الجريدة كل صباح.", 0.0, [
        ("Bobo ilgari kim bo‘lib ishlagan?", ["shifokor", "o‘qituvchi", "bog‘bon", "jurnalist"]),
        ("Bobo necha yoshda?", ["70", "60", "17", "80"]),
        ("Bobo har kuni ertalab nima qiladi?", ["gazeta o‘qiydi", "bozorga boradi", "yuguradi", "ishga boradi"])]),
    ("وصلت الطائرة إلى القاهرة في الساعة العاشرة ليلاً، متأخرة ساعتين بسبب المطر. أخذنا سيارة أجرة إلى الفندق.", 0.6, [
        ("Samolyot aslida soat nechada yetib kelishi kerak edi?", ["20:00 da", "22:00 da", "24:00 da", "21:00 da"]),
        ("Samolyot nega kechikdi?", ["yomg‘ir sababli", "buzilgani uchun", "tuman sababli", "yo‘lovchi kechikkani uchun"]),
        ("Mehmonxonaga nimada borishdi?", ["taksida", "avtobusda", "metroda", "piyoda"])]),
    ("يحب سعيد كرة القدم، ويلعب مع أصدقائه كل يوم سبت. أما أخوه يوسف فيحب القراءة ولا يحب الرياضة.", 0.1, [
        ("Said futbolni qaysi kuni o‘ynaydi?", ["shanba", "juma", "yakshanba", "har kuni"]),
        ("Yusuf nimani yaxshi ko‘radi?", ["kitob o‘qishni", "futbolni", "suzishni", "musiqani"]),
        ("Yusuf Saidga kim bo‘ladi?", ["aka yoki uka", "do‘st", "ota", "murabbiy"])]),
    ("مطعم النيل: نقدم الطعام العربي من الظهر حتى منتصف الليل. خصم عشرين بالمئة للطلاب. التوصيل إلى البيت مجاني.", 0.5, [
        ("Restoran kimlarga chegirma qiladi?", ["talabalarga", "bolalarga", "keksalarga", "hamma mijozga"]),
        ("Uyga yetkazib berish qancha turadi?", ["bepul", "20 foiz qimmat", "faqat kechasi pullik", "matnda aytilmagan"]),
        ("Restoran qachongacha ishlaydi?", ["yarim tungacha", "tushgacha", "kechki 8 gacha", "ertalabgacha"])]),
    ("كانت سارة مريضة أمس فلم تذهب إلى العمل. زارت الطبيب وأعطاها دواءً، واليوم تشعر بتحسن.", 0.4, [
        ("Sora kecha nega ishga bormadi?", ["kasal edi", "dam olish kuni edi", "sayohatda edi", "kech uyg‘ondi"]),
        ("Shifokor Soraga nima berdi?", ["dori", "kitob", "ta’til", "suv"]),
        ("Sora bugun o‘zini qanday his qilyapti?", ["yaxshiroq", "yomonroq", "kechagidek", "matnda aytilmagan"])]),
    ("تعلم اللغة ليس سهلاً، ولكنه ممكن. احفظ خمس كلمات كل يوم، واستمع إلى العربية، ولا تخف من الخطأ.", 0.6, [
        ("Muallif kuniga nechta so‘z yodlashni maslahat beradi?", ["5 ta", "3 ta", "10 ta", "15 ta"]),
        ("Muallif xato haqida nima deydi?", ["xatodan qo‘rqmang", "xato qilmang", "xatoni yozib boring", "xato uchun kechirim so‘rang"]),
        ("Muallif til o‘rganish haqida qanday fikrda?", ["oson emas, lekin mumkin", "juda oson", "imkonsiz", "faqat bolalar o‘rgana oladi"])]),
    ("سمرقند مدينة قديمة ومشهورة في أوزبكستان. يزورها آلاف السياح كل سنة ليشاهدوا ساحة ريجستان ويشتروا الخبز السمرقندي.", 0.3, [
        ("Matnda Samarqand qanday shahar deyilgan?", ["qadimiy va mashhur", "yangi va katta", "kichik va tinch", "zamonaviy va qimmat"]),
        ("Sayyohlar Samarqandda nimani ko‘rgani keladi?", ["Registon maydonini", "dengizni", "yangi stadionni", "tog‘larni"]),
        ("Sayyohlar nima sotib oladi?", ["Samarqand nonini", "gilam", "meva", "kitob"])]),
]

ARAB_TILI = _GRAMMATIKA + _LEKSIKA + [("O‘qib tushunish", f"{savol}\n{matn}", variantlar, d) for matn, d, ls in _MATNLAR for savol, variantlar in ls]
