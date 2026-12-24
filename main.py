# main.py
"""
ISH BOR — kirish nuqtasi (CLI).
Admin credentials kodda YO'Q — .env yoki interaktiv orqali.
"""
import os
from storage import SQLStorage
from constants import REGIONS, CATEGORIES, JOB_TYPES
from user import User
from worker import Worker
from work_giver import WorkGiver
from admin import Admin


ADMIN_TG = 'https://t.me/umidjonadilov1'
ADMIN_PHONE = '77 166 08 17'

SERVICES = [
    {'id': 'resume_simple', 'name': 'Oddiy rezyume',
     'price': 5000, 'unit': "so'm",
     'desc': "Ma'lumotlaringiz asosida oddiy rezyume"},
    {'id': 'resume_pro', 'name': 'Professional CV',
     'price': 10000, 'unit': "so'm",
     'desc': "Zamonaviy dizaynda professional CV"},
    {'id': 'slides', 'name': 'Slayd tayyorlash',
     'price': 15000, 'unit': "so'mdan",
     'desc': "Taqdimotlar uchun chiroyli slaydlar"},
    {'id': 'ai_video', 'name': 'AI video',
     'price': 100000, 'unit': "so'mdan",
     'desc': "Sun'iy intellekt yordamida videolar"},
    {'id': 'tg_bot', 'name': 'Telegram bot yaratish',
     'price': 500000, 'unit': "so'mdan",
     'desc': "Biznesingiz uchun avtomatlashtirilgan bot"},
    {'id': 'website', 'name': 'Sayt yaratish',
     'price': 100, 'unit': "$ dan",
     'desc': "Landing page yoki onlayn do'kon"},
    {'id': 'mobile', 'name': 'Mobil ilova yaratish',
     'price': None, 'unit': "Kelishiladi",
     'desc': "iOS va Android uchun mobil ilovalar"},
]


# ============================== ENV ==============================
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


# ============================== SEED ==============================
def seed(storage):
    """Demo users + demo vakansiyalar. Admin YO'Q — seed_admin alohida."""
    if storage.find_one('users', email='aziz@mail.uz'):
        return
    print("🌱 Seed: demo ma'lumotlar...")
    emp = WorkGiver.register(storage, 'Aziz Karimov',
                             'aziz@mail.uz', 'aziz1234', 'TechnoSoft MChJ')
    Worker.register(storage, 'Dilnoza Yusupova',
                    'dilnoza@mail.uz', 'dilnoza1')
    job1 = emp.post_job(
        'Frontend dasturchi', 'IT va Telekom', 'Toshkent shahri',
        "8 000 000 - 12 000 000 so'm", "To'liq stavka",
        "React va Vue bilan ishlash tajribasi. Jamoada ishlash ko'nikmasi.",
    )
    emp.pay_vacancy(job1['id'])
    job2 = emp.post_job(
        'Sotuv menejeri', 'Savdo', 'Toshkent shahri',
        "5 000 000 so'm + bonus", "To'liq stavka",
        "Mijozlar bilan ishlash, shartnomalar tuzish, sotuv rejasini bajarish.",
    )
    emp.pay_vacancy(job2['id'])
    print("✅ Demo tayyor.\n")


def seed_admin(storage):
    """Admin — .env'dan yoki interaktiv. Kodda parol YO'Q."""
    if storage.all('admins'):
        return
    email = os.environ.get('ADMIN_EMAIL')
    pwd = os.environ.get('ADMIN_PASSWORD')
    if email and pwd and pwd != 'CHANGE_ME_STRONG_PASSWORD':
        try:
            Admin.create(storage, 'Administrator', email, pwd)
            print(f"✅ Admin (.env'dan): {email}\n")
            return
        except ValueError as e:
            print(f"❌ Admin (.env): {e}\n")
    print("⚠️  Admin topilmadi.")
    print("   .env orqali yoki interaktiv yarating.")
    print("   (Keyin: python create_admin.py)\n")
    while True:
        email = input("Admin email (bo'sh = o'tkazish): ").strip()
        if not email:
            print("⚠️  Admin yaratilmadi. Keyin create_admin.py ishlatasiz.\n")
            return
        if '@' not in email:
            print("  ❌ Email noto'g'ri"); continue
        pwd = input("Parol (8+): ").strip()
        if len(pwd) < 8:
            print("  ❌ Kamida 8 belgi"); continue
        try:
            Admin.create(storage, 'Administrator', email, pwd)
            print(f"  ✅ Admin yaratildi: {email}\n")
            return
        except ValueError as e:
            print(f"  ❌ {e}")


