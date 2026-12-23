# user.py
"""
ISH BOR — User (base class).
Worker va WorkGiver undan meros oladi.
User to'g'ridan-to'g'ri ishlatilmaydi (ROLE = None).

Parol: bcrypt (salt hash ichida, 72 bayt limit).
"""
import bcrypt
import time


class User:
    """
    Barcha user'lar uchun umumiy baza.
    Subclass'lar ROLE ni belgilaydi: 'worker', 'employer'.
    """

    ROLE = None
    _COLLECTION = 'users'
    PASSWORD_MIN = 8
    PASSWORD_MAX_BYTES = 72  # bcrypt limiti

    # ---------- password hashing ----------
    @staticmethod
    def hash_password(password: str) -> str:
        """
        bcrypt hash. Format: '$2b$12$...' (salt hash ichida).
        Har chaqiriqda yangi random salt — bir xil parol ikki xil hash beradi.
        """
        return bcrypt.hashpw(
            password.encode('utf-8'),
            bcrypt.gensalt()
        ).decode('utf-8')

    @staticmethod
    def verify_password(password: str, stored: str) -> bool:
        """
        bcrypt.checkpw — timing-safe.
        Noto'g'ri format / buzuq hash → False.
        """
        if not stored or not isinstance(stored, str):
            return False
        try:
            return bcrypt.checkpw(
                password.encode('utf-8'),
                stored.encode('utf-8')
            )
        except (ValueError, TypeError):
            return False

    # ---------- validation ----------
    @classmethod
    def _validate(cls, name, email, password):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Ism bo'sh bo'lishi mumkin emas")
        if not isinstance(email, str) or '@' not in email:
            raise ValueError("Email noto'g'ri formatda")
        if not isinstance(password, str) or len(password) < cls.PASSWORD_MIN:
            raise ValueError(
                f"Parol kamida {cls.PASSWORD_MIN} belgi bo'lishi kerak"
            )
        if len(password.encode('utf-8')) > cls.PASSWORD_MAX_BYTES:
            raise ValueError(
                f"Parol {cls.PASSWORD_MAX_BYTES} baytdan oshmasligi kerak"
            )

    # ---------- lifecycle ----------
    def __init__(self, data: dict, storage):
        self.id = data['id']
        self.name = data['name']
        self.email = data['email']
        self.password_hash = data['password_hash']
        self.role = data['role']
        self.company = data.get('company') or ''
        self.created_at = data.get('created_at')
        self.storage = storage

    def __repr__(self):
        return f'<{self.__class__.__name__} #{self.id} {self.email}>'

    # ---------- instance methods ----------
    def check_password(self, password: str) -> bool:
        """Joriy parolni tekshiradi."""
        return self.verify_password(password, self.password_hash)

    # ---------- record creation ----------
    @classmethod
    def _create_record(cls, storage, name, email, password, company=''):
        """
        Record yasaydi va saqlaydi. ROLE mavjud bo'lishi shart.
        Faqat subclass'lar orqali ishlaydi.
        """
        if cls.ROLE is None:
            raise TypeError(
                "User to'g'ridan-to'g'ri register qilolmaydi. "
                "Worker yoki WorkGiver dan foydalaning."
            )
        cls._validate(name, email, password)
        if storage.find_one(cls._COLLECTION, email=email):
            raise ValueError(f"Bu email allaqachon ro'yxatdan o'tgan: {email}")
        return storage.insert(cls._COLLECTION, {
            'name': name,
            'email': email,
            'password_hash': cls.hash_password(password),
            'role': cls.ROLE,
            'company': company,
            'created_at': int(time.time()),
        })

    # ---------- public API ----------
    @classmethod
    def register(cls, storage, name, email, password):
        """Yangi user yaratadi. Xato → ValueError yoki TypeError."""
        record = cls._create_record(storage, name, email, password)
        return cls(record, storage)

    @classmethod
    def authenticate(cls, storage, email, password):
        """
        Email + parol + rol mos kelsa → cls(record, storage).
        Aks holda → None. Xato sababi oshkor qilinmaydi.
        """
        if cls.ROLE is None:
            raise TypeError(
                "User.authenticate to'g'ridan-to'g'ri chaqirilmaydi. "
                "Worker yoki WorkGiver dan foydalaning."
            )
        record = storage.find_one(cls._COLLECTION, email=email)
        if not record:
            return None
        if record['role'] != cls.ROLE:
            return None
        if not cls.verify_password(password, record['password_hash']):
            return None
        return cls(record, storage)