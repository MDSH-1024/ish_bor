# storage.py
"""
ISH BOR — ma'lumotlar qatlami (PostgreSQL).
Faqat shu fayl DB bilan ishlaydi.
Ulanish: DATABASE_URL yoki PG* env (PGHOST, PGPORT, PGUSER, PGPASSWORD, PGDATABASE).
"""
import os
import threading

import psycopg
from psycopg.rows import dict_row


SCHEMA = {
    'users': [
        ('id',            'SERIAL PRIMARY KEY'),
        ('name',          'TEXT NOT NULL'),
        ('email',         'TEXT NOT NULL UNIQUE'),
        ('password_hash', 'TEXT NOT NULL'),
        ('role',          'TEXT NOT NULL'),
        ('company',       'TEXT'),
        ('created_at',    'INTEGER NOT NULL'),
    ],
    'admins': [
        ('id',            'SERIAL PRIMARY KEY'),
        ('name',          'TEXT NOT NULL'),
        ('email',         'TEXT NOT NULL UNIQUE'),
        ('password_hash', 'TEXT NOT NULL'),
        ('created_at',    'INTEGER NOT NULL'),
    ],
    'vacancies': [
        ('id',            'SERIAL PRIMARY KEY'),
        ('title',         'TEXT NOT NULL'),
        ('company',       'TEXT NOT NULL'),
        ('employer_id',   'INTEGER NOT NULL'),
        ('category',      'TEXT NOT NULL'),
        ('region',        'TEXT NOT NULL'),
        ('salary',        'TEXT NOT NULL'),
        ('job_type',      'TEXT NOT NULL'),
        ('description',   'TEXT NOT NULL'),
        ('created_at',    'INTEGER NOT NULL'),
    ],
    'applications': [
        ('id',            'SERIAL PRIMARY KEY'),
        ('vacancy_id',    'INTEGER NOT NULL'),
        ('worker_id',     'INTEGER NOT NULL'),
        ('message',       'TEXT'),
        ('created_at',    'INTEGER NOT NULL'),
    ],
    'resumes': [
        ('id',            'SERIAL PRIMARY KEY'),
        ('worker_id',     'INTEGER NOT NULL UNIQUE'),
        ('full_name',     'TEXT NOT NULL'),
        ('phone',         'TEXT'),
        ('position',      'TEXT NOT NULL'),
        ('experience',    'TEXT'),
        ('education',     'TEXT'),
        ('skills',        'TEXT'),
        ('created_at',    'INTEGER NOT NULL'),
    ],
    'saved_jobs': [
        ('id',            'SERIAL PRIMARY KEY'),
        ('worker_id',     'INTEGER NOT NULL'),
        ('vacancy_id',    'INTEGER NOT NULL'),
        ('created_at',    'INTEGER NOT NULL'),
    ],
}




