# work_giver.py
"""
ISH BOR — WorkGiver (ish beruvchi).
E'lon joylash: draft (pending_payment) → pay_vacancy → pending → admin tasdiq → approved.
"""
import time
from user import User
from constants import REGIONS, CATEGORIES, JOB_TYPES


class WorkGiver(User):
    """Ish beruvchi. E'lon joylash — 5 000 so'm (pay_vacancy'da)."""

    ROLE = 'employer'
    
    # ---------- register (company majburiy) ----------
    @classmethod
    def register(cls, storage, name, email, password, company=''):
        """
        Ro'yxatdan o'tish. company bo'sh bo'lsa → ValueError.
        """
        if not company or not company.strip():
            raise ValueError("Kompaniya nomi bo'sh bo'lishi mumkin emas")
        record = cls._create_record(storage, name, email, password,
                                    company=company.strip())
        return cls(record, storage)

    # ---------- post_job (draft) ----------
    def post_job(self, title, category, region, salary,
                 job_type, description):
        """
        Draft yaratadi: status='pending_payment', paid=0.
        To'lov — alohida pay_vacancy() da.

        Validatsiya:
          - title, salary, description — bo'sh emas
          - category — CATEGORIES dan
          - region — REGIONS dan
          - job_type — JOB_TYPES dan
        """
        if not title or not title.strip():
            raise ValueError("Lavozim nomi bo'sh bo'lishi mumkin emas")
        if not salary or not salary.strip():
            raise ValueError("Maosh bo'sh bo'lishi mumkin emas")
        if not description or not description.strip():
            raise ValueError("Tavsif bo'sh bo'lishi mumkin emas")
        if category not in CATEGORIES:
            raise ValueError(
                f"Kategoriya noto'g'ri: {category!r}. "
                f"Ruxsat etilgan: {CATEGORIES}"
            )
        if region not in REGIONS:
            raise ValueError(
                f"Hudud noto'g'ri: {region!r}. "
                f"Ruxsat etilgan: {REGIONS}"
            )
        if job_type not in JOB_TYPES:
            raise ValueError(
                f"Ish turi noto'g'ri: {job_type!r}. "
                f"Ruxsat etilgan: {JOB_TYPES}"
            )
        return self.storage.insert('vacancies', {
            'title': title.strip(),
            'company': self.company,
            'employer_id': self.id,
            'category': category,
            'region': region,
            'salary': salary.strip(),
            'job_type': job_type,
            'description': description.strip(),
            'created_at': int(time.time()),
        })

    # ---------- list own ----------
    def my_jobs(self,):
        """O'z e'lonlari (ixtiyoriy status bo'yicha), eng yangisi birinchi."""
        
        jobs = self.storage.find('vacancies', employer_id=self.id)
        return sorted(jobs, key=lambda j: j['created_at'], reverse=True)

    
    # ---------- applications ----------
    def view_applications(self, vacancy_id=None):
        """
        O'z vakansiyalariga kelgan arizalar.
        Har biriga 'worker' (dict|None) va 'resume' (dict|None) qo'shiladi.

        vacancy_id:
          None      → barcha o'z vakansiyalari bo'yicha
          int       → faqat shu vakansiya (yo'q → ValueError,
                      boshqaning → [])
        """
        if vacancy_id is not None:
            vac = self.storage.find_one('vacancies', id=vacancy_id)
            if not vac:
                raise ValueError(f"Vakansiya topilmadi: id={vacancy_id}")
            if vac['employer_id'] != self.id:
                return []
            my_ids = [vacancy_id]
        else:
            my_ids = [j['id'] for j in self.my_jobs()]

        out = []
        for vid in my_ids:
            for a in self.storage.find('applications', vacancy_id=vid):
                w = self.storage.find_one('users', id=a['worker_id'])
                r = self.storage.find_one('resumes',
                                          worker_id=a['worker_id'])
                out.append({**a, 'worker': w, 'resume': r})
        return sorted(out, key=lambda a: a['created_at'], reverse=True)

    # ---------- delete ----------
    def delete_vacancy(self, vacancy_id):
        """
        O'z e'lonini o'chiradi (har qanday status).
        Xato → ValueError: yo'q yoki boshqa workgiver'niki.
        Arizalar saqlanadi — worker 'vacancy: None' ko'radi (handled).
        """
        vac = self.storage.find_one('vacancies', id=vacancy_id)
        if not vac:
            raise ValueError(f"Vakansiya topilmadi: id={vacancy_id}")
        if vac['employer_id'] != self.id:
            raise ValueError("Bu vakansiya sizga tegishli emas")
        return self.storage.delete('vacancies', vacancy_id)