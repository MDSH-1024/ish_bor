# worker.py
"""
ISH BOR — Worker (ish qidiruvchi).
Barcha imkoniyatlar bepul: qidirish, ariza, saqlash, rezyume.
register / authenticate — User'dan meros (ROLE = 'worker').
"""
import time
from user import User
from constants import REGIONS, CATEGORIES


class Worker(User):
    """Ish qidiruvchi. Hammasi bepul."""

    ROLE = 'worker'

    # ---------- search ----------
    def search_jobs(self, keyword='', region='', category=''):
        """
        Faol (approved) vakansiyalar ichidan qidiradi.
        keyword   — title / company / description ichida (case-insensitive)
        region    — aniq moslik
        category  — aniq moslik
        """

        if region and region not in REGIONS:
            raise ValueError(
                f"Hudud noto'g'ri: {region!r}"
                f"Ruxsat etilgan: {REGIONS}"
            )
        
        if category and category not in CATEGORIES:
            raise ValueError(
                f"kategoriya noto'g'ri: {region!r}"
                f"Ruxsat etilgan: {CATEGORIES}"
            )
        

        jobs = self.storage.find('vacancies', status='approved')
        kw = (keyword or '').lower().strip()
        out = []
        for j in jobs:
            if kw:
                blob = (f"{j['title']} {j['company']} "
                        f"{j['description'] or ''}").lower()
                if kw not in blob:
                    continue
            if region and j['region'] != region:
                continue
            if category and j['category'] != category:
                continue
            out.append(j)
        return out

    # ---------- applications ----------
    def apply_to_job(self, vacancy_id, message=''):
        """
        Ariza yuboradi.
        Xato → ValueError: vakansiya yo'q / tasdiqlanmagan / takror ariza.
        """
        vac = self.storage.find_one('vacancies', id=vacancy_id)
        if not vac:
            raise ValueError(f"Vakansiya topilmadi: id={vacancy_id}")
        if vac['status'] != 'approved':
            raise ValueError("Bu vakansiya faol emas (tasdiqlanmagan)")
        if self.storage.find_one('applications',
                                 vacancy_id=vacancy_id, worker_id=self.id):
            raise ValueError("Siz bu vakansiyaga allaqachon ariza yuborgansiz")
        return self.storage.insert('applications', {
            'vacancy_id': vacancy_id,
            'worker_id': self.id,
            'message': message or '',
            'created_at': int(time.time()),
        })

    def my_applications(self):
        """O'z arizalari, har biriga 'vacancy' qo'shilgan (None bo'lishi mumkin)."""
        apps = self.storage.find('applications', worker_id=self.id)
        out = []
        for a in apps:
            v = self.storage.find_one('vacancies', id=a['vacancy_id'])
            out.append({**a, 'vacancy': v})
        return out

    # ---------- saved jobs ----------
    def save_job(self, vacancy_id):
        """
        Saqlaydi. Allaqachon bor → False. Vakansiya yo'q → ValueError.
        """
        vac = self.storage.find_one('vacancies', id=vacancy_id)
        if not vac:
            raise ValueError(f"Vakansiya topilmadi: id={vacancy_id}")
        if self.storage.find_one('saved_jobs',
                                 worker_id=self.id, vacancy_id=vacancy_id):
            return False
        self.storage.insert('saved_jobs', {
            'worker_id': self.id,
            'vacancy_id': vacancy_id,
            'created_at': int(time.time()),
        })
        return True

    def unsave_job(self, vacancy_id):
        """Saqlanganlardan olib tashlaydi. Topilmasa → False."""
        s = self.storage.find_one('saved_jobs',
                                  worker_id=self.id, vacancy_id=vacancy_id)
        if not s:
            return False
        self.storage.delete('saved_jobs', s['id'])
        return True

    def saved_jobs(self):
        """Saqlangan vakansiyalar (mavjudlari)."""
        saved = self.storage.find('saved_jobs', worker_id=self.id)
        out = []
        for s in saved:
            v = self.storage.find_one('vacancies', id=s['vacancy_id'])
            if v:
                out.append(v)
        return out

    # ---------- resume ----------
    def post_resume(self, full_name, phone, position,
                    experience='', education='', skills=''):
        """
        Rezyume yaratadi yoki yangilaydi (upsert — worker_id UNIQUE).
        phone — ixtiyoriy kontakt (None / '' qabul qiladi).
        Xato → ValueError: full_name yoki position bo'sh.
        """
        if not full_name or not full_name.strip():
            raise ValueError("To'liq ism bo'sh bo'lishi mumkin emas")
        if not position or not position.strip():
            raise ValueError("Lavozim bo'sh bo'lishi mumkin emas")
        if not phone or not phone.strip():
            raise ValueError("telefon raqam bo'sh bo'lishi mumkin emas")

        data = {
            'worker_id': self.id,
            'full_name': full_name.strip(),
            'phone': phone or None,
            'position': position.strip(),
            'experience': experience or None,
            'education': education or None,
            'skills': skills or None,
        }
        existing = self.my_resume()
        if existing:
            return self.storage.update('resumes', existing['id'], **data)
        data['created_at'] = int(time.time())
        return self.storage.insert('resumes', data)

    def my_resume(self):
        """O'z rezyumesi yoki None."""
        return self.storage.find_one('resumes', worker_id=self.id)