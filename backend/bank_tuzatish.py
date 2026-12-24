"""
Savollar bankiga kiritilgan tuzatishlar: yangi bazaga to‘g‘ri matn bank_*.py dan tushadi, ishlab turgan saytga esa
main.migrate_bank_fixes orqali bir marta qo‘llanadi.

TAHRIR  — ma’nosi o‘zgarmagan savol: matn yoki xato variant joyida tuzatiladi, to‘g‘ri javob harfi o‘zgarmaydi.
ALMASH  — bitta imtihonga birga tushishi mumkin bo‘lgan takror savol: eskisi arxivga o‘tadi (eski natijalar uchun),
          o‘rniga bankdagi yangi savol qo‘shiladi.
"""

# (fan, eski savol, yangi savol, {eski variant: yangi variant})
TAHRIR = [
    ("Ona tili", "Qaysi so‘z boshqa tildan o‘zlashgan?", None, {"non": "yer"}),      # «non» ham fors-tojikchadan o‘zlashgan
    ("Kimyo", "Sun’iy kauchuk qaysi moddaning polimerlanishidan olinadi?",
     "Sintetik kauchuk qaysi moddaning polimerlanishidan olinadi?", {}),
    ("Kimyo", "Natriy xlorid suvdagi eritmasi elektroliz qilinganda katodda nima ajralib chiqadi?",
     "Natriy xloridning suvdagi eritmasi elektroliz qilinganda katodda nima ajralib chiqadi?", {}),
    ("Biologiya", "IV qon guruhiga ega odamning genotipi qanday?", None, {"i⁰i⁰": "I⁰I⁰"}),
    ("Biologiya", "Urug‘lanishdan keyin tuguncha devoridan nima hosil bo‘ladi?", None,
     {"mevaning qobig‘i (mevaqat)": "mevaning qobig‘i (perikarp)"}),
    ("Tarix", "Qoraxoniylar davrida yaratilgan «Qutadg‘u bilig» asarining muallifi kim?", None,
     {"Abu Nasr Forobiy": "Abu Nasr Farobiy"}),
    ("Matematika", "3,(6) davriy kasrni oddiy kasrga aylantiring.", None, {"36/10": "7/2"}),      # 36/10 = 18/5 edi
]

# (fan, eski savol, yangi savol)
ALMASH = [
    ("Kimyo", "Kislotali oksidni toping.", "Amfoter oksidni toping."),
    ("Kimyo", "Sanoatda ammiak qaysi oddiy moddalardan sintez qilinadi?",
     "Nitrat kislota ishlab chiqarishning birinchi bosqichida ammiak platina katalizatori ishtirokida nimagacha oksidlanadi?"),
    ("Kimyo", "Karbonat angidrid gazi ohakli suv orqali o‘tkazilsa, avval nima kuzatiladi?",
     "Mis(II) sulfat eritmasiga ishqor qo‘shilsa, qanday rangli cho‘kma hosil bo‘ladi?"),
    ("Biologiya", "Qon ivishida ishtirok etadigan qon tanachalari qaysi?", "Qon plazmasining asosiy qismini nima tashkil qiladi?"),
    ("Ingliz tili", "I'm looking forward ___ you.", "Would you mind ___ the window?"),
    ("Ingliz tili", "She asked me where ___.", "Tom said that he ___ the film the day before."),
    ("Ingliz tili", "You ___ smoke here. It is forbidden.", "You look ill. You ___ see a doctor."),
    ("Ingliz tili", "I wish I ___ harder when I was at school.", "I wish I ___ speak French, but I can't."),
    ("Ingliz tili", "Hardly ___ the room when the phone rang.", "Never ___ such a beautiful sunset."),
    ("Tarix", "Qo‘qon xonlaridan qaysi biri «Amiriy» taxallusi bilan she’rlar yozgan?",
     "1842-yilda Buxoro amiri Nasrullo buyrug‘i bilan qatl etilgan qo‘qonlik shoira kim?"),
    ("Tarix", "1917-yil noyabrda Turkiston Muxtoriyati qaysi shaharda e’lon qilingan?",
     "O‘zbekistonda «paxta ishi» deb atalgan qatag‘on kampaniyasi qaysi yillarda o‘tkazilgan?"),
    ("Fizika", "Yerdan tik yuqoriga 20 m/s tezlik bilan otilgan jism qanday eng katta balandlikka ko‘tariladi? (havo qarshiligi yo‘q)",
     "Tinch holatdan tekis tezlanuvchan harakatlana boshlagan jism 4 s da 32 m yo‘l bosdi. Uning tezlanishini toping."),
    ("Fizika", "Gorizontal sirtda sirpanayotgan 10 kg massali jismga ta’sir etuvchi ishqalanish kuchini toping. (μ = 0,2)",
     "Massasi 2 kg bo‘lgan jism 4 m radiusli aylana bo‘ylab 6 m/s tezlikda tekis harakatlanmoqda. Markazga intilma kuchni toping."),
]

# 2-tuzatish (bank_fix_v2): faqat matni aniqlashtirilgan savollar (fan, eski, yangi)
MATN = [
    ("Matematika", "Markaziy burchak 140°. Shu yoyga tiralgan ichki chizilgan burchakni toping.",
     "Aylanada markaziy burchak 140° ga teng. Shu burchak tiralgan yoyga tiralgan ichki chizilgan burchakni toping."),
    ("Matematika", "Aylanaga ichki chizilgan burchak 35° ga teng. Shu yoyga tiralgan markaziy burchakni toping.",
     "Aylanaga ichki chizilgan burchak 35° ga teng. Shu burchak tiralgan yoyga mos markaziy burchakni toping."),
    ("Matematika", "Otasi 36 yoshda, o‘g‘li 8 yoshda. Necha yildan keyin otasi o‘g‘lidan 3 marta katta bo‘ladi?",
     "Ota 36 yoshda, o‘g‘li 8 yoshda. Necha yildan keyin otaning yoshi o‘g‘lining yoshidan 3 marta katta bo‘ladi?"),
]
