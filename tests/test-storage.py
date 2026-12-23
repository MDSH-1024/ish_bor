import os
import sqlite3
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage import SQLStorage


if os.path.exists('test_storage.db'):
    os.remove('test_storage.db')

s = SQLStorage(path='test_storage.db')

# 1. insert — to'g'ri
u = s.insert('users', {
    'name': 'Test',
    'email': 't@t.uz',
    'password_hash': 'x',
    'role': 'worker',
    'created_at': 100,
})
assert u['id'] == 1
assert u['name'] == 'Test'
assert 'phone' not in u, "phone should not be in users schema"
print('✅ insert:', u)

# 2. email UNIQUE
try:
    s.insert('users', {
        'name': 'Other', 'email': 't@t.uz',
        'password_hash': 'y', 'role': 'worker', 'created_at': 200,
    })
    raise AssertionError('duplicate email should raise IntegrityError')
except sqlite3.IntegrityError:
    print('✅ duplicate email → IntegrityError')

# 3. name NOT NULL
try:
    s.insert('users', {
        'name': None, 'email': 'a@a.uz',
        'password_hash': 'y', 'role': 'worker', 'created_at': 200,
    })
    raise AssertionError('NULL name should raise IntegrityError')
except sqlite3.IntegrityError:
    print('✅ NULL name → IntegrityError')

# 4. email NOT NULL
try:
    s.insert('users', {
        'name': 'X', 'password_hash': 'y',
        'role': 'worker', 'created_at': 200,
    })
    raise AssertionError('missing email should raise IntegrityError')
except sqlite3.IntegrityError:
    print('✅ missing email → IntegrityError')

# 5. password_hash NOT NULL
try:
    s.insert('users', {
        'name': 'X', 'email': 'b@b.uz',
        'role': 'worker', 'created_at': 200,
    })
    raise AssertionError('missing password_hash should raise IntegrityError')
except sqlite3.IntegrityError:
    print('✅ missing password_hash → IntegrityError')

# 6. find_one
found = s.find_one('users', email='t@t.uz')
assert found and found['id'] == 1
print('✅ find_one:', found)

# 7. update
upd = s.update('users', 1, name='Test2')
assert upd['name'] == 'Test2'
print('✅ update')

# 8. update — email unique buzilsa → IntegrityError
s.insert('users', {
    'name': 'Second', 'email': 'second@t.uz',
    'password_hash': 'z', 'role': 'employer',
    'company': 'Acme', 'created_at': 300,
})
try:
    s.update('users', 2, email='t@t.uz')
    raise AssertionError('update to duplicate email should raise IntegrityError')
except sqlite3.IntegrityError:
    print('✅ update duplicate email → IntegrityError')

# 9. update — NOT NULL ni buzish
try:
    s.update('users', 1, name=None)
    raise AssertionError('update to NULL name should raise IntegrityError')
except sqlite3.IntegrityError:
    print('✅ update NULL name → IntegrityError')

# 10. paid DEFAULT 0
v = s.insert('vacancies', {
    'title': 'Dev', 'company': 'A', 'employer_id': 1,
    'category': 'IT', 'region': 'Toshkent', 'salary': '5M',
    'job_type': "To'liq", 'description': 'x',
    'status': 'pending', 'created_at': 100,
    # paid berilmadi
})
assert v['paid'] == 0, f"expected default paid=0, got {v['paid']}"
print('✅ paid default 0')

# 11. resumes — worker_id UNIQUE
s.insert('resumes', {
    'worker_id': 1, 'full_name': 'Test User',
    'position': 'Dev', 'created_at': 100,
    # phone berilmadi — optional
})
try:
    s.insert('resumes', {
        'worker_id': 1, 'full_name': 'Second',
        'position': 'Manager', 'created_at': 200,
    })
    raise AssertionError('duplicate worker_id should raise IntegrityError')
except sqlite3.IntegrityError:
    print('✅ resume worker_id UNIQUE')

# 12. KeyError — noto'g'ri kolleksiya / maydon
try:
    s.all('nonexistent')
    raise AssertionError('should raise KeyError')
except KeyError:
    print('✅ KeyError on unknown collection')

try:
    s.find('users', nonexistent='x')
    raise AssertionError('should raise KeyError')
except KeyError:
    print('✅ KeyError on unknown filter field')

# 13. delete
assert s.delete('users', 1) is True
assert s.delete('users', 999) is False
print('✅ delete')

s.close()
os.remove('test_storage.db')
print('\n🎉 storage.py works — constraints enforced')