# storage.py
"""
ISH BOR — ma'lumotlar qatlami.
Faqat SQLite bilan ishlaydi.
Kelajakda PostgreSQL ga o'tish uchun faqat shu faylni o'zgartirish kifoya.
"""
import sqlite3


SCHEMA = {
    'users':        ['id', 'name', 'email', 'phone', 'password_hash',
                     'role', 'company', 'created_at'],
    'admins':       ['id', 'name', 'email', 'phone', 'password_hash',
                     'created_at'],
    'vacancies':    ['id', 'title', 'company', 'employer_id', 'category',
                     'region', 'salary', 'job_type', 'description',
                     'status', 'paid', 'created_at'],
    'applications': ['id', 'vacancy_id', 'worker_id', 'message', 'created_at'],
    'resumes':      ['id', 'worker_id', 'full_name', 'phone', 'position',
                     'experience', 'education', 'skills', 'created_at'],
    'saved_jobs':   ['id', 'worker_id', 'vacancy_id', 'created_at'],
    'payments':     ['id', 'user_id', 'payment_type', 'title',
                     'amount', 'status', 'created_at'],
}

INT_FIELDS = {'amount', 'employer_id', 'worker_id', 'vacancy_id',
              'user_id', 'paid', 'created_at'}


class SQLStorage:
    """SQLite3 fayliga saqlaydi. Yagona storage implementatsiyasi."""

    def __init__(self, path='ishbor.db'):
        self.path = path
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    # ---------- internal ----------
    def _init_schema(self):
        for coll, fields in SCHEMA.items():
            cols = []
            for f in fields:
                if f == 'id':
                    cols.append('id INTEGER PRIMARY KEY AUTOINCREMENT')
                elif f in INT_FIELDS:
                    cols.append(f'{f} INTEGER')
                else:
                    cols.append(f'{f} TEXT')
            self._conn.execute(
                f'CREATE TABLE IF NOT EXISTS {coll} ({", ".join(cols)})'
            )
        self._conn.commit()

    def _check_collection(self, collection):
        if collection not in SCHEMA:
            raise KeyError(f"Noma'lum kolleksiya: {collection}")

    def _check_filters(self, collection, filters):
        for k in filters:
            if k not in SCHEMA[collection]:
                raise KeyError(
                    f"'{collection}' da bunday maydon yo'q: {k}"
                )

    @staticmethod
    def _row(row):
        return dict(row) if row else None

    # ---------- public API ----------
    def insert(self, collection, record):
        """Yangi yozuv qo'shadi. id avtomatik. To'liq yozuvni qaytaradi."""
        self._check_collection(collection)
        rec = dict(record)
        rec.pop('id', None)  # AUTOINCREMENT
        fields = [k for k in SCHEMA[collection] if k != 'id']
        values = [rec.get(f) for f in fields]
        placeholders = ','.join('?' * len(fields))
        cur = self._conn.execute(
            f'INSERT INTO {collection} ({",".join(fields)}) '
            f'VALUES ({placeholders})',
            values
        )
        self._conn.commit()
        return self.find_one(collection, id=cur.lastrowid)

    def all(self, collection):
        """Kolleksiyadagi hamma yozuvlarni qaytaradi."""
        self._check_collection(collection)
        rows = self._conn.execute(f'SELECT * FROM {collection}').fetchall()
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
        self._conn.execute(
            f'UPDATE {collection} SET {sets} WHERE id=?',
            list(fields.values()) + [id]
        )
        self._conn.commit()
        return self.find_one(collection, id=id)

    def delete(self, collection, id):
        """Yozuvni o'chiradi. True = o'chdi, False = topilmadi."""
        self._check_collection(collection)
        cur = self._conn.execute(
            f'DELETE FROM {collection} WHERE id=?', (id,)
        )
        self._conn.commit()
        return cur.rowcount > 0

    def close(self):
        """Ulanishni yopadi. Dastur tugaganda chaqiriladi."""
        self._conn.close()