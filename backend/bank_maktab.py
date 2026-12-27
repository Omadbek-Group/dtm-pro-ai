"""
Prezident maktablari va Muhammad al-Xorazmiy maktabiga tayyorlov savollari (4-sinfni tugatib, 5-sinfga kiradiganlar uchun). pool='maktab'.

Savollarni platforma tuzgan, rasmiy variantlardan ko‘chirilmagan. Telegram quiziga sig‘ishi uchun savol 290, variant 100 belgidan oshmaydi.
Har bir yozuv: (mavzu, savol, [TO‘G‘RI javob, xato, xato, xato]); fan ichidagi ro‘yxat o‘rni — qiyinlik bosqichi (bank_olimp.DIFFICULTY).
Imtihonlar tuzilishi exams.MAKTAB da.
"""
SOURCE = "DTM PRO: maktabga tayyorlov"

MATEMATIKA = ([
    ("Amallar", "7 · 8 + 36 : 4 ifodaning qiymatini toping.", ["65", "23", "29", "74"]),
    ("Amallar", "1000 − 347 ayirmani toping.", ["653", "663", "753", "647"]),
    ("Geometriya", "Kvadratning perimetri 36 sm. Uning tomoni necha santimetr?", ["9", "6", "12", "18"]),
    ("Bo‘linish", "Qaysi son 4 ga qoldiqsiz bo‘linadi?", ["116", "114", "118", "122"]),
    ("O‘lchovlar", "3 soat 20 daqiqa necha daqiqa?", ["200", "320", "180", "220"]),
    ("Sonlar", "Eng katta uch xonali sondan eng kichik ikki xonali sonni ayiring.", ["989", "899", "990", "999"]),
    ("Matnli masala", "Bitta daftar 3 500 so‘m turadi. 6 ta daftar necha so‘m turadi?", ["21 000", "18 500", "24 000", "20 500"]),
    ("Kasrlar", "Qaysi kasr 1/2 ga teng?", ["4/8", "3/5", "2/6", "5/8"]),
    ("Matnli masala", "5 ta qutida jami 85 ta olma bor, hamma qutida teng. Bitta qutida nechta olma bor?", ["17", "15", "16", "19"]),
    ("Ketma-ketlik", "Ketma-ketlikni davom ettiring: 4, 9, 14, 19, …", ["24", "23", "25", "29"]),
    ("Geometriya", "To‘g‘ri to‘rtburchakning bo‘yi 12 sm, eni 7 sm. Yuzi necha kvadrat santimetr?", ["84", "38", "19", "72"]),
    ("Kasrlar", "60 sonining 3/4 qismi nechaga teng?", ["45", "40", "20", "48"]),
    ("Harakat", "Poyezd 3 soatda 240 km yurdi. Uning tezligini toping.", ["80 km/soat", "70 km/soat", "120 km/soat", "60 km/soat"]),
    ("Tenglama", "x + 48 = 125. x ni toping.", ["77", "173", "87", "73"]),
    ("O‘lchovlar", "2,5 kg necha gramm?", ["2500 g", "250 g", "25 g", "2050 g"]),
    ("O‘lchovlar", "Hozir soat 8:45. 50 daqiqadan keyin soat necha bo‘ladi?", ["9:35", "9:25", "9:45", "10:35"]),
    ("Sonlar", "Qaysi son eng katta?", ["0,7", "0,65", "0,09", "0,607"]),
    ("Geometriya", "Uchburchakning ikki burchagi 50° va 60°. Uchinchi burchagi necha gradus?", ["70°", "110°", "80°", "60°"]),
    ("Amallar", "9 · (15 − 8) − 13 ifodaning qiymatini toping.", ["50", "63", "114", "40"]),
    ("Matnli masala", "Sinfda 28 o‘quvchi bor, ularning yarmi qizlar. Qizlardan 5 nafari to‘garakka ketdi. Sinfda nechta qiz qoldi?", ["9", "14", "23", "19"]),
    ("Sonlar", "Qaysi sonda yuzlar xonasida 7 raqami turibdi?", ["5 734", "7 345", "3 475", "4 357"]),
    ("Bo‘linish", "36 va 48 sonlarining eng katta umumiy bo‘luvchisini toping.", ["12", "6", "18", "24"]),
], [
    ("Matnli masala", "1 kg olma 12 000 so‘m, 1 kg nok 18 000 so‘m. 3 kg olma va 2 kg nok uchun 100 000 so‘m berildi. Necha so‘m qaytim olinadi?", ["28 000", "72 000", "32 000", "18 000"]),
    ("Geometriya", "To‘g‘ri to‘rtburchakning perimetri 40 sm, bo‘yi enidan 4 sm uzun. Yuzini toping.", ["96 sm²", "80 sm²", "100 sm²", "84 sm²"]),
    ("Harakat", "Ikki shahar orasi 360 km. Ulardan bir vaqtda bir-biriga qarab 50 km/soat va 70 km/soat tezlikda ikki mashina yo‘lga chiqdi. Necha soatdan keyin uchrashadi?", ["3", "4", "6", "2"]),
    ("Yosh masalasi", "Otasi 38 yoshda, o‘g‘li 8 yoshda. Necha yildan keyin otasi o‘g‘lidan 3 marta katta bo‘ladi?", ["7", "5", "10", "8"]),
    ("O‘rtacha", "Besh sonning o‘rtachasi 12. To‘rttasining yig‘indisi 45 bo‘lsa, beshinchi son nechaga teng?", ["15", "12", "33", "9"]),
    ("Kasrlar", "Kitobning 2/5 qismi o‘qildi, 90 bet qoldi. Kitob necha betli?", ["150", "225", "126", "135"]),
    ("Ketma-ketlik", "Ketma-ketlikni davom ettiring: 2, 3, 5, 9, 17, …", ["33", "25", "34", "31"]),
    ("Sonlar", "Raqamlari yig‘indisi 26 bo‘lgan nechta uch xonali son bor?", ["3", "1", "2", "6"]),
    ("Ish masalasi", "6 ishchi bir ishni 8 kunda bajaradi. Xuddi shu ishni 4 ishchi necha kunda bajaradi?", ["12", "6", "10", "16"]),
    ("O‘lchovlar", "Soat har 40 daqiqada 2 daqiqa oldinga ketadi. U 9:00 da to‘g‘rilandi. Haqiqiy vaqt 13:00 bo‘lganda bu soat nechani ko‘rsatadi?", ["13:12", "12:48", "13:08", "13:20"]),
    ("Bo‘linish", "1 dan 50 gacha bo‘lgan sonlardan nechtasi 3 ga bo‘linadi, lekin 2 ga bo‘linmaydi?", ["8", "16", "9", "7"]),
    ("Matnli masala", "Arqon 5 joyidan kesildi. Nechta bo‘lak hosil bo‘ldi?", ["6", "5", "10", "4"]),
    ("Foiz", "Narxi 80 000 so‘m bo‘lgan sumka 15% arzonlashdi. Yangi narxi qancha?", ["68 000 so‘m", "65 000 so‘m", "12 000 so‘m", "72 000 so‘m"]),
    ("Geometriya", "Tomoni 10 sm bo‘lgan kvadratdan tomoni 4 sm bo‘lgan kvadrat kesib olindi. Qolgan qismining yuzini toping.", ["84 sm²", "36 sm²", "60 sm²", "96 sm²"]),
    ("Matnli masala", "Fermada tovuq va qo‘ylar bor: jami 20 ta bosh va 56 ta oyoq. Qo‘ylar nechta?", ["8", "12", "10", "14"]),
    ("Bo‘linish", "Qaysi sonni 7 ga bo‘lganda qoldiq 5 chiqadi?", ["75", "77", "80", "70"]),
    ("Yangi amal", "a ∗ b = 2 · a + b qoidasi berilgan. 3 ∗ (4 ∗ 1) ni toping.", ["15", "14", "19", "21"]),
    ("Sonlar", "0, 2, 5, 8 raqamlarining har birini bir martadan ishlatib tuzilgan eng kichik to‘rt xonali son qaysi?", ["2058", "2508", "2085", "2580"]),
    ("Kasrlar", "Sinfdagi o‘quvchilarning 3/8 qismi o‘g‘il bolalar. Qizlar 20 nafar. Sinfda jami necha o‘quvchi bor?", ["32", "28", "40", "24"]),
    ("Geometriya", "Kubning qirrasi 3 sm. Hamma yoqlari yuzlarining yig‘indisini toping.", ["54 sm²", "27 sm²", "36 sm²", "45 sm²"]),
    ("Tenglama", "O‘ylangan son 4 ga ko‘paytirilib, natijadan 18 ayirilganda 54 chiqdi. Qanday son o‘ylangan?", ["18", "9", "72", "16"]),
    ("Matnli masala", "3 ta ruchka va 2 ta daftar 19 000 so‘m, 1 ta ruchka va 2 ta daftar 11 000 so‘m turadi. Bitta daftar necha so‘m?", ["3 500", "4 000", "3 000", "5 500"]),
], [
    ("Yig‘indilar", "1 + 2 + 3 + … + 40 yig‘indisini toping.", ["820", "800", "840", "780"]),
    ("Sanash", "A dan B ga 3 ta, B dan D ga 4 ta yo‘l bor. A dan D ga B orqali borib, qaytishda o‘sha yo‘llarning birortasidan ham yurmasdan necha xil usulda qaytib kelish mumkin (borish va qaytish birga hisoblanadi)?", ["72", "144", "12", "24"]),
    ("Ish masalasi", "Birinchi quvur hovuzni 3 soatda, ikkinchisi 6 soatda to‘ldiradi. Ikkalasi birga necha soatda to‘ldiradi?", ["2", "4,5", "9", "3"]),
    ("Sonlar", "Ikki xonali sonning raqamlari yig‘indisi 10. Raqamlari o‘rni almashtirilsa, son 36 ga ortadi. Bu qaysi son?", ["37", "73", "28", "46"]),
    ("Sonlar", "Ketma-ket kelgan 5 ta natural sonning yig‘indisi 215. Eng kattasini toping.", ["45", "43", "47", "41"]),
    ("Bo‘linish", "Tomonlari 24 sm va 36 sm bo‘lgan qog‘oz qoldiqsiz eng katta bir xil kvadratlarga bo‘lindi. Nechta kvadrat chiqdi?", ["6", "12", "24", "9"]),
    ("Harakat", "Kemaning oqim bo‘yicha tezligi 28 km/soat, oqimga qarshi tezligi 20 km/soat. Daryo oqimining tezligini toping.", ["4 km/soat", "8 km/soat", "24 km/soat", "2 km/soat"]),
    ("Geometriya", "Qirrasi 4 sm bo‘lgan kub tashqaridan to‘liq bo‘yalib, qirrasi 1 sm bo‘lgan kubchalarga bo‘lindi. Nechta kubchaning birorta ham yog‘i bo‘yalmagan?", ["8", "16", "24", "27"]),
    ("Sanash", "100 dan 200 gacha bo‘lgan sonlardan nechtasining yozuvida kamida bitta 5 raqami bor?", ["19", "20", "11", "10"]),
    ("Harakat", "Poyezd turgan odam yonidan 10 soniyada, uzunligi 200 m bo‘lgan ko‘prikdan 30 soniyada to‘liq o‘tdi. Poyezdning uzunligini toping.", ["100 m", "200 m", "300 m", "150 m"]),
    ("Bo‘linish", "O‘quvchilar 4 tadan saf tortganda 3 kishi, 5 tadan saf tortganda 4 kishi ortib qoldi. Ular 30 dan ko‘p, 50 dan kam. O‘quvchilar nechta?", ["39", "34", "43", "49"]),
    ("Kasrlar", "Aziz birinchi kuni kitobning 1/3 qismini, ikkinchi kuni qolganining yarmini o‘qidi. Shunda 40 bet qoldi. Kitob necha betli?", ["120", "80", "160", "240"]),
    ("Sanash", "2, 3, 5 raqamlaridan nechta uch xonali juft son tuzish mumkin? Raqamlar takrorlanishi mumkin.", ["9", "27", "6", "18"]),
    ("Matnli masala", "Ikki sonning yig‘indisi 84, biri ikkinchisidan 3 marta katta. Ularning ayirmasini toping.", ["42", "21", "28", "56"]),
    ("Geometriya", "Soat 4:00 da soat va daqiqa millari orasidagi kichik burchak necha gradus?", ["120°", "90°", "100°", "150°"]),
    ("Geometriya", "Bo‘yi 8 m, eni 5 m bo‘lgan bog‘ atrofiga, tashqi tomondan, eni 1 m yo‘lak qilindi. Yo‘lakning yuzini toping (burchaklari ham kiradi).", ["30 m²", "26 m²", "28 m²", "14 m²"]),
    ("Matnli masala", "Do‘konda har 5 ta sotib olingan shokoladga 1 tasi tekin beriladi. Bittasi 6 000 so‘m. 20 ta shokoladli bo‘lish uchun kamida necha so‘m kerak?", ["102 000", "100 000", "120 000", "96 000"]),
    ("Bo‘linish", "12 ga ham, 18 ga ham bo‘linadigan eng kichik uch xonali sonni toping.", ["108", "216", "144", "180"]),
    ("Dirixle prinsipi", "Qutida 4 ta oq, 5 ta qora, 3 ta yashil shar bor. Bir xil rangli ikkita shar albatta chiqishi uchun qaramasdan kamida nechta shar olish kerak?", ["4", "3", "6", "2"]),
    ("Matnli masala", "Xonada 3 oyoqli va 4 oyoqli stullar bor: jami 10 ta stul va 34 ta oyoq. 4 oyoqlilari nechta?", ["4", "6", "5", "3"]),
    ("Kasrlar", "1/2 + 1/4 + 1/8 + 1/16 yig‘indisini toping.", ["15/16", "4/30", "7/8", "1"]),
    ("Nisbat", "Uch do‘st 90 000 so‘mni 2 : 3 : 4 nisbatda bo‘lib oldi. Eng ko‘p olgani necha so‘m oldi?", ["40 000", "30 000", "45 000", "36 000"]),
])

