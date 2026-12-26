import os
import sqlite3
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage import SQLStorage


if os.path.exists('test_storage.db'):
    os.remove('test_storage.db')

s = SQLStorage(path='test_storage.db')

# 1. insert user
u = s.insert('users', {
    'name': 'Test', 'email': 't@t.uz',
    'password_hash': 'x', 'role': 'worker', 'created_at': 100,
})
assert u['id'] == 1 and u['name'] == 'Test'
assert 'phone' not in u
print('✅ insert user:', u)

# 2. email UNIQUE
try:
    s.insert('users', {
        'name': 'Other', 'email': 't@t.uz',
        'password_hash': 'y', 'role': 'worker', 'created_at': 200,
    })
    raise AssertionError('duplicate email should raise')
except sqlite3.IntegrityError:
    print('✅ duplicate email → IntegrityError')

# 3-5. NOT NULL
try:
    s.insert('users', {'name': None, 'email': 'a@a.uz',
                       'password_hash': 'y', 'role': 'worker',
                       'created_at': 200})
    raise AssertionError('NULL name')
except sqlite3.IntegrityError:
    print('✅ NULL name → IntegrityError')

try:
    s.insert('users', {'name': 'X', 'password_hash': 'y',
                       'role': 'worker', 'created_at': 200})
    raise AssertionError('missing email')
except sqlite3.IntegrityError:
    print('✅ missing email → IntegrityError')

try:
    s.insert('users', {'name': 'X', 'email': 'b@b.uz',
                       'role': 'worker', 'created_at': 200})
    raise AssertionError('missing password_hash')
except sqlite3.IntegrityError:
    print('✅ missing password_hash → IntegrityError')

# 6-9. find_one, update
found = s.find_one('users', email='t@t.uz')
assert found and found['id'] == 1
print('✅ find_one')

upd = s.update('users', 1, name='Test2')
assert upd['name'] == 'Test2'
print('✅ update')

s.insert('users', {'name': 'Second', 'email': 'second@t.uz',
                   'password_hash': 'z', 'role': 'employer',
                   'company': 'Acme', 'created_at': 300})
try:
    s.update('users', 2, email='t@t.uz')
    raise AssertionError('update duplicate email')
except sqlite3.IntegrityError:
    print('✅ update duplicate email → IntegrityError')

try:
    s.update('users', 1, name=None)
    raise AssertionError('update NULL name')
except sqlite3.IntegrityError:
    print('✅ update NULL name → IntegrityError')

# 10. resumes worker_id UNIQUE
s.insert('resumes', {'worker_id': 1, 'full_name': 'Test',
                     'position': 'Dev', 'created_at': 100})
try:
    s.insert('resumes', {'worker_id': 1, 'full_name': 'Second',
                         'position': 'Manager', 'created_at': 200})
    raise AssertionError('duplicate worker_id')
except sqlite3.IntegrityError:
    print('✅ resume worker_id UNIQUE')

# 11. KeyError
try:
    s.all('nonexistent')
    raise AssertionError('KeyError expected')
except KeyError:
    print('✅ KeyError on unknown collection')

try:
    s.find('users', nonexistent='x')
    raise AssertionError('KeyError expected')
except KeyError:
    print('✅ KeyError on unknown filter field')

# 12. delete
assert s.delete('users', 1) is True
assert s.delete('users', 999) is False
print('✅ delete')

# 13. vacancy insert — no status, no paid
v = s.insert('vacancies', {
    'title': 'Dev', 'company': 'Acme', 'employer_id': 2,
    'category': 'IT va Telekom', 'region': 'Toshkent shahri',
    'salary': '5M', 'job_type': "To'liq stavka",
    'description': 'React', 'created_at': 100,
})
assert v['id']
assert 'status' not in v
assert 'paid' not in v
print('✅ vacancy insert (no status/paid)')

# 14. multiple filters
s.insert('vacancies', {
    'title': 'Sales', 'company': 'Beta', 'employer_id': 3,
    'category': 'Savdo', 'region': 'Samarqand',
    'salary': '3M', 'job_type': "To'liq stavka",
    'description': 'Mijozlar', 'created_at': 200,
})
assert len(s.find('vacancies', region='Samarqand')) == 1
assert len(s.find('vacancies', region='Toshkent shahri',
                  category='IT va Telekom')) == 1
print('✅ multiple filters on vacancies')

s.close()
os.remove('test_storage.db')
print('\n🎉 storage.py works')