class SQLStorage:
    def __init__(self, dbname=None, dsn=None):
        self._lock = threading.RLock()

        # Ulanish satrini aniqlash
        if dsn:
            conninfo = dsn
        elif dbname:
            conninfo = f"dbname={dbname}"
        elif os.environ.get('DATABASE_URL'):
            conninfo = os.environ['DATABASE_URL']
        else:
            conninfo = os.environ.get('PGDATABASE', 'ishbor')

        # Muhim: Neon uchun SSL va keepalive sozlamalari
        if 'sslmode' not in conninfo and 'neon.tech' in conninfo:
            conninfo += '?sslmode=require'

        # Ulanish puli: har safar tekshiradi va kerak bo'lsa yangi ulanish oladi
        self._pool = ConnectionPool(
            conninfo=conninfo,
            min_size=1,
            max_size=5,
            max_idle=300,          # 5 daqiqadan ortiq bo'sh ulanishni yopadi
            check=ConnectionPool.check_connection,  # ulanishni tekshiradi
            kwargs={"row_factory": dict_row, "autocommit": True},
        )
        self._init_schema()

    def _get_conn(self):
        """Puldan ishonchli ulanish oladi."""
        return self._pool.connection()

    def _init_schema(self):
        with self._lock:
            with self._get_conn() as conn:
                with conn.cursor() as cur:
                    for coll, fields in SCHEMA.items():
                        cols_sql = ', '.join(
                            f'{name} {definition}' for name, definition in fields
                        )
                        cur.execute(
                            f'CREATE TABLE IF NOT EXISTS {coll} ({cols_sql})'
                        )

    # Qolgan metodlarda `with self._get_conn() as conn:
    #     with conn.cursor() as cur:` o'rniga:
    # with self._get_conn() as conn:
    #     with conn.cursor() as cur:
    #         ... (kod o'zgarishsiz)
    # ---------- internal ----------
    def _init_schema(self):
        with self._lock:
            with self._get_conn() as conn:
                with conn.cursor() as cur: as cur:
                    for coll, fields in SCHEMA.items():
                        cols_sql = ', '.join(
                            f'{name} {definition}' for name, definition in fields
                        )
                        cur.execute(
                            f'CREATE TABLE IF NOT EXISTS {coll} ({cols_sql})'
                        )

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

    # ---------- public API ----------
    def insert(self, collection, record):
        self._check_collection(collection)
        rec = dict(record)
        rec.pop('id', None)
        valid = [name for name, _ in SCHEMA[collection] if name != 'id']
        fields = [f for f in valid if f in rec]
        if not fields:
            raise ValueError(f"Bo'sh yozuv: {collection}")
        values = [rec[f] for f in fields]
        placeholders = ','.join(['%s'] * len(fields))
        with self._lock:
            with self._get_conn() as conn:
    #     with conn.cursor() as cur: as cur:
                cur.execute(
                    f'INSERT INTO {collection} ({",".join(fields)}) '
                    f'VALUES ({placeholders}) RETURNING id',
                    values,
                )
                new_id = cur.fetchone()['id']
        return self.find_one(collection, id=new_id)

    def all(self, collection):
        self._check_collection(collection)
        with self._lock:
            with self._get_conn() as conn:
                with conn.cursor() as cur: as cur:
                    cur.execute(f'SELECT * FROM {collection}')
                    return [dict(r) for r in cur.fetchall()]

    def find(self, collection, **filters):
        self._check_collection(collection)
        self._check_filters(collection, filters)
        if not filters:
            return self.all(collection)
        conds, params = [], []
        for k, v in filters.items():
            if v is None:
                conds.append(f'{k} IS NULL')
            else:
                conds.append(f'{k}=%s')
                params.append(v)
        where = ' AND '.join(conds)
        with self._lock:
            with self._get_conn() as conn:
                with conn.cursor() as cur: as cur:
                    cur.execute(
                        f'SELECT * FROM {collection} WHERE {where}',
                        params,
                    )
                    return [dict(r) for r in cur.fetchall()]

    def find_one(self, collection, **filters):
        res = self.find(collection, **filters)
        return res[0] if res else None

    def update(self, collection, id, **fields):
        self._check_collection(collection)
        self._check_filters(collection, fields)
        fields = {k: v for k, v in fields.items() if k != 'id'}
        if not fields:
            return None
        sets = ', '.join(f'{k}=%s' for k in fields)
        with self._lock:
            with self._get_conn() as conn:
                with conn.cursor() as cur: as cur:
                    cur.execute(
                        f'UPDATE {collection} SET {sets} WHERE id=%s',
                        list(fields.values()) + [id],
                    )
            return self.find_one(collection, id=id)

    def delete(self, collection, id):
        self._check_collection(collection)
        with self._lock:
            with self._get_conn() as conn:
                with conn.cursor() as cur: as cur:
                    cur.execute(
                        f'DELETE FROM {collection} WHERE id=%s', (id,)
                    )
                    count = cur.rowcount
            return count > 0

    def reset(self):
        """Barcha jadvallarni tozalash (testlar uchun)."""
        with self._lock:
            with self._get_conn() as conn:
                with conn.cursor() as cur: as cur:
                    tables = ', '.join(SCHEMA.keys())
                    cur.execute(
                        f'TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE'
                    )

    def close(self):
        self._conn.close()