MANTIQ = ([], [
    ("Xulosa", "Hamma mushuklar sutni yaxshi ko‘radi. Momiq mushuk. Qaysi xulosa to‘g‘ri?", ["Momiq sutni yaxshi ko‘radi", "Sutni yaxshi ko‘rganlarning hammasi mushuk", "Momiq sutni yoqtirmaydi", "Hamma hayvon sutni yaxshi ko‘radi"]),
    ("Tartiblash", "Ali Validan baland, Vali Sardordan baland. Kim eng past?", ["Sardor", "Vali", "Ali", "Aniqlab bo‘lmaydi"]),
    ("Taqvim", "Bugun chorshanba. 100 kundan keyin haftaning qaysi kuni bo‘ladi?", ["juma", "payshanba", "shanba", "chorshanba"]),
    ("Mulohaza", "3 ta tovuq 3 kunda 3 ta tuxum qo‘yadi. Shu tezlikda 6 ta tovuq 6 kunda nechta tuxum qo‘yadi?", ["12", "6", "18", "36"]),
    ("Ketma-ketlik", "Ketma-ketlikni davom ettiring: 1, 1, 2, 3, 5, 8, …", ["13", "11", "12", "16"]),
    ("Guruhlash", "Qaysi so‘z boshqalariga o‘xshamaydi?", ["sabzi", "olma", "nok", "shaftoli"]),
    ("O‘xshatish", "Shifokor kasalxonada ishlaydi. O‘qituvchi-chi?", ["maktabda", "kitobda", "darsda", "doskada"]),
    ("Rost va yolg‘on", "Uch qutining bittasida sovg‘a bor. 1-quti: «Sovg‘a shu yerda». 2-quti: «Sovg‘a bu yerda emas». 3-quti: «Sovg‘a 1-qutida emas». Yozuvlarning faqat bittasi rost. Sovg‘a qayerda?", ["2-qutida", "1-qutida", "3-qutida", "aniqlab bo‘lmaydi"]),
    ("Diqqat", "Anvarning otasida uch o‘g‘il bor. Ikkitasining ismi Akmal va Aziz. Uchinchisining ismi nima?", ["Anvar", "Abdulla", "Akrom", "aniqlab bo‘lmaydi"]),
    ("Tartiblash", "5 kishi bir qatorda. Lola o‘rtada, Bobur uning o‘ng yonida, Nodir eng chapda, Kamol Boburning o‘ng yonida. Sevara chapdan nechanchi o‘rinda?", ["2-o‘rinda", "3-o‘rinda", "4-o‘rinda", "5-o‘rinda"]),
    ("Xulosa", "«Yomg‘ir yog‘sa, yer ho‘l bo‘ladi» degan gap rost. Yer quruq. Qaysi xulosa to‘g‘ri?", ["Yomg‘ir yog‘magan", "Yomg‘ir yog‘gan", "Yomg‘ir endi yog‘adi", "Xulosa chiqarib bo‘lmaydi"]),
    ("Xulosa", "Ba’zi sportchilar shaxmat o‘ynaydi. Shaxmat o‘ynaydiganlarning hammasi kitob o‘qiydi. Qaysi xulosa albatta to‘g‘ri?", ["Ba’zi sportchilar kitob o‘qiydi", "Hamma sportchilar kitob o‘qiydi", "Kitob o‘qiydiganlarning hammasi sportchi", "Sportchilar kitob o‘qimaydi"]),
    ("Fazoviy tasavvur", "Raqamsiz devor soati 3:00 ni ko‘rsatyapti. Uning ko‘zgudagi aksi qaysi vaqtga o‘xshaydi?", ["9:00", "3:00", "6:00", "12:15"]),
    ("Mulohaza", "1-qavatdan 3-qavatgacha 40 ta zina bor. 1-qavatdan 6-qavatgacha nechta zina bor? Qavatlar orasi bir xil.", ["100", "80", "120", "240"]),
    ("Mulohaza", "Yo‘l bo‘yida har 10 metrda bittadan daraxt ekilgan. 1-daraxtdan 10-daraxtgacha necha metr?", ["90 m", "100 m", "110 m", "80 m"]),
    ("Diqqat", "10 ta sham yonib turgan edi, 3 tasi o‘chirildi. Qolganlari oxirigacha yonib tugadi. Nechta sham qoldi?", ["3", "7", "0", "10"]),
    ("Ketma-ketlik", "Ketma-ketlikni davom ettiring: 81, 27, 9, 3, …", ["1", "0", "2", "6"]),
    ("Guruhlash", "16, 25, 36, 48, 64 sonlaridan qaysi biri boshqalariga o‘xshamaydi?", ["48", "25", "36", "64"]),
    ("Mulohaza", "Yog‘ochni 4 bo‘lakka arralashga 12 daqiqa ketdi. Xuddi shunday yog‘ochni 6 bo‘lakka arralashga necha daqiqa ketadi?", ["20", "18", "24", "16"]),
    ("Mulohaza", "Aka va ukaning yoshlari yig‘indisi 14. Akasi ukasidan 4 yosh katta. Ukasi necha yoshda?", ["5", "9", "4", "10"]),
    ("Taqvim", "Nargiza seshanbadan ikki kun keyin tug‘ilgan. U haftaning qaysi kuni tug‘ilgan?", ["payshanba", "chorshanba", "juma", "dushanba"]),
    ("Tartiblash", "To‘rt do‘st yugurdi. Sardor Jasurdan oldin, lekin Bekdan keyin keldi. Otabek Jasurdan keyin keldi. Kim birinchi keldi?", ["Bek", "Sardor", "Jasur", "Otabek"]),
    ("Mulohaza", "Qorong‘i xonada 6 ta oq va 6 ta qora paypoq bor. Bir xil rangli bir juft albatta chiqishi uchun kamida nechtasini olish kerak?", ["3", "2", "7", "6"]),
    ("Yangi amal", "2 ∆ 3 = 10, 4 ∆ 1 = 10, 5 ∆ 2 = 14. Shu qoida bo‘yicha 6 ∆ 3 nechaga teng?", ["18", "20", "16", "9"]),
    ("Rost va yolg‘on", "«Hamma o‘quvchi uy vazifasini bajardi» degan gap yolg‘on. Qaysi gap albatta rost?", ["Kamida bitta o‘quvchi vazifani bajarmadi", "Hech kim vazifani bajarmadi", "Faqat bitta o‘quvchi vazifani bajardi", "Ko‘pchilik vazifani bajarmadi"]),
    ("Mulohaza", "Ali, Bek va Doniyorning biri futbol, biri suzish, biri kurash bilan shug‘ullanadi. Ali futbolchi ham, suzuvchi ham emas. Bek suzmaydi. Doniyor nima bilan shug‘ullanadi?", ["suzish", "futbol", "kurash", "aniqlab bo‘lmaydi"]),
    ("Ma’lumot tahlili", "Kutubxonada dushanba kuni 12 ta, seshanba 18 ta, chorshanba 24 ta kitob berildi. Shu tartib saqlansa, juma kuni nechta kitob beriladi?", ["36", "30", "42", "28"]),
    ("Tarozi", "1 ta tarvuz 2 ta qovundek, 1 ta qovun 6 ta olmadek og‘ir. 1 ta tarvuz nechta olmadek og‘ir?", ["12", "8", "3", "6"]),
    ("Optimal reja", "Dehqon bo‘ri, echki va karamni daryodan bittadan olib o‘tadi. Usiz echki bo‘ri bilan ham, karam bilan ham qolmasligi kerak. Avval nimani olib o‘tadi?", ["echkini", "bo‘rini", "karamni", "farqi yo‘q"]),
    ("Taqvim", "Kecha «ertaga yakshanba» degan gap rost edi. Bugun qaysi kun?", ["yakshanba", "shanba", "dushanba", "juma"]),
    ("Fazoviy tasavvur", "Qog‘oz ikki marta teng buklandi, so‘ng hamma qavatidan o‘tadigan bitta teshik ochildi. Qog‘oz yoyilganda nechta teshik bo‘ladi?", ["4", "2", "3", "8"]),
    ("Rost va yolg‘on", "Bir bola faqat rost, ikkinchisi faqat yolg‘on gapiradi. Ulardan biri: «Ikkalamiz ham yolg‘onchimiz», dedi. U kim?", ["yolg‘onchi", "rostgo‘y", "aniqlab bo‘lmaydi", "ikkalasi ham rostgo‘y"]),
])

