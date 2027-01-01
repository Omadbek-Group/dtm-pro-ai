# DTM PRO AI — DTM mock, IELTS, Multilevel va fan mocklari platformasi

Abituriyentlar uchun imtihonga tayyorgarlik platformasi: haqiqiy formatdagi **DTM mock**, **IELTS**, **Multilevel (ingliz tili)**, **Goethe-Zertifikat A1–C1**, **HSK 1–6**, **fan sertifikati** (Milliy sertifikat tuzilishida), o‘qituvchi paneli, natija e’lon qilinadigan sana, reyting va narxlar.

> Ball va darajalar **taxminiy**. Platforma rasmiy DTM, IELTS, Multilevel yoki Milliy sertifikat natijasini bermaydi.

## Imkoniyatlar

### O‘quvchi
- **Ro‘yxatdan o‘tish / kirish** (parollar PBKDF2 bilan xeshlanadi, token orqali sessiya).
- **DTM mock** — 90 savol, 3 soat, 189 ball:

  | Blok | Savollar | Ball |
  |---|---|---|
  | Ona tili | 10 | × 1,1 |
  | Matematika | 10 | × 1,1 |
  | O‘zbekiston tarixi | 10 | × 1,1 |
  | 1-mutaxassislik fani (masalan, Kimyo) | 30 | × 3,1 |
  | 2-mutaxassislik fani (masalan, Biologiya) | 30 | × 2,1 |

- **Ikki fan testi** — ikkala mutaxassislik fanidan 60 savol, 2 soat, 156 ball, majburiy fanlarsiz.
- **Sertifikat va kirish balli** — to‘liq DTM oldidan o‘quvchi sertifikatini tanlaydi: o‘sha fandan savol berilmaydi, balli 578-son qaror bo‘yicha qo‘shiladi. Natijada umumiy ball va u qaysi universitet yo‘nalishlariga yetishi ko‘rinadi (`backend/otish.py`). Sertifikat haqiqiyligi tekshirilmaydi.
- **Do‘stni bellashuvga chorlash** — do‘st aynan o‘sha savollarni ishlaydi, natijalar yonma-yon chiqadi (`backend/duel.py`).
- **Multilevel** (oldingi «CEFR mock», ichki nomi `cefr`) — Listening + Reading + **Writing** (Task 1.1 norasmiy xat ~50 so‘z, Task 1.2 rasmiy xat 120–150 so‘z, Task 2 insho 180–200 so‘z). Ko‘nikmalar teng ulushda, natija 75 ballik shkalada: B1 ≥ 38, B2 ≥ 51, C1 ≥ 65, undan past — «B1 dan past». Writing = 0,2·1.1 + 0,3·1.2 + 0,5·2; o‘qituvchi har topshiriqni 0–100 da baholaydi. Bazada matnlar bo‘lmasa — Reading · Grammar test qismi + Writing.
- **Darajali til sertifikati** (ichki nomi `daraja`) — nemis tili: Goethe A1–C1, xitoy tili: HSK 3.0 1–6. O‘quvchi avval darajani tanlaydi; bo‘limlar, savollar soni, vaqt, ball va o‘tish chegarasi `backend/daraja.py` da, savollar `backend/sert/de_*.txt`, `zh_*.txt` da, tinglash yozuvlari `backend/sert/audio/` da. Ovozlar kompyuterda yaratilgan: xitoy, koreys, ingliz va nemis (Multilevel) Qwen3-TTS, turk va arab VoxCPM2 (ikkalasi Apache-2.0), nemischa Goethe Supertonic 3 (OpenRAIL-M). Yozish va gapirishni AI baholaydi. Fan kartochkasi bosilganda ochiladigan sahifa hamma fan uchun bitta: `frontend/src/pages/Daraja.jsx` (`programs`, `CertHub`).
- **Koreys tili** — DTM savollari (`backend/bank_koreys*.py`), AI ustoz darslari va jonli suhbat; darajalar TOPIK 1–6 deb ko‘rsatiladi. Sertifikat, gapirish va yozish imtihoni hali yo‘q.
- **Arab tili** — 119 savol (`backend/bank_arab.py`), 6 ta tayyor dars (alifbo, tanishuv), talaffuz mashqi, A1–C2 mavzulari, bot quizi. Gapir arab tilini til kursi sifatida bilmaydi, shuning uchun AI ustozga fan nomi bilan beriladi. Kirish imtihonida arab tili testi borligi rasmiy hujjatdan tasdiqlanmagan; milliy sertifikati (Multilevel) agentlikda bor, saytda bunday imtihon hali yo‘q.
- **Turk tili** — 123 savol (`backend/bank_turk.py`), 6 ta tayyor dars, talaffuz mashqi, A1–C2 mavzulari, bot quizi. Arab tilidagi kabi: Gapirga fan nomi bilan beriladi, kirish imtihonida testi borligi tasdiqlanmagan, sertifikat imtihoni saytda hali yo‘q.
- **Nemis tili** — 168 DTM savoli (`backend/bank_tillar.py`, `bank_nemis.py`), 8 ta tayyor dars; sertifikat va gapirish yuqorida.
- **Fan sertifikati** (Kimyo, Biologiya, Fizika, Matematika, Ona tili, Tarix) — rasmiy tuzilishda: test, moslashtirish, ochiq savollar, Ona tilida esse, Kimyo va Biologiyada yozma masalalar (`backend/sertifikat.py`); 75 ballik natija va daraja (A+ … C). O‘qituvchi yuklagan to‘plamdan yaratilgan mock: 35 savol, 90 daqiqa. Har qismni alohida ishlasa ham bo‘ladi (`sertifikat.bolimlar`; daqiqalar rasmiy emas, umumiy vaqtdan ulush).
- **Imtihon oynasi**: server bo‘yicha taymer, javoblar avtomatik saqlanadi (sahifa yopilsa ham), savollar to‘ri, “keyinroq qaytish” belgisi, klaviatura (A–D / 1–4, ← →), vaqt tugasa avtomatik topshirish.
- **Natija tahlili**: blok bo‘yicha ball, har bir savol bo‘yicha to‘g‘ri/xato, chop etish (PDF).
- **Rejalashtirilgan mocklar**: ro‘yxatdan o‘tish → to‘lov tasdiqlanadi → belgilangan oraliqda bir marta topshirish → natija va reyting **e’lon qilingan sanada** ochiladi.
- Natijalar tarixi, dinamika grafigi, Rasch (1PL) tajriba bahosi, yozma ishlar.

