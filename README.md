# ish_bor

ISH BOR
=======

Ish beruvchilar va ish qidiruvchilarni bog‘laydigan hamda raqamli xizmatlarni taqdim etadigan veb-platforma. Ish qidiruvchilar uchun barcha imkoniyatlar bepul, ish beruvchilar uchun e’lon joylash ham bepul. Saytning asosiy tijoriy qismi — 7 ta raqamli xizmatni reklama qilish va Telegram/telefon orqali buyurtmaga yo‘naltirish.

Imkoniyatlar
------------

### Ish qidiruvchi (Worker)
- Ro‘yxatdan o‘tish va tizimga kirish
- Vakansiyalarni kalit so‘z, hudud va kategoriya bo‘yicha qidirish
- Vakansiya tafsilotlarini ko‘rish
- Vakansiyaga ariza yuborish
- Vakansiyalarni saqlash / saqlanganlardan olib tashlash
- Rezyume joylash va yangilash
- Shaxsiy kabinetda arizalar, saqlanganlar va rezyumeni ko‘rish

### Ish beruvchi (WorkGiver)
- Kompaniya nomi bilan ro‘yxatdan o‘tish
- Kabinetdan e’lon joylash (bepul)
- O‘z e’lonlarini ko‘rish va o‘chirish
- Kelgan arizalarni ish qidiruvchi ma’lumotlari va rezyumesi bilan ko‘rish

### Administrator (Admin)
- Alohida `admins` jadvali orqali kirish (`User` classidan meros olmaydi)
- Umumiy statistika (foydalanuvchilar, vakansiyalar, arizalar)
- Foydalanuvchilarni ko‘rish, o‘chirish (cascade) va rolini o‘zgartirish (`worker` ↔ `employer`)
- Vakansiyalarni ko‘rish va o‘chirish

### Xizmatlar bo‘limi
Saytda 7 ta xizmat narxi va tavsifi bilan ko‘rsatiladi, har birida admin bilan bog‘lanish tugmasi mavjud:
- Oddiy rezyume — 5 000 so‘m
- Professional CV — 10 000 so‘m
- Slayd tayyorlash — 15 000 so‘mdan
- AI video — 100 000 so‘mdan
- Telegram bot yaratish — 500 000 so‘mdan
- Sayt yaratish — 100$ dan
- Mobil ilova yaratish — kelishiladi

Aloqa: Telegram `@umidjonadilov1`, telefon `77 166 08 17`.

Texnologiyalar
-------------

- Python 3.12+
- FastAPI, Uvicorn
- Jinja2 (HTML shablonlar)
- SQLite (`sqlite3`, thread-safe lock bilan)
- bcrypt (parol hashlash)
- Starlette SessionMiddleware (session cookie)

Arxitektura
-----------

Loyiha qatlamlarga bo‘lingan, ma’lumotlar bazasi bilan faqat `storage.py` ishlaydi:

- `app.py` — FastAPI veb-qatlam (route’lar, session, template’lar)
- `main.py` — CLI interfeys (dev va sinov uchun)
- `user.py` — `User` asosiy classi (parol hash, register, authenticate)
- `worker.py` — `Worker(User)` (ish qidirish, ariza, saqlash, rezyume)
- `work_giver.py` — `WorkGiver(User)` (e’lon joylash, arizalarni ko‘rish)
- `admin.py` — `Admin` (mustaqil class, alohida jadval)
- `storage.py` — yagona SQLite qatlami (insert, all, find, find_one, update, delete)
- `constants.py` — hududlar, kategoriyalar, ish turlari, xizmatlar ro‘yxati
- `seed.py` — demo ma’lumotlar va `.env` o‘qish
- `create_admin.py` — admin yaratish skripti

Loyiha tuzilmasi
----------------

- `app.py` — FastAPI ilovasi
- `main.py` — CLI
- `user.py`, `worker.py`, `work_giver.py`, `admin.py` — domen classlari
- `storage.py` — SQLite qatlami
- `constants.py` — statik ro‘yxatlar
- `seed.py`, `create_admin.py` — yordamchi skriptlar
- `templates/` — HTML shablonlar
- `static/` — CSS
- `tests/` — unit testlar

O‘rnatish va ishga tushirish
----------------------------

1. Virtual muhit yaratish va faollashtirish:

   python -m venv venv
   source venv/bin/activate        (Windows: venv\Scripts\activate)

2. Kutubxonalarni o‘rnatish:

   pip install -r requirements.txt

3. `.env` faylini yaratish (`.env.example` asosida) va `SECRET_KEY` ni to‘ldirish.

4. Admin yaratish:

   python create_admin.py

5. Veb-serverni ishga tushirish:

   uvicorn app:app --reload

   Brauzerda: http://127.0.0.1:8000

CLI versiyasini ishga tushirish:

   python main.py

Demo hisoblar (seed)
--------------------

- Ish beruvchi: `aziz@mail.uz` / `aziz1234`
- Ish qidiruvchi: `dilnoza@mail.uz` / `dilnoza1`
- Admin: `create_admin.py` yoki `.env` orqali yaratiladi

Asosiy sahifalar (route’lar)
----------------------------

- `/` — bosh sahifa
- `/jobs`, `/jobs/{id}` — vakansiyalar va batafsil sahifa
- `/services`, `/about`, `/contact` — xizmatlar, biz haqimizda, aloqa
- `/register`, `/login`, `/logout` — autentifikatsiya
- `/cabinet`, `/cabinet/resume` — ish qidiruvchi kabineti
- `/employer`, `/employer/post`, `/employer/delete/{id}` — ish beruvchi kabineti
- `/admin` va admin amallari — administrator paneli

Xavfsizlik
----------

- Parollar bcrypt bilan hashlanadi
- Session cookie imzolangan, 1 kunlik amal qilish muddati
- Harakatsizlik timeouti: 1 soat
- Login urinishlari cheklovi: 5 marta xato paroldan keyin 5 daqiqa blok
- `register` formasida honeypot maydoni (botlarni ushlash uchun)

Testlar
-------

python tests/test_user.py
python tests/test_storage.py
python tests/test_worker.py
python tests/test_work_giver.py
python tests/test_admin.py