_NODIRA = "«Nodira gets up at 6:30. She feeds her cat, then has breakfast. Her school starts at 8:00, and she walks there in fifteen minutes.» "
_LIBRARY = "«The library is open from Monday to Saturday. On weekdays it closes at six, but on Saturday it closes at two. You can borrow three books for two weeks.» "
_CAMEL = "«Camels can live for many days without water. Their humps store fat, not water. Long eyelashes keep sand out of their eyes.» "
_LEO = "«Dear Sam, I'm sorry I can't come to your party on Friday. My grandmother is visiting us. Can we meet on Sunday instead? Your friend, Leo» "
_KITE = "«Maya wanted to buy a red kite, but the shop had only blue and green ones. She chose the green one because the blue one was too expensive.» "
_BEES = "«Bees visit flowers to collect nectar. While they do this, they carry pollen from one flower to another. Without this, many plants could not make fruit.» "
_BUS = "«The bus leaves at 9:10 and takes forty minutes to get to the museum. The museum opens at ten.» "

INGLIZ = ([
    ("Grammar", "She ___ to school every day.", ["goes", "go", "going", "gone"]),
    ("Grammar", "There ___ two books on the table.", ["are", "is", "am", "be"]),
    ("Grammar", "I ___ my homework yesterday.", ["did", "do", "done", "does"]),
    ("Grammar", "This bag is ___ than that one.", ["heavier", "heavy", "heaviest", "more heavy"]),
    ("Grammar", "We ___ football when it started to rain.", ["were playing", "are playing", "play", "was playing"]),
    ("Grammar", "How ___ water do you drink every day?", ["much", "many", "few", "any"]),
    ("Grammar", "My brother can ___ very fast.", ["run", "runs", "running", "to run"]),
    ("Grammar", "Look! The baby ___.", ["is sleeping", "sleeps", "slept", "sleep"]),
    ("Grammar", "I have never ___ to London.", ["been", "be", "was", "being"]),
    ("Grammar", "He is ___ tallest boy in the class.", ["the", "a", "an", "most"]),
    ("Grammar", "They live ___ Tashkent.", ["in", "on", "at", "to"]),
    ("Grammar", "My birthday is ___ 5 May.", ["on", "in", "at", "of"]),
    ("Grammar", "You ___ wear a helmet when you ride a bike. It's the rule.", ["must", "mustn't", "needn't", "might"]),
    ("Grammar", "If it rains tomorrow, we ___ at home.", ["will stay", "stayed", "would stay", "staying"]),
    ("Grammar", "Whose pencil is this? It's ___.", ["mine", "my", "me", "I"]),
    ("Grammar", "She doesn't like coffee, ___ she likes tea.", ["but", "because", "so", "or"]),
    ("Grammar", "The children enjoy ___ in the park.", ["playing", "play", "to play", "played"]),
    ("Grammar", "There isn't ___ milk in the fridge.", ["any", "some", "many", "a"]),
    ("Grammar", "What ___ you do last weekend?", ["did", "do", "does", "are"]),
    ("Vocabulary", "An ___ is a very big grey animal with a long nose.", ["elephant", "eagle", "ant", "octopus"]),
    ("Vocabulary", "The plural of 'child' is ___.", ["children", "childs", "childrens", "childes"]),
    ("Vocabulary", "My father is a pilot. He ___ planes.", ["flies", "drives", "rides", "sails"]),
    ("Vocabulary", "Choose the opposite of 'cheap'.", ["expensive", "easy", "empty", "early"]),
    ("Grammar", "We go to school ___ foot.", ["on", "by", "with", "in"]),
    ("Grammar", "Tom ___ his leg, so he can't play today.", ["has broken", "breaks", "is breaking", "broken"]),
    ("Grammar", "I was ___ tired that I fell asleep at once.", ["so", "such", "very", "too"]),
    ("Grammar", "The letter ___ by Anna last week.", ["was written", "wrote", "is written", "has written"]),
    ("Grammar", "He asked me where ___.", ["I lived", "did I live", "do I live", "live I"]),
    ("Grammar", "This is the girl ___ won the race.", ["who", "which", "where", "whose"]),
    ("Grammar", "I can't drive a car. I'm not ___.", ["old enough", "enough old", "too old", "so old"]),
    ("Grammar", "Take an umbrella. It ___ rain later.", ["might", "should to", "need", "must to"]),
    ("Grammar", "She speaks English very ___.", ["well", "good", "nice", "better"]),
    ("Grammar", "Let's ___ to the cinema.", ["go", "going", "to go", "goes"]),
    ("Grammar", "The sun ___ in the east.", ["rises", "rise", "rising", "risen"]),
    ("Grammar", "You are Aziz's sister, ___?", ["aren't you", "isn't it", "don't you", "isn't she"]),
    ("Grammar", "___ do you brush your teeth? Twice a day.", ["How often", "How long", "How many", "How far"]),
], [
    ("Reading", _NODIRA + "What does Nodira do before breakfast?", ["She feeds her cat", "She walks to school", "She goes to bed", "She starts school"]),
    ("Reading", _NODIRA + "How does Nodira get to school?", ["On foot", "By bus", "By car", "By bike"]),
    ("Reading", _LIBRARY + "When can't you visit the library?", ["On Sunday", "On Monday", "On Saturday morning", "On Friday at five"]),
    ("Reading", _LIBRARY + "How many books can you borrow?", ["Three", "Two", "Six", "One"]),
    ("Reading", _CAMEL + "What is in a camel's hump?", ["Fat", "Water", "Sand", "Fat and water"]),
    ("Reading", _CAMEL + "What do long eyelashes do?", ["They protect the eyes from sand", "They store water", "They help camels see at night", "They keep camels warm"]),
    ("Reading", _LEO + "Why can't Leo come to the party?", ["His grandmother is visiting", "He is ill", "He is on holiday", "He doesn't like parties"]),
    ("Reading", _LEO + "What does Leo want to do?", ["Meet Sam on Sunday", "Have a party at home", "Visit Sam's grandmother", "Come late on Friday"]),
    ("Reading", _KITE + "Which kite did Maya buy?", ["The green one", "The red one", "The blue one", "She didn't buy a kite"]),
    ("Reading", _KITE + "Why didn't she buy a red kite?", ["The shop didn't have one", "It was too expensive", "She doesn't like red", "It was too small"]),
    ("Reading", _BEES + "Why are bees important for plants?", ["They carry pollen", "They eat the leaves", "They bring water", "They open the flowers"]),
    ("Reading", _BEES + "What do bees collect from flowers?", ["Nectar", "Fruit", "Water", "Seeds"]),
    ("Reading", _BUS + "When does the bus get to the museum?", ["At 9:50", "At 9:40", "At 10:00", "At 10:10"]),
    ("Reading", _BUS + "How long must the passengers wait for the museum to open?", ["Ten minutes", "Forty minutes", "Twenty minutes", "One hour"]),
])

BY_SUBJECT = {"Matematika": MATEMATIKA, "Mantiq": MANTIQ, "Ingliz tili": INGLIZ}


def rows() -> list[tuple]:
    """(fan, mavzu, savol, [to‘g‘ri, xatolar], bosqich, pool): bank_olimp.rows bilan bir xil shakl, bosqich — qiyinlik (0, 1, 2)."""
    return [(subject, topic, prompt, options, float(i), "maktab")
            for subject, stages in BY_SUBJECT.items() for i, stage in enumerate(stages) for topic, prompt, options in stage]