### O‘qituvchi / administrator
- Boshqaruv paneli: o‘quvchilar, topshirilgan imtihonlar, zaif fanlar, eng yaxshi o‘quvchilar.
- **Natijalar**: filtr (tur, mock, ism/guruh), blok bo‘yicha batafsil, har bir ishning tahlili, **PDF, Excel, Word yuklab olish**.
- **Mock va to‘lovlar**: mock yaratish (tur, fan juftligi, boshlanish/tugash, **natija e’lon qilinadigan sana**, narx, joy), ro‘yxatdan o‘tganlar, to‘lovni tasdiqlash, reyting.
- **Yozma ishlar** va Multilevel Writing’ni 100 ballik tizimda baholash.
- **Savollar bazasi**: fan bo‘yicha savol qo‘shish/o‘chirish (fanda savol yetarli bo‘lsa, o‘sha fanli DTM yo‘nalishi avtomatik ochiladi). Savolni qo‘lda yozganda test nomi va har savolga ball beriladi; shu testni fan o‘qituvchisi «Fan mocklari»da «DTM test, Bitta fan» qilib o‘quvchilariga ochadi. To‘liq DTM va mashqda rasmiy ballar o‘zgarmaydi.
- **Narxlar (tariflar)**ni tahrirlash — bosh sahifada ko‘rinadi.

### Ochiq (landing) sahifa
Imtihon turlari, “Test qanday ishlaydi?”, imtihon qoidalari, mock jadvali (natija e’lon qilinadigan sana bilan), narxlar, FAQ.

## Texnologiyalar
- Frontend: React 19 + Vite
- Backend: Python 3.11+ / FastAPI
- Ma’lumotlar bazasi: SQLite (birinchi ishga tushishda yaratiladi va boshlang‘ich savollar, tariflar, namunaviy mocklar bilan to‘ldiriladi)

## Ishga tushirish

### 1. Backend
```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```
API: http://127.0.0.1:8000 · hujjat: http://127.0.0.1:8000/docs

### 2. Frontend (ishlab chiqish rejimi, alohida terminal)
```powershell
cd frontend
npm install
npm run dev
```
Sayt: http://localhost:5173

### Bitta server bilan (production)
```powershell
cd frontend; npm run build; cd ..\backend; uvicorn main:app --host 0.0.0.0 --port 8000
```
`frontend/dist` mavjud bo‘lsa backend saytni o‘zi ham beradi: http://127.0.0.1:8000

Muhit o‘zgaruvchilari: `DTM_DB` — SQLite fayl yo‘li, `CORS_ORIGINS` — ruxsat etilgan frontend manzillari (vergul bilan), `VITE_API_URL` — frontend uchun API manzili.

## Demo akkauntlar (faqat kompyuterda sinash uchun)
- O‘quvchi: `student` / `student123`
- O‘qituvchi: `teacher` / `teacher123`

## Jonli serverda xavfsizlik (Railway va h.k.)
Server muhit o‘zgaruvchilari:

| O‘zgaruvchi | Ma’nosi |
|---|---|
| `DEMO_ACCOUNTS=0` | Demo parollar ishlamaydi: demo parolda turgan akkauntlar tasodifiy parol bilan yopiladi, kirish oynasidagi demo yozuvi yashiriladi. |
| `ADMIN_PASSWORD` | O‘qituvchi/administrator paroli. Server har ishga tushganda shu parolni qo‘llaydi. |
| `ADMIN_USERNAME` | Administrator logini (standart: `teacher`). |
| `MEDIA_SECRET` | Ixtiyoriy: maxfiy fayl havolalarini imzolash kaliti. Berilmasa, bazada bir marta yaratiladi. |

Har bir foydalanuvchi parolini saytda **“Parolni o‘zgartirish”** (chap menyu) orqali almashtira oladi. Shunda boshqa qurilmalardagi sessiyalar yopiladi.
`ADMIN_PASSWORD` o‘rnatilgan bo‘lsa, administrator paroli saytda o‘zgartirilsa ham keyingi qayta ishga tushishda shu qiymatga qaytadi — uni Railway’da almashtiring.

## Testlar
```powershell
cd backend
pip install pytest httpx
python -m pytest -q
```
Asosiy qamrov: autentifikatsiya va rollar, DTM ball tizimi (189), avtomatik saqlash va davom ettirish, vaqt tugaganda avtomatik yakunlash, CEFR + Writing, mockka yozilish → to‘lov → natija sanasigacha yashirin, reyting, natijani yuklab olish, savollar bazasi, tariflar, hamyon va pul qaytarish, markazlar chegarasi, sertifikat balli, bellashuv.

## Keyingi qadamlar
1. Savollar bazasini kengaytirish: yangi bazada 1600 dan ortiq ochiq savol bor (Nemis tilida 168 ta, Xitoy tilida 80–90 ta, Koreys tilida 245 ta, qolgan fanlarda 95–175 ta), maqsad — har fanda 300+; CSV/Excel’dan import.
2. Onlayn to‘lov integratsiyasi (hozir hamyonni to‘ldirish chekini administrator qo‘lda tasdiqlaydi).
3. PostgreSQL’ga o‘tish.
4. Savollar sifati tahlili.
5. Har yili qabuldan keyin `backend/otish_ballari.json` dagi o‘tish ballarini yangilash.

## Rollar
- **Bosh administrator** (`ADMIN_PASSWORD` bilan kiradigan `teacher`): hamma natijalar, to‘lovlar, narxlar, barcha mocklar va **O‘qituvchilar** bo‘limi (fan o‘qituvchisini qo‘shish, parolini tiklash, o‘chirish).
- **Fan o‘qituvchisi** (masalan, Kimyo): faqat o‘z fani savollari, o‘z fani bloki bor imtihon natijalari, o‘z fanidan «Fan mock»lari va jonli kuzatuv.

## Testni PDF / Word’dan yuklash
«Savollar bazasi → PDF / Word yuklash». Savollar `1. Savol`, variantlar `A) … B) …` ko‘rinishida bo‘lsin.
To‘g‘ri javob: `Javob: B` qatori, `*B)` belgisi, Word’da variantni rang bilan bo‘yash yoki fayl oxirida `Javoblar: 1-A 2-C …`.
Saqlashdan oldin har savolni ko‘rib, tuzatish mumkin. Yuklangan fayl «to‘plam» bo‘ladi va mock yaratishda tanlanadi.
Skanerlangan (rasm) PDF va eski `.doc` o‘qilmaydi.

## Har o‘quvchiga alohida variant
Har urinishda savollar bazadan (yoki to‘plamdan) tasodifiy olinadi, savollar va A–D variantlar tartibi aralashtiriladi; variant kodi (`V-1234`) natijada ko‘rinadi.

