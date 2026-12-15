# DTM PRO AI — DTM mock, CEFR va fan mocklari platformasi

Abituriyentlar uchun imtihonga tayyorgarlik platformasi: haqiqiy formatdagi **DTM mock**, **CEFR (ingliz tili)**, **Kimyo** va **Biologiya** fan mocklari, o‘qituvchi paneli, natija e’lon qilinadigan sana, reyting va narxlar.

> Ball va darajalar **taxminiy**. Platforma rasmiy DTM, CEFR yoki Milliy sertifikat natijasini bermaydi.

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

- **CEFR mock** — Grammar / Vocabulary / Reading (30 savol, 60 daqiqa) + **Writing**. Writing’ni o‘qituvchi tekshiradi, u yakuniy natijaning 25 % ini tashkil qiladi. Daraja: A1–C1 (75 ballik shkala: B1 ≥ 38, B2 ≥ 51, C1 ≥ 65).
- **Kimyo / Biologiya fan mocki** — 35 savol, 90 daqiqa, Milliy sertifikat uslubidagi daraja (A+, A, B+, B, C+, C).
- **Imtihon oynasi**: server bo‘yicha taymer, javoblar avtomatik saqlanadi (sahifa yopilsa ham), savollar to‘ri, “keyinroq qaytish” belgisi, klaviatura (A–D / 1–4, ← →), vaqt tugasa avtomatik topshirish.
- **Natija tahlili**: blok bo‘yicha ball, har bir savol bo‘yicha to‘g‘ri/xato, chop etish (PDF).
- **Rejalashtirilgan mocklar**: ro‘yxatdan o‘tish → to‘lov tasdiqlanadi → belgilangan oraliqda bir marta topshirish → natija va reyting **e’lon qilingan sanada** ochiladi.
- Natijalar tarixi, dinamika grafigi, Rasch (1PL) tajriba bahosi, yozma ishlar.

### O‘qituvchi / administrator
- Boshqaruv paneli: o‘quvchilar, topshirilgan imtihonlar, zaif fanlar, eng yaxshi o‘quvchilar.
- **Natijalar**: filtr (tur, mock, ism/guruh), blok bo‘yicha batafsil, har bir ishning tahlili, **Excel (CSV) eksport**.
- **Mock va to‘lovlar**: mock yaratish (tur, fan juftligi, boshlanish/tugash, **natija e’lon qilinadigan sana**, narx, joy), ro‘yxatdan o‘tganlar, to‘lovni tasdiqlash, reyting.
- **Yozma ishlar** va CEFR Writing’ni 100 ballik tizimda baholash.
- **Savollar bazasi**: fan bo‘yicha savol qo‘shish/o‘chirish (Fizika savollari qo‘shilsa “Matematika + Fizika” juftligi avtomatik ochiladi).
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

Har bir foydalanuvchi parolini saytda **“Parolni o‘zgartirish”** (chap menyu) orqali almashtira oladi. Shunda boshqa qurilmalardagi sessiyalar yopiladi.
`ADMIN_PASSWORD` o‘rnatilgan bo‘lsa, administrator paroli saytda o‘zgartirilsa ham keyingi qayta ishga tushishda shu qiymatga qaytadi — uni Railway’da almashtiring.

## Testlar
```powershell
cd backend
pip install pytest httpx
python -m pytest -q
```
20 ta test: autentifikatsiya va rollar, DTM ball tizimi (189), avtomatik saqlash va davom ettirish, vaqt tugaganda avtomatik yakunlash, CEFR + Writing, mockka yozilish → to‘lov → natija sanasigacha yashirin, reyting, CSV eksport, savollar bazasi, tariflar.

## Keyingi qadamlar
1. Savollar bazasini kengaytirish (har bir fanda 300+ savol) va CSV/Excel’dan import.
2. Onlayn to‘lov integratsiyasi (hozir to‘lovni administrator qo‘lda tasdiqlaydi).
3. PostgreSQL + migratsiyalar, HTTPS bilan deploy.
4. Rasch kalibrlash (yetarli javoblar yig‘ilgach), savollar sifati tahlili.
5. Guruhlar/sinflar bo‘yicha o‘qituvchilarni ajratish.