# ============================== PAYMENT ==============================
class PaymentSimulator:
    """Demo to'lov (karta formati tekshiriladi). Real Click/Payme emas."""

    @staticmethod
    def process(title, amount):
        print(f"\n💳 To'lov: {title}")
        print(f"   Summa: {amount:,} so'm".replace(',', ' '))
        card = input('   Karta raqami (16 xona): ').strip().replace(' ', '')
        if len(card) != 16 or not card.isdigit():
            print("   ❌ Karta raqami noto'g'ri (16 xona kerak)")
            return None
        exp = input('   Muddat (MM/YY): ').strip()
        if len(exp) != 5 or exp[2] != '/':
            print("   ❌ Muddat MM/YY formatida bo'lishi kerak")
            return None
        mm_str = exp[:2]
        if not mm_str.isdigit() or not (1 <= int(mm_str) <= 12):
            print("   ❌ Oy noto'g'ri (01-12)")
            return None
        cvv = input('   CVV (3 xona): ').strip()
        if len(cvv) != 3 or not cvv.isdigit():
            print("   ❌ CVV 3 xona bo'lishi kerak")
            return None
        print('   ⏳ Tasdiqlanmoqda...')
        print("   ✅ To'lov muvaffaqiyatli!")
        return {'card': '**** **** **** ' + card[-4:]}


# ============================== HELPERS ==============================
def print_services():
    print('\n=== XIZMATLARIMIZ ===')
    for i, s in enumerate(SERVICES, 1):
        p = 'Kelishiladi' if s['price'] is None \
            else f"{s['price']:,} {s['unit']}".replace(',', ' ')
        print(f"  {i}. {s['name']} — {p}")
        print(f"     {s['desc']}")
    print(f"\n📞  {ADMIN_PHONE}")
    print(f"✈️   {ADMIN_TG}")


def print_contact():
    print(f"\n📞 Telefon: {ADMIN_PHONE}")
    print(f"✈️  Telegram: {ADMIN_TG}")


def choose_from_list(title, items):
    print(f'\n{title}:')
    print("  0. (filtr yo'q)")
    for i, it in enumerate(items, 1):
        print(f'  {i}. {it}')
    c = input('Tanlang: ').strip()
    if c.isdigit() and 1 <= int(c) <= len(items):
        return items[int(c) - 1]
    return ''


def choose_required(title, items):
    print(f'\n{title}:')
    for i, it in enumerate(items, 1):
        print(f'  {i}. {it}')
    c = input('Tanlang (raqam): ').strip()
    if c.isdigit() and 1 <= int(c) <= len(items):
        return items[int(c) - 1]
    return None