## Rasch modeli (Milliy sertifikat uslubida, imitatsiya)
- Topshirgan zahoti — **taxminiy** ball (savollar qiyinligi bo‘yicha). Natija e’lonigacha o‘quvchi faqat shu taxminni va e’lon sanasini ko‘radi.
- Mock tugagach — barcha ishtirokchilar javoblari bilan JMLE kalibrlash, `T = 50 + 10·Z`, 75 ballik shkala; A+ ≥ 70 … C ≥ 46.
- «Rasch» tugmasi — hoziroq hisoblash; «Asl holiga» — bekor qilish (ballar va savol qiyinliklari dastlabki holatga qaytadi).

## Jonli kuzatuv
O‘qituvchi kim hozir yechayotganini, nechta savol belgilaganini va qolgan vaqtni ko‘radi (10 soniyada yangilanadi).

## IELTS va Multilevel (Listening, Reading, Writing)

- **IELTS** (Academic yoki General Training): Listening, Reading, Writing Task 1 va Task 2.
  - Listening/Reading bandi rasmiy 40 savollik jadval bo‘yicha (savol kam bo‘lsa — foizga moslab).
  - Writing = (Task 1 + 2 × Task 2) / 3; Overall — o‘rtacha, 0,5 gacha yaxlitlanadi. Speaking yo‘q.
  - Vaqt: Listening 30, Reading 60, Writing 60 daqiqa (savollar kam bo‘lsa — mutanosib qisqaradi).
- **Multilevel**: bazada matnlar bo‘lsa — Listening + Reading + Writing (alohida Grammar bo‘limi yo‘q).
- **Matnlar** (Savollar bazasi → Reading / Listening): matn yoki audio (MP3, 20 MB gacha) + savollar.
  - Savol turlari: test, TRUE/FALSE/NOT GIVEN (tartibi aralashtirilmaydi), bo‘sh joyni yozish (`18|eighteen`).
  - Audio bo‘lmasa, brauzer skriptni ovoz chiqarib o‘qiydi («Ism: gap» — har xil ovoz). 2 marta tinglash mumkin.
  - Namuna: 2 ta Reading va 2 ta Listening matni (`backend/english.py`).
- Matnlarni ingliz tili o‘qituvchisi yoki bosh admin qo‘shadi; ingliz tili o‘qituvchisi IELTS/Multilevel mock yarata oladi.

## Yozma ishlar: fayl yuklash va avtomatik taxmin

- O‘quvchi yozma ishni yozadi yoki fayl yuklaydi: Word, PDF, TXT (matni olinadi) yoki qo‘lda yozilgan ish surati.
- `backend/autograde.py` matnni darhol taxminiy baholaydi (sun’iy intellektsiz, matn ko‘rsatkichlari bo‘yicha):
  topshiriqqa javob (hajm, mavzuga moslik), izchillik (paragraf, bog‘lovchilar), so‘z boyligi, grammatika (gap tuzilishi).
- O‘qituvchi taxminni ko‘radi, «Taxminni qo‘yish» bilan qabul qiladi yoki o‘zgartiradi. IELTS uchun band (0–9) qo‘yiladi.
- Imtihondagi Writing tekshirilguncha yakuniy natijada avtomatik taxmin hisoblanadi, tekshirilgach — o‘qituvchi bahosi.
- Rasm ko‘rinishidagi ishga taxmin berilmaydi — uni o‘qituvchi baholaydi.

## Fan o‘qituvchisi doirasi

- Fan o‘qituvchisi «O‘quvchilar» ro‘yxatida faqat o‘z fanidan imtihon topshirgan yoki yozma ish yuborgan o‘quvchilarni,
  natijalarni esa faqat o‘z fani bo‘yicha ko‘radi. Bosh admin hammasini ko‘radi.

## Kirish: email / telefon va Google

- Login sifatida lotin harfli nom, email yoki telefon raqam (`+998 90 123-45-67` → `998901234567`) qabul qilinadi.
- Xatolar o‘zbekcha chiqadi. Parol kamida 8 belgi, harf va raqam (ro‘yxatdan o‘tishda ham, almashtirishda ham).
- **Payme orqali to‘lov** (`backend/payme.py`): o‘quvchi «Hamyon»da (saytda yoki botda) summani tanlaydi, Payme sahifasida to‘laydi, hamyon o‘zi to‘ladi. Ulash:
  1. Payme Business kabinetida veb-kassa oching. Account maydoni: `order_id` (bir martalik buyurtma). Endpoint URL: `https://<sayt>/api/payme`.
  2. Avval sinov: serverda `PAYME_MERCHANT` (kassa ID), `PAYME_KEY` (**test** kaliti) va `PAYME_TEST=1`. «To‘lovlar» → «To‘lov sozlamalari» → «Sinov buyurtmasi» bergan `order_id` bilan test.paycom.uz dagi ssenariylarni o‘tkazing. Bu rejimda o‘quvchilar tugmani ko‘rmaydi, hamyonga pul tushmaydi.
  3. So‘ng `PAYME_KEY` ga haqiqiy kalitni yozib, `PAYME_TEST` ni o‘chiring.
  Pul qaytarilsa (Payme kabinetidan), hamyondan ham yechiladi; o‘quvchi pulni sarflab bo‘lgan bo‘lsa, qaytarish rad etiladi. Payme orqali to‘langan pul hamma markazdan platforma kassasiga tushadi, markaz o‘z kartasini kiritgan bo‘lsa ham. Soliq cheki uchun MXIK kodlari (`detail`) hali yuborilmaydi.
- **Google orqali kirish**: Railway’da `GOOGLE_CLIENT_ID` o‘zgaruvchisi qo‘yilsa, kirish oynasida «Google bilan davom etish» tugmasi chiqadi.
  Token Google’ning `tokeninfo` manzilida tekshiriladi (auditoriya, emitent, tasdiqlangan email). Yangi foydalanuvchi o‘quvchi sifatida ochiladi.

## Haqiqiy imtihon muhiti

- Boshlashdan oldin qoidalar oynasi va rozilik belgisi, so‘ng to‘liq ekran.
- Boshqa oyna/tab/ilovaga o‘tish qayd etiladi (`attempts.leaves`) — o‘qituvchi jonli kuzatuv va natijalarda ko‘radi.
- Nusxalash, kontekst menyu va Writing’ga tashqaridan matn qo‘yish o‘chirilgan; 10, 5 va 1 daqiqa qolganda ogohlantirish.
- IELTS Listening — 1 marta, Multilevel — 2 marta tinglash.

## Writing mashqi

- «Yozma ishlar» → «Writing mashqi»: IELTS Task 1 (Academic/General), Task 2 yoki Multilevel Task 1.1 / 1.2 / 2, taymer va so‘z hisoblagich.
- Topshirilgach darhol taxminiy band/ball va maslahatlar; o‘qituvchi band (0–9) yoki ball qo‘yadi.

