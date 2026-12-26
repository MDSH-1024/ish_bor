# seed.py
"""Seed + env loader. main.py va app.py ikkisi ham shu yerdan import qiladi."""
import os
from worker import Worker
from work_giver import WorkGiver
from admin import Admin


def load_env(path='.env'):
    """Oddiy .env loader (pip kerak emas)."""
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                os.environ.setdefault(k.strip(), v.strip())


def seed(storage):
    """Demo users + vakansiyalar. Admin YO'Q — u alohida."""
    if storage.find_one('users', email='aziz@mail.uz'):
        return
    print("🌱 Seed: demo ma'lumotlar...")
    emp = WorkGiver.register(storage, 'Aziz Karimov',
                             'aziz@mail.uz', 'aziz1234', 'TechnoSoft MChJ')
    Worker.register(storage, 'Dilnoza Yusupova', 'dilnoza@mail.uz', 'dilnoza1')
    job1 = emp.post_job(
        'Frontend dasturchi', 'IT va Telekom', 'Toshkent shahri',
        "8 000 000 - 12 000 000 so'm", "To'liq stavka",
        "React va Vue bilan ishlash tajribasi.",
    )
    emp.pay_vacancy(job1['id'])
    job2 = emp.post_job(
        'Sotuv menejeri', 'Savdo', 'Toshkent shahri',
        "5 000 000 so'm + bonus", "To'liq stavka",
        "Mijozlar bilan ishlash, shartnomalar.",
    )
    emp.pay_vacancy(job2['id'])
    print("✅ Demo tayyor.\n")


def seed_admin(storage):
    """Admin — .env yoki interaktiv. Faqat CLI uchun."""
    if storage.all('admins'):
        return
    email = os.environ.get('ADMIN_EMAIL')
    pwd = os.environ.get('ADMIN_PASSWORD')
    if email and pwd and pwd != 'CHANGE_ME_STRONG_PASSWORD':
        try:
            Admin.create(storage, 'Administrator', email, pwd)
            print(f"✅ Admin (.env): {email}")
            return
        except ValueError as e:
            print(f"❌ {e}")
    print("⚠️  Admin yo'q. Keyin: python create_admin.py")