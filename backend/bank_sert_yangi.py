"""
Milliy sertifikat uslubidagi yopiq savollar: Huquqshunoslik (64 ta, ya’ni ikki imtihonlik) va Geografiya (pool='cert').

Savol turlari BMBA e’lon qilgan namunaviy testdagidek: bir nechta fikrdan to‘g‘risini tanlash, moslashtirish, vaziyat, matn bo‘yicha aniqlash.
Savollarning o‘zi namunadan ko‘chirilmagan. Huquq savollari lex.uz dagi amaldagi matndan tuzilgan (2026-yil dekabr); qonun o‘zgarsa, yangilash kerak.
Har bir yozuv: (mavzu, savol, [TO‘G‘RI javob, xato, xato, xato], qiyinlik).
"""

import bank_sert_aniq
import bank_sert_gum

SOURCE = "DTM PRO: sertifikat uslubida"


def _t(topic: str, *items) -> list[tuple]:
    return [(topic, q, opts, d) for q, opts, d in items]


HUQUQ = [
    *_t("Davlat nazariyasi",
        ("Davlatning ichki (a) va tashqi (b) funksiyalarini aniqlang.\n1) soliqlarni undirish;\n2) boshqa davlatlar bilan diplomatik aloqalar o‘rnatish;\n"
         "3) jamoat tartibini saqlash;\n4) mamlakatni tashqi tajovuzdan himoya qilish.", ["a-1, 3; b-2, 4", "a-1, 2; b-3, 4", "a-2, 3; b-1, 4", "a-1, 4; b-2, 3"], 0.3),
        ("Jadvalning qaysi qatorlarida davlat, boshqaruv shakli va tuzilishi to‘g‘ri berilgan?\n1) Yaponiya — konstitutsiyaviy monarxiya — unitar;\n"
         "2) Hindiston — parlamentar respublika — federativ;\n3) Fransiya — respublika — federativ;\n4) Belgiya — konstitutsiyaviy monarxiya — federativ.",
         ["1, 2, 4", "1, 2, 3", "2, 3, 4", "1, 3, 4"], 0.9),
        ("Huquqiy davlat belgilarini aniqlang.\n1) qonun ustuvorligi;\n2) hokimiyatlar bo‘linishi;\n3) yagona majburiy mafkura;\n4) inson huquqlarining kafolatlanishi;\n"
         "5) sudning ijro etuvchi hokimiyatga bo‘ysunishi.", ["1, 2, 4", "1, 3, 5", "2, 4, 5", "1, 2, 3"], 0.1),
        ("Quyidagi tavsif qaysi siyosiy rejimga mos? «Bitta mafkura majburiy, davlat jamiyat hayotining hamma sohasini, jumladan shaxsiy hayotni ham nazorat qiladi, muxolifat taqiqlangan».",
         ["totalitar", "demokratik", "liberal", "avtoritar"], 0.3),
        ("Konfederatsiyaga xos belgilarni aniqlang.\n1) unga kirgan davlatlar suverenitetini saqlaydi;\n2) yagona konstitutsiya va fuqarolik bo‘lishi shart;\n"
         "3) aniq maqsad uchun shartnoma asosida tuziladi;\n4) a’zo davlat undan chiqishi mumkin.", ["1, 3, 4", "1, 2, 3", "2, 3, 4", "1, 2, 4"], 0.8),
        ("Qaysi hodisa davlat suverenitetining tashqi tomonini ifodalaydi?",
         ["davlatning xalqaro munosabatlarda mustaqil siyosat yuritishi", "davlat hokimiyatining butun hududda ustunligi", "soliqlarni faqat davlat belgilashi", "qonunlarning hamma uchun majburiyligi"], 0.5)),
    *_t("Huquq nazariyasi",
        ("«Ish beruvchi ish haqini o‘z vaqtida to‘lashi shart». Bu gap huquqiy normaning qaysi qismi?", ["dispozitsiya", "gipoteza", "sanksiya", "preambula"], 0.4),
        ("Quyidagi moddani o‘qing: «Tuhmat, ya’ni bila turib yolg‘on, boshqa bir shaxsni sharmanda qiluvchi uydirmalarni tarqatish — [bazaviy hisoblash miqdorining yigirma baravaridan "
         "oltmish baravarigacha miqdorda jarima solishga sabab bo‘ladi]». Qavs ichidagi qism normaning qaysi elementi?", ["sanksiya", "gipoteza", "dispozitsiya", "definitsiya"], 0.2),
        ("Fuqaro Karimov do‘konga 10 ta stul yetkazib berish haqida shartnoma tuzdi. Bu munosabatda Karimovning stullarni yetkazib berishi nima hisoblanadi?",
         ["yuridik majburiyat", "subyektiv huquq", "huquqiy munosabat subyekti", "yuridik voqea"], 0.4),
        ("Yuridik faktlarni guruhlang: harakat (a) va voqea (b).\n1) shartnoma tuzish;\n2) zilzila;\n3) meros qoldirish to‘g‘risida vasiyat yozish;\n4) insonning tug‘ilishi.",
         ["a-1, 3; b-2, 4", "a-1, 2; b-3, 4", "a-1, 4; b-2, 3", "a-3, 4; b-1, 2"], 0.6),
        ("Atamalar va izohlarni moslang.\n1) kvorum;\n2) senzura;\n3) diskriminatsiya.\na) bosma nashrlar mazmuni ustidan oldindan nazorat;\n"
         "b) yig‘ilish qarori haqiqiy bo‘lishi uchun zarur eng kam ishtirokchilar soni;\nc) shaxs huquqlarini jinsi, irqi yoki boshqa belgisiga qarab kamsitish.",
         ["1-b, 2-a, 3-c", "1-a, 2-b, 3-c", "1-c, 2-a, 3-b", "1-b, 2-c, 3-a"], 0.2),
        ("Huquqbuzarlik subyektiv tomonining asosiy belgisi qaysi?", ["ayb", "zarar", "sababiy bog‘lanish", "voqea joyi"], 0.6)),
    *_t("Konstitutsiya asoslari",
        ("Konstitutsiyaga ko‘ra to‘g‘ri fikrlarni aniqlang.\n1) hech qaysi mafkura davlat mafkurasi sifatida o‘rnatilishi mumkin emas;\n2) Konstitutsiya mamlakatning butun hududida to‘g‘ridan-to‘g‘ri amal qiladi;\n"
         "3) fuqarolik unga qanday asosda ega bo‘linganiga qarab har xil bo‘ladi;\n4) O‘zbekiston ijtimoiy davlat hisoblanadi.", ["1, 2, 4", "1, 2, 3", "2, 3, 4", "1, 3, 4"], 0.4),
        ("Konstitutsiyaning qaysi qoidasi qayta ko‘rib chiqilishi mumkin emas?",
         ["O‘zbekiston suveren, demokratik, huquqiy, ijtimoiy va dunyoviy davlat ekani", "Qonunchilik palatasi deputatlari soni", "Prezidentning vakolat muddati", "Senat a’zolarini saylash tartibi"], 0.8),
        ("Konstitutsiyaga o‘zgartirish qanday yo‘llar bilan kiritiladi?\n1) referendum;\n2) Prezident farmoni;\n3) palatalar a’zolari umumiy sonining kamida uchdan ikki qismi qabul qilgan konstitutsiyaviy qonun;\n4) Konstitutsiyaviy sud qarori.",
         ["1, 3", "1, 2", "3, 4", "2, 4"], 0.6),
        ("Yer haqidagi konstitutsiyaviy qoidani aniqlang.",
         ["yer umummilliy boylik, qonunda nazarda tutilgan shartlar va tartibda xususiy mulk bo‘lishi mumkin", "yer faqat davlat mulki bo‘lib, hech qachon xususiy mulk bo‘lmaydi",
          "yer cheklovsiz sotiladi va sotib olinadi", "yer faqat fuqarolar yig‘ini mulki bo‘ladi"], 0.5),
        ("Qoraqalpog‘iston Respublikasiga oid to‘g‘ri fikrlarni aniqlang.\n1) o‘z Konstitutsiyasiga ega;\n2) uning fuqarosi ayni vaqtda O‘zbekiston fuqarosi hisoblanadi;\n"
         "3) uning Konstitutsiyasi O‘zbekiston Konstitutsiyasidan ustun turadi;\n4) nizolar murosaga keltiruvchi vositalar yordamida hal etiladi.", ["1, 2, 4", "1, 2, 3", "1, 3, 4", "2, 3, 4"], 0.5)),
    *_t("Inson huquqlari",
        ("Konstitutsiyaga ko‘ra ushlangan shaxsga oid to‘g‘ri fikrlarni aniqlang.\n1) shaxs sud qarorisiz qirq sakkiz soatdan ortiq ushlab turilishi mumkin emas;\n2) qamoqqa olishga prokuror ruxsati bilan yo‘l qo‘yiladi;\n"
         "3) ushlash chog‘ida shaxsga huquqlari tushunarli tilda tushuntiriladi;\n4) advokat yordami faqat suddan boshlab beriladi.", ["1, 3", "1, 2", "2, 4", "3, 4"], 0.5),
        ("Aybsizlik prezumpsiyasiga oid NOTO‘G‘RI fikrni aniqlang.",
         ["Ayblanuvchi o‘zining aybsizligini isbotlashi shart.", "Bartaraf etib bo‘lmaydigan shubhalar ayblanuvchi foydasiga hal qilinadi.",
          "Hech kim o‘ziga va yaqin qarindoshlariga qarshi guvohlik berishga majbur emas.", "Ayblanuvchi istalgan vaqtda sukut saqlashi mumkin."], 0.3),
        ("Konstitutsiyaga ko‘ra davlat ta’limning qaysi turlarini bepul kafolatlaydi?", ["umumiy o‘rta va boshlang‘ich professional ta’lim", "faqat boshlang‘ich ta’lim", "umumiy o‘rta va oliy ta’lim", "barcha turdagi ta’lim"], 0.5),
        ("Shaxsiy (a) va ijtimoiy-iqtisodiy (b) huquqlarni ajrating.\n1) uy-joyli bo‘lish huquqi;\n2) yashash huquqi;\n3) yozishmalar sir saqlanishi;\n4) dam olish huquqi.",
         ["a-2, 3; b-1, 4", "a-1, 2; b-3, 4", "a-2, 4; b-1, 3", "a-3, 4; b-1, 2"], 0.4)),
    *_t("Davlat hokimiyati organlari",
        ("Qonunchilik palatasining mutlaq vakolatlarini aniqlang.\n1) Bosh vazir nomzodini ko‘rib chiqish va ma’qullash;\n2) Konstitutsiyaviy sudni saylash;\n3) Davlat budjeti ijrosini nazorat qilish;\n"
         "4) amnistiya to‘g‘risidagi hujjatlarni qabul qilish.", ["1, 3", "1, 2", "2, 4", "3, 4"], 0.7),
        ("Senatning mutlaq vakolatlarini aniqlang.\n1) Oliy sudni saylash;\n2) Bosh vazir nomzodini ma’qullash;\n3) Markaziy bank boshqaruvi raisini tayinlash;\n4) amnistiya to‘g‘risidagi hujjatlarni qabul qilish.",
         ["1, 3, 4", "1, 2, 3", "2, 3, 4", "1, 2, 4"], 0.7),
        ("Senat a’zolari qanday shakllanadi?",
         ["Qoraqalpog‘iston, har bir viloyat va Toshkent shahridan to‘rt kishidan saylanadi, to‘qqiz nafari Prezident tomonidan tayinlanadi", "hammasi umumxalq saylovida saylanadi",
          "hammasini Prezident tayinlaydi", "har bir viloyatdan olti kishidan saylanadi, o‘n olti nafari tayinlanadi"], 0.5),
        ("Qonunchilik tashabbusi huquqiga ega bo‘lganlarni aniqlang.\n1) Prezident;\n2) Vazirlar Mahkamasi;\n3) viloyat hokimi;\n4) Oliy sud (o‘z vakolatiga kirgan masalalarda);\n5) siyosiy partiyalar.",
         ["1, 2, 4", "1, 2, 3", "2, 4, 5", "1, 3, 5"], 0.6),
        ("Qonunning yuridik kuchga kirish bosqichlarini tartib bilan joylang.\n1) Prezident imzolaydi;\n2) Qonunchilik palatasi qabul qiladi;\n3) rasmiy e’lon qilinadi;\n4) Senat ma’qullaydi.",
         ["2, 4, 1, 3", "4, 2, 1, 3", "2, 1, 4, 3", "1, 2, 4, 3"], 0.3),
        ("Hokimlarga oid to‘g‘ri fikrlarni aniqlang.\n1) viloyat hokimini Prezident tayinlaydi;\n2) hokim bir vaqtda xalq deputatlari Kengashining raisi bo‘ladi;\n3) tuman hokimini viloyat hokimi tayinlaydi;\n"
         "4) xalq deputatlari Kengashlarining vakolat muddati yetti yil.", ["1, 3", "1, 2", "2, 4", "3, 4"], 0.7),
        ("Konstitutsiyaviy sudga oid to‘g‘ri fikrlarni aniqlang.\n1) sudyalari qayta saylanish huquqisiz o‘n yilga saylanadi;\n2) uni Qonunchilik palatasi saylaydi;\n"
         "3) hujjatlarning Konstitutsiyaga muvofiqligini ko‘radi;\n4) tarkibiga Qoraqalpog‘iston vakili kiradi.", ["1, 3, 4", "1, 2, 3", "2, 3, 4", "1, 2, 4"], 0.8),
        ("Sudyalar va sudga oid NOTO‘G‘RI fikrni aniqlang.",
         ["Sudlar faoliyati homiylar mablag‘idan ham moliyalashtiriladi.", "Sudyalar daxlsizdir.", "Hamma sudlarda ishlar ochiq ko‘riladi, yopiq majlisga faqat qonunda belgilangan hollarda yo‘l qo‘yiladi.",
          "Sudyalar muayyan ishlar bo‘yicha hisobdor bo‘lmaydi."], 0.3),
        ("Prezidentga oid to‘g‘ri fikrlarni aniqlang.\n1) davlat boshlig‘i hisoblanadi;\n2) deputat bo‘lishi mumkin;\n3) farmonlar, qarorlar va farmoyishlar chiqaradi;\n4) bir shaxs ketma-ket uch marta saylanishi mumkin.",
         ["1, 3", "1, 2", "2, 4", "3, 4"], 0.3)),
    *_t("Oila huquqi",
        ("Oila kodeksining 16-moddasiga ko‘ra qaysi holatlarda nikoh tuzishga yo‘l qo‘yilmaydi?\n1) shaxslardan biri ro‘yxatga olingan boshqa nikohda bo‘lsa;\n2) tuqqan aka-uka va opa-singillar o‘rtasida;\n"
         "3) shaxslarning millati har xil bo‘lsa;\n4) biri ruhiy kasalligi sabab sud tomonidan muomalaga layoqatsiz deb topilgan bo‘lsa.", ["1, 2, 4", "1, 2, 3", "2, 3, 4", "1, 3, 4"], 0.3),
        ("Er qaysi holatda xotinining roziligisiz nikohdan ajratish haqida ish qo‘zg‘atishga haqli emas? (Oila kodeksi, 39-modda)",
         ["xotini homilador bo‘lganda va bola tug‘ilganidan keyin bir yil mobaynida", "xotini ishsiz bo‘lganda", "nikohga hali uch yil to‘lmaganda", "bola yetti yoshga to‘lguncha"], 0.4),
        ("Nikohdan ajratishga oid to‘g‘ri fikrlarni aniqlang.\n1) voyaga yetmagan bolalari bo‘lmagan er-xotin o‘zaro rozi bo‘lsa, FHDYo organida ajratiladi;\n2) sud yarashish uchun olti oygacha muhlat berishi mumkin;\n"
         "3) sud yarashish uchun ikki yilgacha muhlat beradi;\n4) er-xotindan biri vafot etsa, nikoh sud qarori bilan tugatiladi.", ["1, 2", "1, 3", "2, 4", "3, 4"], 0.6),
        ("Ota-onalik huquqidan mahrum qilishga oid to‘g‘ri fikrni aniqlang.",
         ["Faqat sud tartibida amalga oshiriladi.", "Hokim qarori bilan amalga oshiriladi.", "Maktab ma’muriyati qarori bilan amalga oshiriladi.", "Er-xotinning yozma kelishuvi yetarli."], 0.2)),
    *_t("Fuqarolik huquqi",
        ("14 yoshdan 18 yoshgacha bo‘lganlar ota-onasining roziligisiz mustaqil qila oladigan harakatlarni aniqlang.\n1) o‘z ish haqi va stipendiyasini tasarruf etish;\n2) uy-joy sotish;\n"
         "3) o‘zi yaratgan asar muallifi huquqini amalga oshirish;\n4) qonunga muvofiq bankka omonat qo‘yish.", ["1, 3, 4", "1, 2, 3", "2, 3, 4", "1, 2, 4"], 0.5),
        ("Emansipatsiyaga oid to‘g‘ri fikrlarni aniqlang.\n1) shaxs o‘n olti yoshga to‘lgan bo‘lishi kerak;\n2) shaxs mehnat shartnomasi bo‘yicha ishlayotgan bo‘lishi mumkin;\n"
         "3) ota-ona rozi bo‘lmasa, masalani sud hal qiladi;\n4) emansipatsiyadan keyin ham shaxs yetkazgan zarar uchun ota-onasi javob beradi.", ["1, 2, 3", "1, 2, 4", "2, 3, 4", "1, 3, 4"], 0.7),
        ("Ishonchnomada muddat ko‘rsatilmagan. U berilgan kundan boshlab qancha vaqt o‘z kuchini saqlaydi? (Fuqarolik kodeksi, 139-modda)", ["bir yil", "olti oy", "uch yil", "besh yil"], 0.6),
        ("Quyidagi muddatlarni moslang.\n1) umumiy da’vo muddati;\n2) fuqaroni bedarak yo‘qolgan deb topish uchun ma’lumot bo‘lmagan muddat;\n3) ishonchnomaning eng ko‘p muddati.\na) bir yil;\nb) uch yil.",
         ["1-b, 2-a, 3-b", "1-a, 2-b, 3-b", "1-b, 2-b, 3-a", "1-a, 2-a, 3-b"], 0.7),
        ("Fuqaro spirtli ichimlikni suiiste’mol qilib, oilasini og‘ir moddiy ahvolga solib qo‘ydi. Sud unga nisbatan qanday qaror chiqarishi mumkin?",
         ["muomala layoqatini cheklash va homiylik belgilash", "muomalaga layoqatsiz deb topish va vasiylik belgilash", "huquq layoqatidan mahrum qilish", "vafot etgan deb e’lon qilish"], 0.6),
        ("O‘z-o‘zidan haqiqiy bo‘lmagan (mutlaqo haqiqiy emas) bitimni aniqlang.",
         ["huquq-tartibot asoslariga atayin qarshi maqsadda tuzilgan bitim", "og‘zaki tuzilgan mayda maishiy bitim", "yozma shaklda tuzilgan oldi-sotdi bitimi", "o‘n yetti yoshli yigitning o‘z stipendiyasiga kitob sotib olishi"], 0.5),
        ("Shaxs mulkdor bo‘lmasa-da, ko‘chmas mulkka o‘zinikidek halol, ochiq va uzluksiz egalik qilib kelgan. Necha yildan keyin u mulk huquqiga ega bo‘ladi? (Fuqarolik kodeksi, 187-modda)",
         ["15 yil", "3 yil", "5 yil", "25 yil"], 0.8),
        ("6 yoshdan 14 yoshgacha bo‘lgan bolalar mustaqil tuza oladigan bitimlarni aniqlang.\n1) mayda maishiy bitimlar;\n2) avtomobil sotib olish;\n3) notarial tasdiqlashni talab qilmaydigan tekin manfaat olish bitimlari;\n4) kredit shartnomasi.",
         ["1, 3", "1, 2", "2, 4", "3, 4"], 0.3)),
    *_t("Mehnat huquqi",
        ("Ish beruvchi mehnat shartnomasini bekor qilishdan oldin xodimni qancha oldin ogohlantiradi? Moslang.\n1) shtat qisqarganda;\n2) xodim malakasi yetarli bo‘lmaganda;\n3) xodim aybli harakat qilganda.\n"
         "a) kamida uch kun;\nb) kamida ikki hafta;\nc) kamida ikki oy.", ["1-c, 2-b, 3-a", "1-b, 2-c, 3-a", "1-c, 2-a, 3-b", "1-a, 2-b, 3-c"], 0.6),
        ("O‘quv yilidan tashqari paytda 16 yoshdan 18 yoshgacha (a) va 15 yoshdan 16 yoshgacha (b) bo‘lgan xodimlarning haftalik ish vaqti ko‘pi bilan qancha?",
         ["a-36 soat; b-24 soat", "a-40 soat; b-36 soat", "a-24 soat; b-36 soat", "a-30 soat; b-20 soat"], 0.6),
        ("Dastlabki sinovga oid to‘g‘ri fikrlarni aniqlang.\n1) oddiy xodim uchun uch oydan oshmaydi;\n2) bosh buxgalter uchun olti oygacha belgilanishi mumkin;\n3) homilador ayolga ham belgilanadi;\n"
         "4) shartnomada yozilmagan bo‘lsa, xodim sinovsiz qabul qilingan hisoblanadi.", ["1, 2, 4", "1, 2, 3", "2, 3, 4", "1, 3, 4"], 0.5),
        ("Mehnat kodeksining 312-moddasidagi intizomiy jazo choralarini aniqlang.\n1) hayfsan;\n2) jarima;\n3) ma’muriy qamoq;\n4) mehnat shartnomasini bekor qilish;\n5) navbatdagi ta’tildan mahrum qilish.",
         ["1, 2, 4", "1, 3, 5", "2, 4, 5", "1, 2, 3"], 0.4),
        ("16 yoshli Aziza maktabda o‘qiydi va o‘quv yili davomida darsdan bo‘sh vaqtda ishlaydi. Uning haftalik ish vaqti ko‘pi bilan necha soat bo‘lishi mumkin? (Mehnat kodeksi, 415-modda)",
         ["18", "12", "24", "36"], 0.9),
        ("Xodim nomuayyan muddatga tuzilgan mehnat shartnomasini o‘z tashabbusi bilan bekor qilmoqchi. Umumiy qoidaga ko‘ra u nima qilishi kerak?",
         ["ish beruvchini 14 kalendar kun oldin yozma ogohlantirishi", "ish beruvchini ikki oy oldin og‘zaki ogohlantirishi", "sudga ariza berishi", "kasaba uyushmasidan ruxsat olishi"], 0.3)),
    *_t("Ma’muriy huquq",
        ("Qaysi ma’muriy jazolar faqat asosiy jazo sifatida qo‘llaniladi? (24-modda)\n1) jarima;\n2) musodara qilish;\n3) ma’muriy qamoqqa olish;\n4) maxsus huquqdan mahrum etish.", ["1, 3", "1, 2", "2, 4", "3, 4"], 0.7),
        ("Ma’muriy qamoqqa olish umumiy qoidaga ko‘ra qancha muddatga qo‘llaniladi?", ["3 sutkadan 15 sutkagacha", "1 sutkadan 5 sutkagacha", "15 sutkadan 60 sutkagacha", "3 sutkadan 45 sutkagacha"], 0.5),
        ("Ma’muriy javobgarlikka oid to‘g‘ri fikrlarni aniqlang.\n1) umumiy qoidaga ko‘ra 16 yoshdan boshlanadi;\n2) jazo huquqbuzarlik sodir etilgan kundan boshlab besh yilgacha qo‘llanishi mumkin;\n"
         "3) bitta huquqbuzarlik uchun ham asosiy, ham qo‘shimcha jazo berilishi mumkin;\n4) ma’muriy ogohlantirish jazo turi hisoblanmaydi.", ["1, 3", "1, 2", "2, 4", "3, 4"], 0.7),
        ("Transport vositasini boshqarish huquqidan ma’muriy tartibda qancha muddatgacha mahrum qilish mumkin? (28-modda)", ["uch yilgacha", "olti oygacha", "o‘n yilgacha", "umrbod"], 0.6)),
    *_t("Jinoyat huquqi",
        ("Qasddan sodir etilgan jinoyat uchun qonunda yetti yil ozodlikdan mahrum qilish nazarda tutilgan. Bu jinoyat qaysi toifaga kiradi? (Jinoyat kodeksi, 15-modda)",
         ["og‘ir", "ijtimoiy xavfi katta bo‘lmagan", "uncha og‘ir bo‘lmagan", "o‘ta og‘ir"], 0.6),
        ("Javobgarlikka tortish muddatlarini moslang (64-modda).\n1) ijtimoiy xavfi katta bo‘lmagan jinoyat;\n2) uncha og‘ir bo‘lmagan jinoyat;\n3) og‘ir jinoyat.\na) to‘rt yil;\nb) sakkiz yil;\nc) ikki yil.",
         ["1-c, 2-a, 3-b", "1-a, 2-c, 3-b", "1-c, 2-b, 3-a", "1-b, 2-a, 3-c"], 0.7),
        ("Jazoni yengillashtiruvchi holatlarni aniqlang.\n1) aybni bo‘yniga olish;\n2) jinoyatni yosh bolaga nisbatan sodir etish;\n3) zararni ixtiyoriy bartaraf qilish;\n4) homilador ayolning jinoyat sodir etishi.",
         ["1, 3, 4", "1, 2, 3", "2, 3, 4", "1, 2, 4"], 0.2),
        ("Majburiy jamoat ishlari kimlarga nisbatan qo‘llanilmaydi? (45¹-modda)\n1) pensiya yoshiga yetganlar;\n2) homilador ayollar;\n3) ishsiz fuqarolar;\n4) harbiy xizmatchilar.", ["1, 2, 4", "1, 2, 3", "2, 3, 4", "1, 3, 4"], 0.6),
        ("Zaruriy mudofaaga oid NOTO‘G‘RI fikrni aniqlang.",
         ["Shaxs qochib qutulishi mumkin bo‘lsa, unda zaruriy mudofaa huquqi bo‘lmaydi.", "Chegaradan chiqilmagan zaruriy mudofaa jinoyat hisoblanmaydi.", "Boshqa kishini himoya qilish ham zaruriy mudofaa bo‘lishi mumkin.",
          "Zarar yetkazish maqsadida atayin hujumga undash zaruriy mudofaa emas."], 0.7),
        ("Uch kishi oldindan til biriktirib o‘g‘irlik qildi. Bu ishtirokchilikning qaysi shakli? (29-modda)", ["murakkab ishtirokchilik", "oddiy ishtirokchilik", "retsidiv", "tayyorgarlik ko‘rish"], 0.6),
        ("Shaxs jinoyatni oxiriga yetkaza olishini bilgan holda uni o‘z xohishi bilan to‘xtatdi. Bu holat qanday ataladi?", ["jinoyat sodir etishdan ixtiyoriy qaytish", "jinoyatga suiqasd", "oxirgi zarurat", "kam ahamiyatli qilmish"], 0.3),
        ("Jarima jazosi qancha miqdorda belgilanadi? (Jinoyat kodeksi, 44-modda)",
         ["bazaviy hisoblash miqdorining 5 baravaridan 600 baravarigacha", "bazaviy hisoblash miqdorining 1 baravaridan 50 baravarigacha", "bazaviy hisoblash miqdorining 100 baravaridan 1000 baravarigacha", "mahkum daromadining yarmigacha"], 0.8),
        ("Uzoq muddatli ozodlikdan mahrum qilish kimlarga tayinlanishi mumkin emas? (50-modda)\n1) ayollarga;\n2) o‘n sakkiz yoshga to‘lmasdan jinoyat qilganlarga;\n3) oliy ma’lumotli erkaklarga;\n4) oltmish yoshdan oshgan erkaklarga.",
         ["1, 2, 4", "1, 2, 3", "2, 3, 4", "1, 3, 4"], 0.5),
        ("Axloq tuzatish ishlari jazosining mazmunini aniqlang.",
         ["ish haqining 10 foizidan 30 foizigacha qismini davlat daromadiga ushlab, mehnatga majburan jalb qilish", "haq to‘lanmaydigan jamoat ishlariga jalb qilish", "uydan chiqishni cheklash", "harbiy qismga joylashtirish"], 0.6)),
    *_t("Ekologiya huquqi",
        ("Konstitutsiyaning ekologiyaga oid qoidalarini aniqlang.\n1) har kim qulay atrof-muhitga ega bo‘lish huquqiga ega;\n2) fuqarolar tabiiy muhitga ehtiyotkorona munosabatda bo‘lishga majbur;\n"
         "3) atrof-muhit holati haqidagi axborot sir tutiladi;\n4) suv va o‘simlik dunyosi umummilliy boylikdir.", ["1, 2, 4", "1, 2, 3", "2, 3, 4", "1, 3, 4"], 0.2),
        ("Mulkdor o‘z zavodidan daryoga chiqindi oqizmoqda va «mol-mulkimni xohlagancha ishlataman», demoqda. Konstitutsiyaning 66-moddasiga ko‘ra qaysi fikr to‘g‘ri?",
         ["Mol-mulkdan foydalanish atrof-muhitga zarar yetkazmasligi kerak.", "Mulkdor hech qanday cheklovsiz harakat qiladi.", "Bu masala faqat qo‘shnilar roziligiga bog‘liq.", "Zavod davlatniki bo‘lsagina cheklov qo‘llanadi."], 0.1)),
]