## O‘quv markazlari: dasturchi → markaz admini → o‘qituvchi → o‘quvchi

- **Dasturchi** — `ADMIN_PASSWORD` bilan ochiladigan akkaunt (markazsiz). U barcha markazlarni ko‘radi,
  «Markazlar va xodimlar» bo‘limida yangi o‘quv markazini ochadi va uning **bosh admini** uchun login-parol beradi.
  Tariflarni ham faqat dasturchi o‘zgartiradi.
- Birinchi markaz — **Saminov school** (avtomatik yaratiladi; avvalgi fan o‘qituvchilari va mocklar unga biriktirilgan).
- **Markaz admini** faqat o‘z markazini ko‘radi: o‘z fan o‘qituvchilarini ochadi, o‘z o‘quvchilari natijalari,
  yozma ishlari, mock to‘lovlari va jonli kuzatuvi. Boshqa markaz ma’lumotlari ko‘rinmaydi.
- **O‘quvchi** birinchi kirganda (Google va Telegram orqali ham) majburiy tanlaydi: **mustaqil** yoki **o‘quv markazida**
  → bitta yoki ikkita fan → markazda bo‘lsa, markazi va har fan o‘qituvchisi. Mustaqil o‘quvchiga umumiy savollar va umumiy mocklar ochiq,
  natijasini faqat dasturchi ko‘radi, to‘lov platforma kartasiga tushadi. Birinchi imtihondan keyin markazni faqat dasturchi almashtiradi («O‘quvchilar»). Imtihon, mock va yozma ishlar uning fani bo‘yicha ko‘rsatiladi.
- Markaz yaratgan mock faqat shu markaz o‘quvchilariga ko‘rinadi. Umumiy savollar bazasini faqat dasturchi o‘chiradi;
  markaz xodimlari o‘zlari qo‘shgan savollarni boshqaradi.

## Xodim login-paroli va yozma ish bahosi

- O‘qituvchi yoki markaz admini qo‘shilayotganda login (`fan_ism`, masalan `kimyo_nodira`) va 8 belgili parol avtomatik
  taklif qilinadi (qo‘lda o‘zgartirsa bo‘ladi). Parol adminga faqat bir marta ko‘rsatiladi,
  shu payt nusxa olish kerak. Xodimga kirganda uni almashtirish eslatiladi; yo‘qolsa, admin yangi parol beradi.
- Yozma ishni fan o‘qituvchisi baholaydi: **«Taxminni tasdiqlash»** (avtomatik bahoni bir bosishda qo‘yadi) yoki o‘z bahosi.
  O‘quvchiga kim baholagani va qanday (o‘qituvchi bahosi / taxmin tasdiqlangan) ko‘rinadi.

## Majburiy obuna (Telegram)

- Markaz admini (yoki dasturchi) **Telegram kanal** bo‘limida markaz kanalini kiritadi; fan o‘qituvchisi o‘z kanalini kiritadi.
- O‘quvchi kirganda o‘z markazi kanaliga va tanlagan o‘qituvchisi kanaliga (kiritilgan bo‘lsa) obuna bo‘lmaguncha
  imtihon va yozma ish ochilmaydi (server ham tekshiradi).
- `TELEGRAM_BOT_TOKEN` yo‘q — o‘quvchi kanalni ochib «Obuna bo‘ldim» deb tasdiqlaydi (tekshirilmaydi).
- `TELEGRAM_BOT_TOKEN` bor — o‘quvchi «Telegram’ni ulash» orqali botga kiradi, bot obunani `getChatMember` bilan haqiqatan
  tekshiradi (har 6 soatda qayta). Bot har bir kanalda **admin** bo‘lishi kerak. Webhook Railway domeniga
  (`RAILWAY_PUBLIC_DOMAIN` yoki `PUBLIC_URL`) avtomatik o‘rnatiladi. Kanal ochiq (public, @username) bo‘lishi kerak.
- Botda ham, saytda ham hamma o‘quvchi botga ulanib, asosiy kanalga obuna bo‘ladi: «Platforma kanali», u yozilmagan bo‘lsa `BOT_CHANNEL`
  (odatda `@dtm_pro_ai`, bo‘sh qiymat kanalni o‘chiradi). Bot kanalda admin bo‘lmasa yoki Telegram javob bermasa, o‘quvchi to‘silmaydi.
- Bot obunani har xabar, tugma va quiz savolidan oldin tekshiradi. Obuna bo‘lmasa so‘rov chiqadi; obunadan keyin so‘rov xabari o‘chadi va bot to‘xtagan joyidan davom etadi (quiz savoli, yozilgan savol, havola).

## IELTS / Multilevel bo‘limlari alohida va hamyonbop narxlar
- O‘quvchi IELTS yoki Multilevel’ni **to‘liq** yoki faqat **Listening**, **Reading**, **Writing** bo‘limi bo‘yicha topshira oladi (amaliy rejim bepul). Faqat Writing tanlansa, imtihon darhol yozish oynasidan boshlanadi; Multilevel’da natija 100 % Writing bahosidan.
- Mock yaratishda bo‘lim tanlanadi va narx avtomatik qo‘yiladi (admin o‘zgartirishi mumkin). Mock ro‘yxatida bo‘lim belgisi ko‘rinadi.
- Standart narxlar (so‘m): IELTS — L 5 000, R 5 000, W 7 000, to‘liq 15 000; Multilevel — L 4 000, R 4 000, W 5 000, to‘liq 10 000; DTM mock 10 000; fan mock 7 000; Pro 29 000/oy; o‘quv markazi 149 000/oy.
- Dasturchi «Narxlar» bo‘limida bo‘lim narxlarini jadvaldan o‘zgartiradi. Avvalgi standart tarif va namuna mock narxlari bir marta yangilariga almashtiriladi; admin o‘zi qo‘ygan narxlarga tegilmaydi.

