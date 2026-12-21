import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage import SQLStorage


# Test bazasi — alohida fayl
if os.path.exists('test_storage.db'):
    os.remove('test_storage.db')

s = SQLStorage(path='test_storage.db')

# 1. insert
u = s.insert('users', {
    'name': 'Test', 'email': 't@t.uz', 'phone': '123',
    'password_hash': 'x', 'role': 'worker',
})
assert u['id'] == 1
assert u['name'] == 'Test'
print('✅ insert:', u)

# 2. find_one
found = s.find_one('users', email='t@t.uz')
assert found and found['id'] == 1
print('✅ find_one:', found)

# 3. find (bo'sh filtr → hammasi)
assert len(s.find('users')) == 1
print('✅ find (empty):', s.find('users'))

# 4. update
updated = s.update('users', 1, name='Test2')
assert updated['name'] == 'Test2'
print('✅ update:', updated)

# 5. update — id ni o'zgartirib bo'lmaydi
updated2 = s.update('users', 1, id=999, name='Test3')
assert updated2['id'] == 1 and updated2['name'] == 'Test3'
print('✅ update ignores id change')

# 6. noto'g'ri kolleksiya → KeyError
try:
    s.all('nonexistent')
    raise AssertionError('should raise KeyError')
except KeyError:
    print('✅ KeyError on unknown collection')

# 7. noto'g'ri filtr → KeyError
try:
    s.find('users', nonexistent='x')
    raise AssertionError('should raise KeyError')
except KeyError:
    print('✅ KeyError on unknown filter field')

# 8. bo'lmagan id → None / False
assert s.update('users', 999, name='X') is None
assert s.delete('users', 999) is False
print('✅ missing id: update=None, delete=False')

# 9. delete
assert s.delete('users', 1) is True
assert s.all('users') == []
print('✅ delete')

# 10. bir nechta yozuv + filtr
s.insert('vacancies', {
    'title': 'Dev', 'company': 'A', 'employer_id': 1,
    'category': 'IT', 'region': 'Toshkent', 'salary': '5M',
    'job_type': "To'liq", 'description': 'x',
    'status': 'approved', 'paid': 1, 'created_at': 100,
})
s.insert('vacancies', {
    'title': 'Sales', 'company': 'B', 'employer_id': 2,
    'category': 'Savdo', 'region': 'Samarqand', 'salary': '3M',
    'job_type': "To'liq", 'description': 'y',
    'status': 'pending', 'paid': 1, 'created_at': 200,
})
assert len(s.find('vacancies', status='approved')) == 1
assert len(s.find('vacancies', region='Samarqand')) == 1
assert len(s.find('vacancies', status='approved', region='Toshkent')) == 1
print('✅ multiple filters')

s.close()
os.remove('test_storage.db')
print('\n🎉 storage.py works')