GEOGRAFIYA = [
    *_t("Yer va geografik qobiq",
        ("Olimlar cho‘kindi jinslarda okean mollyuskalari chig‘anoqlarini topishdi. Bu topilma nimadan dalolat beradi?", ["hudud bir vaqtlar dengiz tubi bo‘lgan", "hududda vulqon otilgan", "hudud muzlik bilan qoplangan", "hududda cho‘l bo‘lgan"], 0.0),
        ("Relyef shakllarini hosil qilgan asosiy kuch bo‘yicha guruhlang: ichki kuchlar (a), tashqi kuchlar (b).\n1) barxan;\n2) vulqon konusi;\n3) jar;\n4) burmali tog‘lar.", ["a-2, 4; b-1, 3", "a-1, 2; b-3, 4", "a-1, 4; b-2, 3", "a-3, 4; b-1, 2"], 0.3)),
    *_t("Masshtab va koordinatalar",
        ("Topografik xaritada katak tomoni 4 cm, joyda u 1 km ga teng. Xaritaning masshtabini toping.", ["1:25 000", "1:50 000", "1:100 000", "1:10 000"], 0.3),
        ("Shahar aholisining kunlik qatnovi va turar joylarning joylashuvini geografiyaning qaysi tarmog‘i o‘rganadi?", ["geourbanistika", "geomorfologiya", "iqlimshunoslik", "biogeografiya"], 0.2)),
    *_t("Okeanlar",
        ("Peru sohillarida cho‘l okean bo‘yida joylashgan. Bunga asosan nima sabab?", ["sovuq Peru oqimi", "iliq Golfstrim oqimi", "musson yomg‘irlari", "baland suv ko‘tarilishi"], 0.4),
        ("Qaysi bo‘g‘iz O‘rta dengizni Atlantika okeani bilan bog‘laydi?", ["Gibraltar", "Bosfor", "Bering", "Malakka"], -0.2),
        ("Okean suvining sho‘rligi qayerda eng yuqori bo‘ladi?", ["bug‘lanish ko‘p, yog‘in kam tropik kengliklarda", "ekvatorda", "qutb atrofida", "katta daryolar quyiladigan joyda"], 0.4)),
    *_t("Materiklar",
        ("Matnni o‘qing: «Materik deyarli butunlay muz bilan qoplangan. Doimiy aholisi yo‘q, faqat ilmiy stansiyalar bor. Eng past harorat shu yerda qayd etilgan». Gap qaysi materik haqida?", ["Antarktida", "Avstraliya", "Shimoliy Amerika", "Yevrosiyo"], -0.5),
        ("Matnni o‘qing: «Bu tabiat zonasida nam va issiq havo yil bo‘yi hukmron, daraxtlar ko‘p yarusli, tuprog‘i qizil-sariq ferrallit». Qaysi zona tasvirlangan?", ["nam ekvatorial o‘rmonlar", "savannalar", "tayga", "tundra"], 0.1),
        ("Janubiy Amerikaning g‘arbiy qirg‘og‘ida zilzilalar tez-tez bo‘lishining sababi nima?", ["litosfera plitalari to‘qnashadigan chegarada joylashgani", "qadimgi platforma ustida turgani", "yog‘in ko‘pligi", "aholining zichligi"], 0.2),
        ("Afrikaning qaysi daryosi ekvatorni ikki marta kesib o‘tadi?", ["Kongo", "Nil", "Niger", "Zambezi"], 0.3)),
    *_t("O‘rta Osiyo va O‘zbekiston tabiati",
        ("Matnni o‘qing: «Vodiy uch tomondan tog‘lar bilan o‘ralgan, g‘arbda tor yo‘lak orqali Mirzacho‘lga tutashadi. Aholisi juda zich». Qaysi hudud tasvirlangan?", ["Farg‘ona vodiysi", "Surxondaryo vodiysi", "Zarafshon vodiysi", "Quyi Amudaryo"], -0.1),
        ("O‘zbekistonda subtropik ekinlar yetishtirish uchun eng qulay hudud qaysi?", ["Surxondaryo", "Ustyurt", "Qizilqum", "Toshkent vohasi"], 0.0),
        ("Orol dengizi qurishining oqibatlarini aniqlang.\n1) iqlim keskinlashdi;\n2) tuz va chang bo‘ronlari ko‘paydi;\n3) baliqchilik rivojlandi;\n4) cho‘llanish kuchaydi.", ["1, 2, 4", "1, 2, 3", "2, 3, 4", "1, 3, 4"], 0.0),
        ("Amudaryo va Sirdaryoda bahor va yozda suv ko‘payishining asosiy sababi nima?", ["tog‘lardagi qor va muzliklarning erishi", "yozgi musson yomg‘irlari", "yer osti suvlarining kamayishi", "shamol yo‘nalishining o‘zgarishi"], 0.0)),
    *_t("O‘zbekiston iqtisodiyoti",
        ("Matnni o‘qing: «Viloyatda dunyodagi eng yirik ochiq oltin konlaridan biri, kon-metallurgiya kombinati va azot o‘g‘iti zavodi bor». Qaysi viloyat tasvirlangan?", ["Navoiy", "Xorazm", "Namangan", "Sirdaryo"], 0.0)),
    *_t("Jahon xo‘jaligi",
        ("Matnni o‘qing: «Mamlakat orollarda joylashgan, foydali qazilmasi kam, xomashyoni chetdan oladi. Avtomobil, robot va elektronika ishlab chiqarishda yetakchi». Qaysi mamlakat tasvirlangan?", ["Yaponiya", "Indoneziya", "Buyuk Britaniya", "Filippin"], -0.2),
        ("Tabiiy resurslarni guruhlang: tiklanadigan (a) va tiklanmaydigan (b).\n1) neft;\n2) o‘rmon;\n3) temir rudasi;\n4) hayvonot dunyosi.", ["a-2, 4; b-1, 3", "a-1, 2; b-3, 4", "a-1, 4; b-2, 3", "a-3, 4; b-1, 2"], -0.1),
        ("Alyuminiy zavodlari ko‘pincha yirik GES yaqinida quriladi. Buning sababi nima?", ["alyuminiy eritish ko‘p elektr energiyasi talab qiladi", "alyuminiy suvda eritiladi", "ishchi kuchi ko‘p kerak bo‘ladi", "tayyor mahsulot daryoda tashiladi"], 0.2),
        ("Qaysi mamlakatlar neft eksport qiluvchilar tashkiloti (OPEK) a’zosi?\n1) Saudiya Arabistoni;\n2) Norvegiya;\n3) Iroq;\n4) Yaponiya;\n5) Nigeriya.", ["1, 3, 5", "1, 2, 3", "2, 4, 5", "1, 4, 5"], 0.5)),
    *_t("Siyosiy xarita",
        ("Dengizga chiqish uchun kamida ikki davlat hududidan o‘tish kerak bo‘lgan mamlakatlarni aniqlang.\n1) O‘zbekiston;\n2) Mo‘g‘uliston;\n3) Lixtenshteyn;\n4) Boliviya.", ["1, 3", "1, 2", "2, 4", "3, 4"], 0.7)),
    *_t("Aholi",
        ("Matnni o‘qing: «Qishloqlardan ko‘chib kelganlar shahar chekkasida qulayliklarsiz xarob uylarda yashaydi, ish topish qiyin». Bu holat qanday ataladi?", ["soxta urbanizatsiya", "suburbanizatsiya", "aglomeratsiya", "emigratsiya"], 0.4),
        ("Tabiiy ko‘payish nimaga teng?", ["tug‘ilish va o‘lim farqiga", "tug‘ilish va migratsiya yig‘indisiga", "immigratsiya va emigratsiya farqiga", "aholi soni va maydon nisbatiga"], -0.4),
        ("Depopulyatsiya, ya’ni aholining tabiiy kamayishi qaysi guruh mamlakatlariga xos?", ["Yaponiya, Italiya, Bolgariya", "Niger, Chad, Mali", "Hindiston, Pokiston, Misr", "O‘zbekiston, Tojikiston, Afg‘oniston"], 0.3)),
]

BY_SUBJECT = {"Huquqshunoslik": HUQUQ + bank_sert_gum.HUQUQ, "Geografiya": GEOGRAFIYA, "Matematika": bank_sert_aniq.MATEMATIKA, "Fizika": bank_sert_aniq.FIZIKA,
              "Kimyo": bank_sert_aniq.KIMYO, "Biologiya": bank_sert_gum.BIOLOGIYA, "Tarix": bank_sert_gum.TARIX}


def rows():
    """(fan, mavzu, savol, variantlar, qiyinlik, pool) — bank_olimp.rows bilan bir xil."""
    return [(s, t, p, x, d, "cert") for s, items in BY_SUBJECT.items() for t, p, x, d in items]