## Hamyon va to‘lovlar
- Hozircha amaliy testlar **bepul** (standart). Administrator «To‘lovlar» → «To‘lov sozlamalari»da «Amaliy testlar pullik»ni yoqsa, quyidagi tartib ishlaydi.
- Har bir o‘quvchining **hamyoni** bor. Amaliy imtihon boshlanganda narxi (bo‘lim narxi: IELTS / Multilevel Listening, Reading, Writing yoki to‘liq test, DTM, fan testi) hamyondan avtomatik yechiladi. Tugallanmagan urinishni davom ettirish bepul.
- Yangi o‘quvchiga **bepul sinov** beriladi (soni sozlanadi, standart — 1).
- **To‘ldirish**: o‘quvchi «Hamyon» bo‘limida summani tanlaydi, ko‘rsatilgan kartaga (Click, Payme, Uzum, bank ilovasi) o‘tkazadi va chek rasmini yuklaydi. Administrator «To‘lovlar» bo‘limida chekni ko‘rib tasdiqlaydi (kerak bo‘lsa summani to‘g‘rilaydi) yoki sabab bilan rad etadi.
- **Naqd to‘lov**: administrator «O‘quvchilar» ro‘yxatida hamyonga summa qo‘shadi (+) yoki ayiradi (−).
- **Mocklar**: ro‘yxatdan o‘tgach «Hamyondan to‘lash» — to‘lov darhol tasdiqlanadi (admin qo‘lda tasdiqlashi ham ishlaydi).
- **Sozlamalar** («To‘lovlar» sahifasi): amaliy testlar pullik/bepul, bepul sinovlar soni, platforma kartasi; har bir markaz o‘z kartasini kiritadi — o‘sha markaz o‘quvchilari markaz kartasini ko‘radi.
- **Pullik ustoz testi** (`backend/ustoz_pul.py`, «Daromadim», botda `/daromad`): ustoz kodli testiga narx qo‘yadi va kim ishlashini tanlaydi (hamma yoki faqat o‘z o‘quvchilari). O‘quvchi kodni botga yozib, hamyonidan sotib oladi. 70% ustozga, 30% platformaga (`SHARE`). Ulush o‘quvchi testni topshirgach hisobga o‘tadi; test undan oldin yopilsa yoki o‘chirilsa, pul o‘quvchiga qaytadi.
  - Ustoz testi faqat platformaga haqiqatan tushgan puldan olinadi (`wallet_tx.cash`): Payme, yoki dasturchi tasdiqlagan to‘lov. Markaz admini qo‘shgan qoldiq yaramaydi, aks holda platforma olmagan pulidan ulush to‘lardi.
  - **Chiqarish**: ustoz karta raqamini yozib so‘rov yuboradi (10 000 so‘mdan), dasturchi pulni o‘z bank ilovasidan **qo‘lda** o‘tkazib, «To‘lovlar»da yoki botda «O‘tkazdim»ni bosadi. Avtomatik o‘tkazish uchun bank yoki Payme bilan alohida shartnoma kerak. Hisobida puli bor ustozni o‘chirib bo‘lmaydi.
- Har bir harakat `wallet_tx` jurnaliga yoziladi (kirim, chiqim, qoldiq), cheklar `topups` jadvalida.

## AI ustoz (Gapir bilan ulangan)

Hamma narsa o‘quvchi tanlagan fanga moslashadi; til fanlarida qo‘shimcha **Speaking imtihoni** ochiladi.

- **Fan** — sahifa tepasidagi «Fanim» tanlagichi (`PUT /api/me/subject`) butun saytni o‘sha fanga o‘tkazadi: imtihonlar, AI ustoz, mocklar va natijalar. Har bir fanning o‘qituvchisi eslab qolinadi.
- **AI doska** — ustoz doskaga yozib, ovoz bilan tushuntiradi; o‘quvchi to‘xtatib yozma yoki ovozli savol beradi (kuniga 20 ta, `lessons.py`, `DAILY_ASKS`). Dars oxirida kartochkalar va test; keyingi dars 70% dan ochiladi.
- **Istalgan mavzu** — o‘quvchi mavzuni yozadi yoki testda xato qilgan mavzusini bosadi. Darsni Gapir (`/api/lesson`) bir marta tuzadi, u `topic_lessons` jadvalida hammaga saqlanadi (bitta o‘quvchiga kuniga 5 ta yangi mavzu, `DAILY_TOPICS`). Bu darslarni o‘qituvchi tekshirmagan, o‘quvchiga shu haqda ogohlantirish chiqadi.
- Tayyor darslar: `backend/lessons/<kod>-<nn>.json` (kodlar `lessons.py`, `CODES`). Qo‘lda tuzatsa bo‘ladi, matn o‘zgarsa ovozi o‘zi qayta yaratiladi.
- Har bir gap ovozi bir marta yaratilib, serverda saqlanadi.

- **Imtihon** — rasmiy Multilevel formati: 1.1 (3 savol, 30 s), 1.2 (2 rasm, 45/30/30 s), 2 va 3 (1 daqiqa tayyorgarlik, 2 daqiqa javob), faqat ingliz tili. Goethe va HSK gapirish qismlari o‘z darajasi formatida.
  Savollarni AI ovozi o‘qiydi (bir marta yaratiladi, keyin `media` papkasidan beriladi). Javoblarni AI tinglab baholaydi: xom ball (21) → 75 ballik **taxminiy** ball, xatolar, maslahatlar.
  Audio saqlanmaydi. Bitta o‘quvchiga kuniga 3 ta imtihon (`speaking.py`, `DAILY_LIMIT`). Hozircha hamyondan pul yechilmaydi.
- **Talaffuz mashqi** — besh tilda (`frontend/src/talaffuz.js`), brauzerning o‘z ovozi va nutqni tanishi bilan, AI limitidan yemaydi. So‘z tushunarli chiqqanini ko‘rsatadi, urg‘u va ohangni baholamaydi. AI ovozining sifati va modeli Gapir serverida; bu yerdan unga faqat ko‘rsatma beriladi (`speaking.SPEAK_RULE`).
- **Ovozli ustozlar** (Qattiqqo‘l, Talabchan, Hazilkash, Tezkor, Erinchoq, Shijoatli) — har bir fanda va har bir darsda. Gapir sahifasi DTM ichida ochiladi; DTM imzolagan 2 soatlik chipta bilan. O‘quvchilarga 18+ va romantik personajlar ko‘rsatilmaydi.
- Savollar: `backend/speaking_bank.py`. Rasm o‘rnida belgi va o‘zbekcha izoh turadi.
- O‘zgaruvchilar:

| O‘zgaruvchi | Qayerda | Ma’nosi |
|---|---|---|
| `GAPIR_SECRET` | DTM **va** Gapir serverida bir xil | Uzun tasodifiy matn. Yo‘q bo‘lsa AI ustoz yopiq turadi. |
| `GAPIR_URL` | DTM | Gapir manzili (standart: `https://gapir-production.up.railway.app`) |

