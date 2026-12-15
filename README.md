# DTM PRO AI — imtihon va yozma ish platformasi (MVP)

Ushbu loyiha o‘quvchi test va yozma ishlarni bajarishi, o‘qituvchi esa yozma ishlarni tekshirishi uchun ishlaydigan boshlang‘ich full-stack platformadir.

## Texnologiyalar
- Frontend: React + Vite
- Backend: Python + FastAPI
- Ma’lumotlar bazasi: SQLite (ishga tushganda avtomatik yaratiladi)
- Rasch: 1PL Rasch qobiliyat bahosi (faqat kalibrlangan savollar bo‘lsa mazmunli)

## Ishga tushirish

### 1. Backend
Windows PowerShell:
```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```
API: http://127.0.0.1:8000  
API hujjati: http://127.0.0.1:8000/docs

### 2. Frontend (alohida terminal)
```powershell
cd frontend
npm install
npm run dev
```
Sayt: http://localhost:5173

## Demo foydalanish
- O‘quvchi: `student` / `student123`
- O‘qituvchi: `teacher` / `teacher123`

Demo kirish tizimi MVP uchun soddalashtirilgan. Haqiqiy ishga tushirishdan oldin parollarni xeshlash, JWT/session, HTTPS, rollar nazorati va zaxira nusxa qo‘shilishi shart.

## Imkoniyatlar
- Majburiy va mutaxassislik fanlari
- Test topshirish va avtomatik natija
- Yozma topshiriq yuborish
- O‘qituvchi tomonidan yozma ishni ball va izoh bilan tekshirish
- O‘quvchi tekshirilgan ish natijasini ko‘rishi
- Natijalar tarixi
- Rasch 1PL qobiliyat bahosi uchun API

## Rasch haqida muhim eslatma
Rasch modeli oddiy foiz yoki test balli emas. Savol qiyinlik parametrlari avval yetarli va sifatli javoblar ma’lumotlari asosida kalibrlanishi kerak. Ushbu MVP kalibrlangan `difficulty` qiymatlari kiritilgan savollar bo‘yicha 1PL Rasch qobiliyatini taxmin qiladi. Kalibrlashsiz natijani rasmiy DTM balli yoki sertifikat deb ko‘rsatmaydi.

## Keyingi ishlab chiqarish bosqichi
1. PostgreSQL + migratsiyalar
2. Xavfsiz autentifikatsiya (Argon2/bcrypt + JWT)
3. Admin panel va sinf/guruh boshqaruvi
4. CSV/Excel import va eksport
5. Rasch kalibrlash, model diagnostikasi va test ekvivalentligi
6. AI izohchi/RAG — faqat tasdiqlangan o‘quv materiallari bilan
7. Deploy, HTTPS, monitoring va audit log

## Oxirgi o‘zgarishlar (v1.0.1)
- Backend: `lifespan` ishlatiladi (eskirgan `on_event` olib tashlandi); har bir DB ulanishi yopiladi.
- Yozma ishlarni baholash va barcha yozma ishlar ro‘yxati faqat o‘qituvchi uchun (`teacher_id` yuboriladi).
- Test topshirishda foydalanuvchi mavjudligi tekshiriladi; yozma ish uchun uzunlik chegaralari qo‘yildi.
- Frontend: fan tanlash standart qiymati to‘g‘rilandi; ro‘yxat elementlariga `key` qo‘shildi; baho kiritilmasa saqlash o‘chirilgan.
- Frontend bog‘liqliklari aniq versiyalarga mahkamlandi (`latest` o‘rniga), `vite.config.js` qo‘shildi. Node.js 20.19+ talab etiladi.
- Testlar: `backend/tests` (pytest) — 9 ta test o‘tdi.