# ============================== CLI ==============================
class CLI:
    def __init__(self, storage):
        self.storage = storage
        self.user = None

    def run(self):
        while True:
            if self.user is None:
                self.menu_main()
            elif isinstance(self.user, Worker):
                self.menu_worker()
            elif isinstance(self.user, WorkGiver):
                self.menu_employer()
            elif isinstance(self.user, Admin):
                self.menu_admin()

    # ---------------- MAIN ----------------
    def menu_main(self):
        print('\n' + '=' * 52)
        print('  ISH BOR — Ish topish va xizmatlar platformasi')
        print('=' * 52)
        print("  1. Tizimga kirish")
        print("  2. Ro'yxatdan o'tish (ish qidiruvchi)")
        print("  3. Ro'yxatdan o'tish (ish beruvchi)")
        print("  4. Vakansiyalarni ko'rish")
        print("  5. Xizmatlarimiz")
        print("  6. Admin bilan bog'lanish")
        print("  0. Chiqish")
        c = input('\nTanlang: ').strip()
        if   c == '1': self.cmd_login()
        elif c == '2': self.cmd_register_worker()
        elif c == '3': self.cmd_register_employer()
        elif c == '4': self.cmd_browse()
        elif c == '5': print_services()
        elif c == '6': print_contact()
        elif c == '0':
            print('Xayr!')
            exit(0)

    def cmd_login(self):
        email = input('Email: ').strip()
        pwd = input('Parol: ').strip()
        for cls in (Admin, Worker, WorkGiver):
            u = cls.authenticate(self.storage, email, pwd)
            if u:
                self.user = u
                role_uz = {'admin': 'Admin', 'worker': 'Ish qidiruvchi',
                           'employer': 'Ish beruvchi'}.get(u.role, u.role)
                print(f'\n✅ Xush kelibsiz, {u.name} ({role_uz})!')
                return
        print("\n❌ Email yoki parol noto'g'ri")

    def cmd_register_worker(self):
        try:
            name = input('Ism: ').strip()
            email = input('Email: ').strip()
            pwd = input('Parol (kamida 8 belgi): ').strip()
            self.user = Worker.register(self.storage, name, email, pwd)
            print(f"\n✅ Ro'yxatdan o'tdingiz: {self.user.name}")
        except ValueError as e:
            print(f'❌ {e}')

    def cmd_register_employer(self):
        try:
            name = input('Ism: ').strip()
            company = input('Kompaniya nomi: ').strip()
            email = input('Email: ').strip()
            pwd = input('Parol (kamida 8 belgi): ').strip()
            self.user = WorkGiver.register(self.storage, name, email, pwd, company)
            print(f"\n✅ Ro'yxatdan o'tdingiz: {self.user.company}")
        except ValueError as e:
            print(f'❌ {e}')

    def cmd_browse(self):
        kw = input("Kalit so'z (bo'sh = hammasi): ").strip().lower()
        region = choose_from_list('Hudud', REGIONS)
        category = choose_from_list('Kategoriya', CATEGORIES)
        jobs = self.storage.find('vacancies', status='approved')
        out = []
        for j in jobs:
            blob = f"{j['title']} {j['company']} {j['description'] or ''}".lower()
            if kw and kw not in blob: continue
            if region and j['region'] != region: continue
            if category and j['category'] != category: continue
            out.append(j)
        if not out:
            print('\nHech narsa topilmadi.'); return
        print(f'\n{len(out)} ta vakansiya:')
        for j in out:
            print(f"\n  [{j['id']}] {j['title']}")
            print(f"     🏢 {j['company']} | 📍 {j['region']} | 💰 {j['salary']}")
            print(f"     {j['description'][:150]}")

    # ---------------- WORKER ----------------
    def menu_worker(self):
        print(f'\n--- Ish qidiruvchi: {self.user.name} ---')
        print("  1. Ish qidirish")
        print("  2. Mening arizalarim")
        print("  3. Saqlangan vakansiyalar")
        print("  4. Rezyumeni ko'rish/joylash")
        print("  5. Xizmatlarimiz")
        print("  6. Admin bilan bog'lanish")
        print("  0. Chiqish (logout)")
        c = input('\nTanlang: ').strip()
        if   c == '1': self.worker_search()
        elif c == '2': self.worker_apps()
        elif c == '3': self.worker_saved()
        elif c == '4': self.worker_resume()
        elif c == '5': print_services()
        elif c == '6': print_contact()
        elif c == '0': self.user = None

    def worker_search(self):
        kw = input("Kalit so'z (bo'sh = hammasi): ").strip()
        try:
            jobs = self.user.search_jobs(keyword=kw)
        except ValueError as e:
            print(f'❌ {e}'); return
        if not jobs:
            print('Topilmadi.'); return
        saved_ids = {j['id'] for j in self.user.saved_jobs()}
        applied_ids = {a['vacancy_id'] for a in self.user.my_applications()}
        print(f'\n{len(jobs)} ta natija:')
        for j in jobs:
            mark = '♥' if j['id'] in saved_ids else '♡'
            st = ' [ARIZA YUBORILGAN]' if j['id'] in applied_ids else ''
            print(f"\n  [{j['id']}] {j['title']} {mark}{st}")
            print(f"     🏢 {j['company']} | 📍 {j['region']} | 💰 {j['salary']}")
            print(f"     {j['description'][:150]}")
        vid = input("\nVakansiya ID (bo'sh = qaytish): ").strip()
        if not vid.isdigit(): return
        vid = int(vid)
        act = input("(A)riza / (S)aqalash / (O)'chirish: ").strip().lower()
        if act == 'a':
            msg = input('Xabar (ixtiyoriy): ').strip()
            try:
                self.user.apply_to_job(vid, msg)
                print('✅ Ariza yuborildi!')
            except ValueError as e:
                print(f'❌ {e}')
        elif act == 's':
            try:
                ok = self.user.save_job(vid)
                print('✅ Saqlandi' if ok else '⚠️  Allaqachon saqlangan')
            except ValueError as e:
                print(f'❌ {e}')
        elif act == 'o':
            print('✅ Olib tashlandi' if self.user.unsave_job(vid)
                  else '⚠️  Topilmadi')

    def worker_apps(self):
        apps = self.user.my_applications()
        if not apps:
            print("Arizalar yo'q."); return
        print(f'\n{len(apps)} ta ariza:')
        for a in apps:
            v = a['vacancy']
            print(f"\n  Ariza #{a['id']}")
            if v:
                print(f"     {v['title']} — {v['company']}")
                print(f"     📍 {v['region']} | 💰 {v['salary']}")
            else:
                print("     ⚠️  Vakansiya o'chirilgan")
            if a['message']:
                print(f"     💬 {a['message']}")

    def worker_saved(self):
        jobs = self.user.saved_jobs()
        if not jobs:
            print("Saqlanganlar yo'q."); return
        print(f'\n{len(jobs)} ta saqlangan:')
        for j in jobs:
            print(f"  [{j['id']}] {j['title']} — {j['company']} — {j['salary']}")

    def worker_resume(self):
        r = self.user.my_resume()
        if r:
            print("\n📄 Sizning rezyumingiz:")
            print(f"   Ism:      {r['full_name']}")
            print(f"   Telefon:  {r['phone']}")
            print(f"   Lavozim:  {r['position']}")
            print(f"   Tajriba:  {r['experience'] or '—'}")
            print(f"   Ta'lim:   {r['education'] or '—'}")
            print(f"   Ko'nikma: {r['skills'] or '—'}")
        else:
            print("\n📄 Rezyume hali yo'q.")
        if input("\nYaratish/yangilash? (h/y): ").strip().lower() != 'h':
            return
        try:
            self.user.post_resume(
                input("To'liq ism: ").strip(),
                input('Telefon: ').strip(),
                input('Lavozim: ').strip(),
                input('Tajriba: ').strip(),
                input("Ta'lim: ").strip(),
                input("Ko'nikmalar (vergul bilan): ").strip(),
            )
            print('✅ Rezyume saqlandi!')
        except ValueError as e:
            print(f'❌ {e}')

    # ---------------- EMPLOYER ----------------
    def menu_employer(self):
        print(f'\n--- Ish beruvchi: {self.user.company} ---')
        print("  1. Yangi e'lon (draft)")
        print("  2. Mening e'lonlarim")
        print("  3. Draftni to'lash (5 000 so'm)")
        print("  4. Arizalarni ko'rish")
        print("  5. To'lovlar tarixi")
        print("  6. Xizmatlarimiz")
        print("  7. Admin bilan bog'lanish")
        print("  0. Chiqish (logout)")
        c = input('\nTanlang: ').strip()
        if   c == '1': self.employer_post()
        elif c == '2': self.employer_my_jobs()
        elif c == '3': self.employer_pay()
        elif c == '4': self.employer_apps()
        elif c == '5': self.employer_pays()
        elif c == '6': print_services()
        elif c == '7': print_contact()
        elif c == '0': self.user = None

    def employer_post(self):
        title = input('Lavozim nomi: ').strip()
        category = choose_required('Kategoriya', CATEGORIES)
        region = choose_required('Hudud', REGIONS)
        if not category or not region:
            print('❌ Kategoriya yoki hudud tanlanmadi.'); return
        salary = input('Maosh: ').strip()
        job_type = choose_required('Ish turi', JOB_TYPES)
        if not job_type:
            print('❌ Ish turi tanlanmadi.'); return
        desc = input('Tavsif: ').strip()
        try:
            job = self.user.post_job(title, category, region,
                                     salary, job_type, desc)
            print(f"\n✅ Draft (ID: {job['id']}). '3' orqali to'lash kerak.")
        except ValueError as e:
            print(f'❌ {e}')

    def employer_my_jobs(self):
        drafts = self.user.my_jobs(status='pending_payment')
        approved = self.user.my_jobs(status='approved')
        rejected = self.user.my_jobs(status='rejected')
        if drafts:
            print(f"\n📝 To'lanmagan drafts ({len(drafts)}):")
            for j in drafts:
                print(f"  [{j['id']}] {j['title']} — {j['salary']}")
        if approved:
            print(f"\n✅ Faol e'lonlar ({len(approved)}):")
            for j in approved:
                print(f"  [{j['id']}] {j['title']} — {j['salary']}")
        if rejected:
            print(f"\n❌ Rad etilganlar ({len(rejected)}):")
            for j in rejected:
                print(f"  [{j['id']}] {j['title']} — {j['salary']}")
        if not (drafts or approved or rejected):
            print("E'lonlar yo'q.")

    def employer_pay(self):
        drafts = self.user.my_jobs(status='pending_payment')
        if not drafts:
            print("To'lanmagan drafts yo'q."); return
        print("\nTo'lanmagan drafts:")
        for j in drafts:
            print(f"  [{j['id']}] {j['title']} — "
                  f"{WorkGiver.JOB_PRICE:,} so'm".replace(',', ' '))
        vid = input("\nTo'lash uchun ID: ").strip()
        if not vid.isdigit(): return
        vid = int(vid)
        job = next((j for j in drafts if j['id'] == vid), None)
        if not job:
            print('❌ Topilmadi'); return
        pay = PaymentSimulator.process(job['title'], WorkGiver.JOB_PRICE)
        if not pay:
            print("❌ To'lov bekor qilindi."); return
        try:
            self.user.pay_vacancy(vid)
            print("✅ E'lon faol bo'ldi (worker'lar ko'radi).")
        except ValueError as e:
            print(f'❌ {e}')

    def employer_apps(self):
        apps = self.user.view_applications()
        if not apps:
            print("Arizalar yo'q."); return
        print(f'\n{len(apps)} ta ariza:')
        for a in apps:
            w = a['worker']; r = a['resume']
            print(f"\n  Ariza #{a['id']} (vakansiya #{a['vacancy_id']})")
            if w:
                print(f"     👤 {w['name']} | ✉️  {w['email']}")
            if r:
                print(f"     📞 {r['phone']} | 💼 {r['position']}")
                print(f"     Tajriba: {r['experience'] or '—'}")
            if a['message']:
                print(f"     💬 {a['message']}")

    def employer_pays(self):
        pays = self.user.my_payments()
        if not pays:
            print("To'lovlar yo'q."); return
        for p in pays:
            amt = f"{p['amount']:,}".replace(',', ' ')
            print(f"  {p['title']} — {amt} so'm — {p['status']}")

    # ---------------- ADMIN ----------------
    def menu_admin(self):
        print(f'\n--- ADMIN: {self.user.name} ---')
        print("  1. Statistika")
        print("  2. Vakansiyalar (filtr)")
        print("  3. Vakansiyani rad etish")
        print("  4. Foydalanuvchilar")
        print("  5. Foydalanuvchini o'chirish")
        print("  6. Rolni o'zgartirish")
        print("  7. To'lovlar")
        print("  0. Chiqish (logout)")
        c = input('\nTanlang: ').strip()
        if   c == '1': self.admin_stats()
        elif c == '2': self.admin_vacancies()
        elif c == '3': self.admin_reject()
        elif c == '4': self.admin_users()
        elif c == '5': self.admin_delete_user()
        elif c == '6': self.admin_change_role()
        elif c == '7': self.admin_pays()
        elif c == '0': self.user = None

    def admin_stats(self):
        s = self.user.statistics()
        print('\n📊 STATISTIKA')
        for k, v in s.items():
            if k == 'total_income':
                print(f"  {k}: {v:,} so'm".replace(',', ' '))
            else:
                print(f"  {k}: {v}")

    def admin_vacancies(self):
        print("\nFiltr: (h)ammasi / (a)pproved / (p)pending_payment / (r)ejected")
        f = input('Tanlang: ').strip().lower()
        status = {'a': 'approved', 'p': 'pending_payment',
                  'r': 'rejected'}.get(f)
        jobs = self.user.list_vacancies(status=status)
        if not jobs:
            print('Topilmadi.'); return
        print(f'\n{len(jobs)} ta:')
        for j in jobs:
            print(f"  [{j['id']}] {j['title']} — {j['company']} — {j['status']}")

    def admin_reject(self):
        vid = input('Rad etish uchun vakansiya ID: ').strip()
        if not vid.isdigit(): return
        try:
            self.user.reject_vacancy(int(vid))
            print('✅ Rad etildi (yashirildi)')
        except ValueError as e:
            print(f'❌ {e}')

    def admin_users(self):
        users = self.user.list_users()
        print(f'\n{len(users)} ta foydalanuvchi:')
        for u in users:
            print(f"  [{u['id']}] {u['name']} | {u['email']} | {u['role']}")

    def admin_delete_user(self):
        uid = input("O'chirish uchun user ID: ").strip()
        if not uid.isdigit(): return
        if input(f"Rostdan ham #{uid} ni o'chirish? (h/y): ").strip().lower() != 'h':
            return
        try:
            self.user.delete_user(int(uid))
            print("✅ O'chirildi (cascade)")
        except ValueError as e:
            print(f'❌ {e}')

    def admin_change_role(self):
        uid = input('User ID: ').strip()
        role = input('Yangi rol (worker/employer): ').strip()
        if not uid.isdigit(): return
        try:
            self.user.change_user_role(int(uid), role)
            print("✅ Rol o'zgartirildi")
        except ValueError as e:
            print(f'❌ {e}')

    def admin_pays(self):
        pays = self.user.list_payments()
        if not pays:
            print("To'lovlar yo'q."); return
        print(f"\n{len(pays)} ta to'lov:")
        for p in pays:
            amt = f"{p['amount']:,}".replace(',', ' ')
            print(f"  [{p['id']}] user#{p['user_id']} | {p['title']} | "
                  f"{amt} so'm | {p['status']}")


# ============================== ENTRY ==============================
if __name__ == '__main__':
    load_env()
    storage = SQLStorage('ishbor.db')
    seed(storage)
    seed_admin(storage)
    print('💡 Demo hisoblar:')
    print('   Ish beruvchi   : aziz@mail.uz / aziz1234  (TechnoSoft MChJ)')
    print('   Ish qidiruvchi : dilnoza@mail.uz / dilnoza1')
    print()
    try:
        CLI(storage).run()
    except (KeyboardInterrupt, EOFError):
        print('\n\nXayr!')
    finally:
        storage.close()