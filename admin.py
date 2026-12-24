# admin.py
"""
ISH BOR — Admin (administrator).
User'dan MUSTAQIL — o'z jadvali (admins), o'z auth, o'z metodlar.
hash_password / verify_password — User'ning static util'lari (format bir xil).
"""
import time
from user import User


class Admin:
    """Administrator. Foydalanuvchilardan alohida (admins jadvali)."""

    _COLLECTION = 'admins'

    # ---------- bootstrap ----------
    @classmethod
    def create(cls, storage, name, email, password):
        """Admin yaratadi (seed yoki root CLI uchun)."""
        if not name or not name.strip():
            raise ValueError("Ism bo'sh bo'lishi mumkin emas")
        if not email or '@' not in email:
            raise ValueError("Email noto'g'ri formatda")
        if not password or len(password) < User.PASSWORD_MIN:
            raise ValueError(
                f"Parol kamida {User.PASSWORD_MIN} belgi bo'lishi kerak"
            )
        if len(password.encode('utf-8')) > User.PASSWORD_MAX_BYTES:
            raise ValueError(
                f"Parol {User.PASSWORD_MAX_BYTES} baytdan oshmasligi kerak"
            )
        if storage.find_one(cls._COLLECTION, email=email):
            raise ValueError(f"Bu admin email band: {email}")
        record = storage.insert(cls._COLLECTION, {
            'name': name.strip(),
            'email': email,
            'password_hash': User.hash_password(password),
            'created_at': int(time.time()),
        })
        return cls(record, storage)

    @classmethod
    def authenticate(cls, storage, email, password):
        """admins jadvalidan tekshiradi. Xato → None."""
        record = storage.find_one(cls._COLLECTION, email=email)
        if not record:
            return None
        if not User.verify_password(password, record['password_hash']):
            return None
        return cls(record, storage)

    # ---------- lifecycle ----------
    def __init__(self, data, storage):
        self.id = data['id']
        self.name = data['name']
        self.email = data['email']
        self.password_hash = data['password_hash']
        self.created_at = data.get('created_at')
        self.storage = storage

    def __repr__(self):
        return f'<Admin #{self.id} {self.email}>'

    def check_password(self, password):
        return User.verify_password(password, self.password_hash)

    # ---------- read ----------
    def list_users(self):
        return self.storage.all('users')

    def list_vacancies(self, status=None):
        if status:
            return self.storage.find('vacancies', status=status)
        return self.storage.all('vacancies')

    
    def list_employers(self):
        return self.storage.find('users', role='employer')

    def list_payments(self):
        return self.storage.all('payments')

    # ---------- vacancy management ----------
    
    def reject_vacancy(self, vacancy_id):
        vac = self.storage.find_one('vacancies', id=vacancy_id)
        if not vac:
            raise ValueError(f"Vakansiya topilmadi: id={vacancy_id}")
        if vac['status'] != 'approved':
            raise ValueError(
                f"Faqat 'approved' rad etiladi (status={vac['status']})"
            )
        return self.storage.update('vacancies', vacancy_id, status='rejected')

    def delete_vacancy(self, vacancy_id):
        if not self.storage.find_one('vacancies', id=vacancy_id):
            raise ValueError(f"Vakansiya topilmadi: id={vacancy_id}")
        return self.storage.delete('vacancies', vacancy_id)

    # ---------- user management ----------
    def delete_user(self, user_id):
        """
        User + unga tegishli hamma ma'lumot (cascade):
          - user'ning vakansiyalari + ularga kelgan arizalar
          - user'ning arizalari (worker sifatida)
          - user'ning rezyumesi
          - user'ning saved_jobs
          - user'ning to'lovlari
          - user'ning o'zi
        """
        if not self.storage.find_one('users', id=user_id):
            raise ValueError(f"Foydalanuvchi topilmadi: id={user_id}")

        # 1. User'ning vakansiyalari + ularga kelgan barcha arizalar
        vac_ids = [v['id'] for v in
                   self.storage.find('vacancies', employer_id=user_id)]
        for vid in vac_ids:
            for a in self.storage.find('applications', vacancy_id=vid):
                self.storage.delete('applications', a['id'])
            self.storage.delete('vacancies', vid)

        # 2. User'ning arizalari (worker sifatida)
        for a in self.storage.find('applications', worker_id=user_id):
            self.storage.delete('applications', a['id'])

        # 3. User'ning rezyumesi
        for r in self.storage.find('resumes', worker_id=user_id):
            self.storage.delete('resumes', r['id'])

        # 4. User'ning saqlangan vakansiyalari
        for s in self.storage.find('saved_jobs', worker_id=user_id):
            self.storage.delete('saved_jobs', s['id'])

        # 5. User'ning to'lovlari
        for p in self.storage.find('payments', user_id=user_id):
            self.storage.delete('payments', p['id'])

        # 6. User'ning o'zi
        self.storage.delete('users', user_id)
        return True

    def change_user_role(self, user_id, new_role):
        """Faqat worker ↔ employer. 'admin' ruxsat etilmaydi."""
        if new_role not in ('worker', 'employer'):
            raise ValueError(
                f"Faqat 'worker' yoki 'employer'. Berildi: {new_role!r}"
            )
        if not self.storage.find_one('users', id=user_id):
            raise ValueError(f"Foydalanuvchi topilmadi: id={user_id}")
        return self.storage.update('users', user_id, role=new_role)

    # ---------- statistics ----------
    def statistics(self):
        users = self.storage.all('users')
        vac = self.storage.all('vacancies')
        apps = self.storage.all('applications')
        pays = self.storage.all('payments')
        return {
            'total_users': len(users),
            'workers': sum(1 for u in users if u['role'] == 'worker'),
            'employers': sum(1 for u in users if u['role'] == 'employer'),
            'total_vacancies': len(vac),
            'pending_payment_vacancies': sum(
                1 for v in vac if v['status'] == 'pending_payment'),
            'approved_vacancies': sum(
                1 for v in vac if v['status'] == 'approved'),
            'rejected_vacancies': sum(
                1 for v in vac if v['status'] == 'rejected'),
            'total_applications': len(apps),
            'total_payments': len(pays),
            'total_income': sum(p['amount'] for p in pays
                                if p['status'] == 'success'),
        }