## Telegram bot ilovasi
- `TELEGRAM_BOT_TOKEN` o‘rnatilsa, botga `/start` yozganda «Ovozli ustozlar», «AI ustoz: darslar», «Imtihonlar», «Natijalarim» tugmalari chiqadi va sayt Telegram ichida ochiladi.
- Parol so‘ralmaydi: Telegram imzosi (`initData`) serverda tekshiriladi. Birinchi marta yangi o‘quvchi yaratiladi. Saytdagi akkauntini ochmoqchi bo‘lgan o‘quvchi ilovada chiqib, login-parol bilan kiradi — keyingi safar o‘sha akkaunt ochiladi. Parol almashtirilsa bu bog‘lanish bekor bo‘ladi.
- Olimpiada (`backend/bank_olimp.py`, `frontend/src/pages/Olimp.jsx`): Matematika, Fizika, Kimyo, Biologiya, IT va dasturlash, Mantiq, Tanqidiy fikrlash. 20 savol, uch bosqich (3, 5 va 7 ball), 100 ball, 90 daqiqa, medal va oylik reyting (oydagi birinchi urinish bo‘yicha). Savollar platformaniki, rasmiy variant emas; DTM va sertifikatga tushmaydi. O‘qituvchi savolining qiyinligi 0,5 dan kam bo‘lsa oson, 1,5 gacha o‘rta, undan yuqorisi qiyin bosqichga tushadi. Botda: `/quiz` ro‘yxatida Mantiq, IT va dasturlash hamda «Olimpiada: fan» qatorlari (savolga 120 soniya)
- Maktabga tayyorlov (`backend/bank_maktab.py`, `exams.MAKTAB`, `frontend/src/pages/Maktab.jsx`): Prezident maktabi 1- va 2-bosqich, al-Xorazmiy maktabi, 5-sinfga kirish uslubida. 148 ta savol platformaniki, rasmiy variant emas; DTM, sertifikat va olimpiadaga tushmaydi. Botda `/maktab`.
- Dasturlash tillari (`backend/bank_it.py`, `exams.DASTUR`, `frontend/src/pages/Dastur.jsx`): 16 ta til, har birida 12 savol, 15 daqiqa. Savollar platformaniki; DTM, sertifikat va olimpiadaga tushmaydi (`pool='dastur'`, savol mavzusi — til nomi). Botda `/dasturlash` yoki `/quiz` dagi «Dasturlash tillari» tugmasi, guruhda ham ishlaydi. IT ustoz: tayyor Python darslari `lessons/das-*.json`, qolgan tillarga darsni AI tuzadi
- Prava (`backend/bank_prava.py`, `exams.PRAVA`, `frontend/src/pages/Prava.jsx`): haydovchilik nazariy testiga tayyorlov, DTM fanlaridan alohida. 142 savol 10 mavzuda, sinov imtihoni 20 savol, 25 daqiqa, 18 tasi to‘g‘ri bo‘lsa «O‘tdi». Har savolda qoida bandi bilan izoh. Yo‘l belgilari `Belgi.jsx` da chizilgan, savolda `[[belgi:nom]]` yoziladi. Savollar o‘zimizniki, rasmiy bilet emas. Botda `/prava`.
- Kirish usullari (`/api/me/logins`, `/api/me/google`): login-parol, Google va Telegram bitta akkauntga ulanadi, ustoz va admin uchun ham. Ustoz oynasida ulanmagan Google yangi akkaunt ochmaydi.
- Akkauntni o‘chirish (`/api/me/delete`, `purge_student`): o‘quvchi loginini yozib tasdiqlaydi, hamma yozuvi va yuklagan rasmlari o‘chadi. Ochiq sahifalar: `/maxfiylik.html`, `/akkaunt-ochirish.html`.
- Android ilova: `android/`, quyida.
- Test kodi (`backend/kalit.py`, `backend/main.py`): ustoz botga javoblari belgilangan Word (.docx) yoki PDF tashlaydi, bot 5 xonali kod beradi. O‘quvchi kodni yozsa yoki «🔑 Test kodi»ni bossa, savollar vaqt bilan (30, 60, 90 yoki 120 soniya) birma-bir chiqadi; natija ustozning «Kalitli testlar» bo‘limiga tushadi. Guruhda `/kod 12345` bilan faqat testni tuzgan ustoz yoki markaz admini boshlaydi. Savollari to‘liq o‘qilmagan fayl (surat, skaner) avvalgidek fayl bo‘lib beriladi.
- Test qoralamasi (`backend/qoralama.py`, `frontend/src/pages/Qoralama.jsx`): savollar Word, PDF, TXT, rasm yoki savollar bazasidan olinadi (10, 20, 30 ta). Javobi yo‘q savolga AI (Gapir `/api/ask`) javob taklif qiladi, test faqat ustoz saytda yoki botda tasdiqlagach ochiladi. Botda tuzatish: qoralama xabariga javob qilib `3c 7a` yoziladi. Rasmni pymupdf ichidagi Tesseract o‘qiydi, til fayllarini Dockerfile o‘rnatadi; ular bo‘lmasa rasm so‘ralmaydi. Qo‘lyozma va formulali rasm yomon o‘qiladi.
- Asosiy kanal (`backend/kanal.py`): kunlik reja tasdiqlanmasa, o‘zi kuniga bitta tayyor post chiqaradi. Seshanba, payshanba, shanba 9–13 orasida kun savoli, qolgan kunlari 18–22 orasida maslahat, sanalar yoki yangiliklar, juma kuni aytilmagan 3 ta yangilanish. Saytga yangi narsa qo‘shilganda `YANGILANISH` ro‘yxati oxiriga qator qo‘shing. Nazorat: botda `/nazorat` (holati, tahlil, to‘xtatish). Har yakshanba adminlarga tahlil boradi: o‘sish, kanaldan kelganlar, ovoz, reaksiya va ko‘rishlar.
- Kanalga post (`/post`, `backend/postlar.py`, faqat adminlar): xom matn, rasm yoki video yuboriladi, AI matnni post qilib yozadi, admin ko‘rinishini ko‘rib joylaydi yoki vaqt belgilaydi (bir nechtasini oldindan). Matn, rasm va havolali tugmalar chiqishidan oldin ham, keyin ham tahrirlanadi, kanaldan o‘chirish tasdiq so‘raydi. `/post ai` mavzudan sarlavha, matn, test, rasm tavsifi va muhokama savolini tuzadi, `/post test` bazadan 3 ta savol oladi. Kuniga ko‘pi bilan 6 ta post.
- Kunlik reja (`/nazorat` → «Kunlik reja»): har kuni 7:00 dan keyin AI 9:00 bilim yoki yangilik, 14:00 test, 19:00 kun natijasi postlarini tuzib adminlarga yuboradi. Tasdiqlanmagani chiqmaydi. Hech biri tasdiqlanmasa yoki AI ulanmagan bo‘lsa, odatdagi bitta tayyor post chiqadi. Rejani butunlay o‘chirib qo‘yish mumkin.
- Kanal statistikasi (`/nazorat` → «Statistika»): obunachilar va o‘sish grafigi, kunlik qo‘shilgan va chiqqanlar (`chat_member`, bot admin bo‘lsa), ko‘rishlar (ochiq `t.me/s` sahifasidan, soatiga bir marta), reaksiya va ovozlar.
- Guruh faolligi (`backend/guruh_faol.py`, guruhda `/faollik`): 10:00 kunlik savol, 20:00 quiz, yakshanba 20:00 haftalik bellashuv, xabarlar hisobi. Hammasi boshida o‘chiq, faqat guruh admini yoqadi. Hamma uchun: `/savol` (AI ustoz), `/reyting`, `/qoidalar`. Xabar matni saqlanmaydi, hisob 35 kundan keyin o‘chadi. `/himoya` da «3 ta reklamaga 24 soat jim» bor (bloklash huquqi kerak).
- Quizni hamma yaratadi (`/yarat`, `/quizlarim`): Word, PDF, rasm yoki matn → qoralama → tasdiq → kodli test. Ustoz testi bilan bitta jadval, egasi o‘quvchi. Bir kishiga kuniga `QUIZ_DAILY` (10) ta.
- AI savol tuzadi (`qoralama.tuz`): tayyor savoli yo‘q matn, fayl yoki `/yarat <mavzu>` → 5, 10 yoki 20 ta savol → qoralama → odam tasdiqlaydi. Matnning birinchi 12000 belgisi olinadi.
- O‘z kanali va guruhi (`/chatlarim`, `/yubor`, `backend/chatlar.py`): kim botni kanalga admin qilsa yoki guruhga qo‘shsa, quizini o‘sha yerga chiqaradi (havolali post yoki savollar). Har yuborishda odam hali ham kanal admini ekani tekshiriladi.
- Platforma haqidagi savollar (`/haqida`, `backend/loyiha.py`): buyruqlar, narx, sanalar, yangilanishlar va @kanal postlari har soat yangilanadi, AI faqat shulardan javob beradi. Boshqa savollar istalgan fandan AI ustozga boradi.
- Botda to‘liq imtihon (`/imtihon`, `backend/bot_imtihon.py`): hamma tur, bitta xabar ichida varaqlanadi, matnli savol va yozma ish chatga yoziladi. Urinish saytdagi bilan bitta, `bot_exam` faqat qaysi savolda turganini saqlaydi. `/natijalar`, `/xatolarim`, `/profil`, `/hamyon` (chek rasmi bilan), `/yozma`, `/yangiliklar` ham botda.
- Ustoz ishlari botda: `/oquvchilar` va `/natijalar` (Excel bilan), `/yozma` (baholash), `/mock` (yaratish, reyting, o‘chirish), `/quizlarim` (yopish, kalitni tuzatish, javob varaqasi, o‘chirish), `/kanal` (10 tagacha kanal).
- Ilova oynasida qolganlari: ovozli va doskali dars, Speaking, mock topshirish (oynadan chiqish nazorati uchun), ovozi tayyor bo‘lmagan tinglash matnlari.
- Guruh himoyasi (`backend/qorovul.py`, guruhda `/himoya`): reklama, begona havola va kanaldan uzatilgan xabarlarni o‘chiradi, yozish uchun 1, 3, 5 yoki 10 ta odam qo‘shishni shart qiladi. Ikkalasi alohida yoqiladi, boshida o‘chiq, faqat guruh admini sozlaydi. Bot guruhda «Xabarlarni o‘chirish» huquqli admin bo‘lishi kerak.
- Bot adminlari (`/admin` → «Bot adminlari»): bosh admin @nom bilan qo‘shadi va olib tashlaydi. Ular statistika, kanal va hammaga xabarni boshqaradi, to‘lov va parollarga tega olmaydi.
- Bot orqali kirish (`backend/kirish.py`): sayt ikki xonali raqam ko‘rsatadi, odam botda uch raqamdan o‘shani bosadi. So‘rov 5 daqiqa yashaydi va bir marta ishlaydi. Ustoz va admin uchun Telegram akkauntga ulangan bo‘lishi kerak; parol almashsa bu huquq o‘chadi (`users.tg_kirish=0`), botni qayta ulash kerak.
- Botda admin paneli (`/admin`, `backend/bot_admin.py`): odam topish, o‘qituvchi qo‘shish, yangi parol, to‘lovlar, takliflar, AI sarfi, zaxira nusxa. Huquq ulangan sayt akkauntidan olinadi, markaz admini faqat o‘z markazini ko‘radi. `BOT_ADMIN` nomi bilan kirgan, lekin sayt akkaunti ulanmagan odamga faqat statistika, kanal va umumiy xabar ochiq.
- Qog‘oz javob varaqasi (`backend/varaqa.py`, `frontend/src/pages/Skaner.jsx`): 90 savolgacha PDF, to‘rt burchakdagi qora kvadrat bo‘yicha suratdan o‘qiladi. Bu o‘zimizning varaqa, rasmiy DTM titul varag‘ini o‘qimaydi.
- Bot odamlari (`backend/odam.py`): botga jami kirgan (hech qachon kamaymaydi), hozir botda, yangi, faol, nofaol va bloklagan odamlar, asosiy kanalga obuna. Jami = hozir botda + bloklagan. Bot hammani kuniga bir marta tekshiradi. Dasturchi «Tizim va audit»da va botda `/statistika` bilan ko‘radi, botda ismlar ro‘yxati va hammaga xabar yuborish (`/hammaga`) ham bor; boshqalarga faqat umumiy son chiqadi.
- Taklif va xatolar (`backend/taklif.py`, `frontend/src/pages/Taklif.jsx`): o‘quvchi va o‘qituvchi saytda yoki botda (`/taklif matn`, `/xato matn`) yozadi, kuniga 10 tagacha. Dasturchi hammasini «Taklif va xatolar»da, yangilarini bosh sahifada ko‘radi va «Hal qilindi» deb belgilaydi. Yuborgan odam holatini ko‘radi.
- Imtihon sanalari (`backend/sanalar.py`): milliy sertifikat va DTM sanalari, ro‘yxat muddati va qolgan kunlar bosh sahifa tepasida, «Yangiliklar»da va botda `/sanalar`. Jadval rasmiy e’londan qo‘lda ko‘chiriladi: agentlik yangi grafik chiqarsa, `JADVAL`ga qator qo‘shiladi (2-yarim yillik hali yo‘q). O‘tgan sana o‘zi yo‘qoladi.
- Xatolar ustida ishlash (`backend/xato.py`): imtihonda xato qilingan savollar «Xatolarim» sahifasida bittalab qayta chiqadi (DTM, SAT, IELTS va boshqa imtihonlar alohida), to‘g‘ri topilgani ro‘yxatdan tushadi. Reyting va o‘rtacha ballga ta’sir qilmaydi. Bosh sahifada ketma-ket mashq kunlari ko‘rinadi.
- Tungi rejim (`frontend/tungi.js`, `src/tema.js`): yuqoridagi oy belgisi yoki pastdagi «Tungi rejim» tugmasi. Tanlov shu qurilmada saqlanadi. Ranglar CSS yig‘ilganda o‘zi o‘giriladi, istisnolar `src/tungi.css` da. Chop etishda doim kunduzgi ranglar chiqadi.
- Bot admini (`telegram.BOT_ADMIN`): shu @nomli odam botga birinchi yozganda uning Telegram raqami `meta` jadvalida (`bot_admin`) saqlanadi va u saytda akkaunti bo‘lmasa ham to‘liq statistika, «Yangi obunachi» xabari va `/hammaga` dan foydalanadi. Adminni almashtirish: nomni o‘zgartirib, `meta` dagi `bot_admin` qatorini o‘chirish.
- Haqiqiy odamlar soni (`backend/odam.py`): bosh sahifada, «Tizim va audit»da va botda `/statistika`. Demo va sinov akkauntlari (`odam.SINOV`) hisoblanmaydi. Demo o‘chiq serverda «Demo O‘quvchi» akkaunti natijalari bilan o‘chiriladi.
- Botda erkin savol: o‘quvchi botga savol yozsa, AI ustoz javob beradi (`bot_ask`). Kunlik hisob saytdagi dars savollari bilan bitta (`lessons.DAILY_ASKS`).
- Yangiliklar (`backend/yangilik.py`): har soatda agentlik (`t.me/BaholashUz`) va vazirlik (`t.me/eduuz`) rasmiy kanallarining ochiq sahifasidan (gov.uz chet eldagi serverlarga 403 qaytaradi) sarlavha, qisqa matn va havola olinadi. O‘quvchi va o‘qituvchida bosh sahifada hamda «Yangiliklar» bo‘limida chiqadi. Faqat productionda o‘zi yangilanadi.
- Bot o‘zi yozadi (`backend/xabar.py`): mockdan bir soat oldin eslatma, natija e’lon qilinganda, yozma ish tekshirilganda va to‘lov ko‘rib chiqilganda xabar.
- Ota-ona hisoboti: o‘quvchi botda `/ota` yoki saytda «Natijalarim» orqali havola beradi, ota-ona har yakshanba 19:00 da 7 kunlik hisobot oladi, istagan payt `/farzandim`. O‘quvchi ham, ota-ona ham to‘xtata oladi.
- Eslatma: botga 1, 3, 7, 14 va 30 kun kirmagan o‘quvchiga kechqurun (18:00–20:59) bittadan xabar boradi, qaytib kirsa hisob yangidan boshlanadi. O‘chirish: xabardagi tugma, yoqish: `/eslatma` (`backend/eslatma.py`).
- Ustoz guruhga xabar yuboradi: botda «Guruhlarim» yoki saytda «Guruhlar» sahifasi.

