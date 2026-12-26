# storage.py
"""
ISH BOR — ma'lumotlar qatlami.
Faqat SQLite bilan ishlaydi.
Kelajakda PostgreSQL ga o'tish uchun faqat shu faylni o'zgartirish kifoya.
"""
import sqlite3
import threading


# Har bir jadval: [(ustun_nomi, SQL_ta'rifi), ...]
# NOT NULL — majburiy maydon (bo'sh/None bo'lmaydi)
# UNIQUE   — takrorlanmas
SCHEMA = {
    'users': [
        ('id',             'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('name',           'TEXT NOT NULL'),
        ('email',          'TEXT NOT NULL UNIQUE'),
        ('password_hash',  'TEXT NOT NULL'),
        ('role',           'TEXT NOT NULL'),
        ('company',        'TEXT'),
        ('created_at',     'INTEGER NOT NULL'),
    ],
    'admins': [
        ('id',             'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('name',           'TEXT NOT NULL'),
        ('email',          'TEXT NOT NULL UNIQUE'),
        ('password_hash',  'TEXT NOT NULL'),
        ('created_at',     'INTEGER NOT NULL'),
    ],
    'vacancies': [
        ('id',             'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('title',          'TEXT NOT NULL'),
        ('company',        'TEXT NOT NULL'),
        ('employer_id',    'INTEGER NOT NULL'),
        ('category',       'TEXT NOT NULL'),
        ('region',         'TEXT NOT NULL'),
        ('salary',         'TEXT NOT NULL'),
        ('job_type',       'TEXT NOT NULL'),
        ('description',    'TEXT NOT NULL'),
        ('status',         'TEXT NOT NULL'),
        ('paid',           'INTEGER NOT NULL DEFAULT 0'),
        ('created_at',     'INTEGER NOT NULL'),
    ],
    'applications': [
        ('id',             'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('vacancy_id',     'INTEGER NOT NULL'),
        ('worker_id',      'INTEGER NOT NULL'),
        ('message',        'TEXT'),
        ('created_at',     'INTEGER NOT NULL'),
    ],
    'resumes': [
        ('id',             'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('worker_id',      'INTEGER NOT NULL UNIQUE'),
        ('full_name',      'TEXT NOT NULL'),
        ('phone',          'TEXT'),                # kontakt — ixtiyoriy
        ('position',       'TEXT NOT NULL'),
        ('experience',     'TEXT'),
        ('education',      'TEXT'),
        ('skills',         'TEXT'),
        ('created_at',     'INTEGER NOT NULL'),
    ],
    'saved_jobs': [
        ('id',             'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('worker_id',      'INTEGER NOT NULL'),
        ('vacancy_id',     'INTEGER NOT NULL'),
        ('created_at',     'INTEGER NOT NULL'),
    ],
    'payments': [
        ('id',             'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('user_id',        'INTEGER NOT NULL'),
        ('payment_type',   'TEXT NOT NULL'),
        ('title',          'TEXT NOT NULL'),
        ('amount',         'INTEGER NOT NULL'),
        ('status',         'TEXT NOT NULL'),
        ('created_at',     'INTEGER NOT NULL'),
    ],
}


class SQLStorage:
    """SQLite3 fayliga saqlaydi. Yagona storage implementatsiyasi."""

    def __init__(self, path='ishbor.db'):
        self.path = path
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self._init_schema()

    # ---------- internal ----------
    def _init_schema(self):
        for coll, fields in SCHEMA.items():
            cols_sql = ', '.join(f'{name} {definition}'
                                 for name, definition in fields)
            self._conn.execute(
                f'CREATE TABLE IF NOT EXISTS {coll} ({cols_sql})'
            )
        self._conn.commit()

    def _check_collection(self, collection):
        if collection not in SCHEMA:
            raise KeyError(f"Noma'lum kolleksiya: {collection}")

    def _field_names(self, collection):
        return [name for name, _ in SCHEMA[collection]]

    def _check_filters(self, collection, filters):
        valid = set(self._field_names(collection))
        for k in filters:
            if k not in valid:
                raise KeyError(
                    f"'{collection}' da bunday maydon yo'q: {k}"
                )

    @staticmethod
    def _row(row):
        return dict(row) if row else None

    # ---------- public API ----------
    def insert(self, collection, record):
        """
        Yangi yozuv qo'shadi. id avtomatik.
        Faqat record'da mavjud maydonlar INSERT qilinadi — qolganlari
        SQLite DEFAULT'idan oladi yoki NOT NULL buzilsa IntegrityError.
        """
        self._check_collection(collection)
        rec = dict(record)
        rec.pop('id', None)  # AUTOINCREMENT
        valid = [name for name, _ in SCHEMA[collection] if name != 'id']
        fields = [f for f in valid if f in rec]
        if not fields:
            raise ValueError(f"Bo'sh yozuv: {collection}")
        values = [rec[f] for f in fields]
        placeholders = ','.join('?' * len(fields))
        with self._lock:
            cur = self._conn.execute(
                f'INSERT INTO {collection} ({",".join(fields)}) '
                f'VALUES ({placeholders})',
                values
            )
            new_id = cur.lastrowid
            self._conn.commit()
        return self.find_one(collection, id=new_id)

    def all(self, collection):
        """Kolleksiyadagi hamma yozuvlarni qaytaradi."""
        self._check_collection(collection)
        rows = self._conn.execute(
            f'SELECT * FROM {collection}'
        ).fetchall()
        return [self._row(r) for r in rows]

    def find(self, collection, **filters):
        """Filtrga mos yozuvlar. Bo'sh filtr = hammasi."""
        self._check_collection(collection)
        self._check_filters(collection, filters)
        if not filters:
            return self.all(collection)
        where = ' AND '.join(f'{k}=?' for k in filters)
        rows = self._conn.execute(
            f'SELECT * FROM {collection} WHERE {where}',
            list(filters.values())
        ).fetchall()
        return [self._row(r) for r in rows]

    def find_one(self, collection, **filters):
        """Birinchi mos yozuv yoki None."""
        res = self.find(collection, **filters)
        return res[0] if res else None

    def update(self, collection, id, **fields):
        """Yozuvni yangilaydi. id ni o'zgartirib bo'lmaydi."""
        self._check_collection(collection)
        self._check_filters(collection, fields)
        fields = {k: v for k, v in fields.items() if k != 'id'}
        if not fields:
            return None
        sets = ', '.join(f'{k}=?' for k in fields)
        
        with self._lock:
            self._conn.execute(
                f'UPDATE {collection} SET {sets} WHERE id=?',
                list(fields.values()) + [id]
            )
            self._conn.commit()
        return self.find_one(collection, id=id)

    def delete(self, collection, id):
        """Yozuvni o'chiradi. True = o'chdi, False = topilmadi."""
        self._check_collection(collection)
        with self._lock:
            cur = self._conn.execute(
                f'DELETE FROM {collection} WHERE id=?', (id,)
            )
            self._conn.commit()
        return cur.rowcount > 0

    def close(self):
        """Ulanishni yopadi."""
        self._conn.close()