## Android ilova (Play Market)
`android/` saytning o‘zini to‘liq ekranda ochadigan ilova (Trusted Web Activity). Sayt yangilansa, ilova ham o‘zi yangilanadi.

- Yig‘ish: `cd android && ./gradlew bundleRelease assembleRelease`. Play Market’ga `app/build/outputs/bundle/release/app-release.aab` yuklanadi, `apk/release/app-release.apk` telefonda sinash uchun.
- Imzo kaliti loyihadan tashqarida: `../dtm_pro_ai_kalit/` (`dtm-pro.keystore`, `keystore.properties`). GitHub’ga yuklanmaydi. Nusxasini boshqa joyda ham saqlang.
- Har yangi yuklashda `app/build.gradle` dagi `versionCode` bittaga oshadi.
- Play Market ilovani o‘z kaliti bilan qayta imzolaydi. Play Console, App integrity bo‘limidagi SHA-256 izini serverdagi `ANDROID_CERTS` ga yozing (yuklash kaliti izi bilan, vergul orqali). Yozilmasa, ilova tepasida brauzer manzili ko‘rinib turadi.
- Ilovada hamyon, narx va pullik imtihon ko‘rinmaydi (`inApp`, `frontend/src/api.js`): Google Play raqamli xizmatga o‘z to‘lov tizimini talab qiladi.
- Sayt manzili o‘zgarsa: `android/app/src/main/res/values/strings.xml` va yangi `versionCode`.

## Xavfsizlik va zaxira nusxa
- **Maxfiy fayllar** (to‘lov cheki, yozma ish surati) faqat 1 soatlik imzolangan havola bilan ochiladi; havolani API faqat ruxsati bor foydalanuvchiga beradi. Savol rasmlari va audio ochiq.
- **Sessiyalar**: bazada tokenning faqat xeshi. Muddati 30 kun (`TOKEN_DAYS`), faol foydalanuvchida o‘zi uzayadi.
- **Parollar**: xodimga berilgan parol faqat bir marta ko‘rsatiladi. Yangi parol — kamida 8 belgi, harf va raqam.
- **Kirish cheklovi**: bitta login bir manzildan 15 daqiqada 8 xato urinishdan keyin vaqtincha yopiladi; begona manzildagi urinishlar egasini to‘smaydi (`main.py`, `LOGIN_FAIL_*`).
- **Demo akkauntlar**: `DEMO_ACCOUNTS` berilmagan bo‘lsa, serverda `ADMIN_PASSWORD` o‘rnatilganda o‘zi o‘chadi.
- **Imtihondan chiqish**: server sanaydi, 3-chiqishda ishni o‘zi yakunlaydi. Cheklov: o‘quvchi ikkinchi telefondan foydalansa, sayt buni bila olmaydi.
- **Zaxira nusxa**: har ishga tushishda (migratsiyadan oldin) va har kuni `/data/backups` ga; har turdan oxirgi 10 tasi (`BACKUP_KEEP`) saqlanadi. «Tizim va audit» sahifasidan yuklab olinadi. Nusxa serverning o‘zida turadi, shuning uchun vaqti-vaqti bilan kompyuterga ham yuklab oling. Rasm va audio (`/data/media`) nusxaga kirmaydi.
- **Tiklash**: serverni to‘xtating, `dtm_pro.db`, `dtm_pro.db-wal`, `dtm_pro.db-shm` fayllarini boshqa joyga ko‘chiring, kerakli nusxani `dtm_pro.db` nomi bilan qo‘ying va serverni yoqing.
