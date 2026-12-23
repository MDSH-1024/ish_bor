import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage import SQLStorage
from user import User


# Test uchun subclass'lar — ROLE berish kerak
class _Worker(User):
    ROLE = 'worker'

class _Employer(User):
    ROLE = 'employer'


if os.path.exists('test_user.db'):
    os.remove('test_user.db')
s = SQLStorage(path='test_user.db')

# 1. hash / verify
h = User.hash_password('secret')
assert User.verify_password('secret', h)
assert not User.verify_password('wrong', h)
assert not User.verify_password('secret', '')
assert not User.verify_password('secret', 'garbage-no-dollar')
assert not User.verify_password('secret', 'salt$not-a-hex')
assert User.hash_password('secret') != User.hash_password('secret')  # salt
print('✅ hash / verify / salt / timing-safe')

# 2. User.register to'g'ridan-to'g'ri → TypeError
try:
    User.register(s, 'X', 'x@x.uz', 'pw123456')
    raise AssertionError('should raise TypeError')
except TypeError:
    print('✅ User.register blocked (TypeError)')

# 3. User.authenticate to'g'ridan-to'g'ri → TypeError
try:
    User.authenticate(s, 'x@x.uz', 'pw123456')
    raise AssertionError('should raise TypeError')
except TypeError:
    print('✅ User.authenticate blocked (TypeError)')

# 4. register — muvaffaqiyatli
w = _Worker.register(s, 'Ali', 'ali@t.uz', 'pw123456')
assert w.id == 1
assert w.role == 'worker'
assert w.company == ''
print(f'✅ register: {w!r}')

# 5. register — email band
try:
    _Worker.register(s, 'Other', 'ali@t.uz', 'pw123456')
    raise AssertionError('duplicate email should raise ValueError')
except ValueError as e:
    print(f'✅ duplicate email blocked: {e}')

# 6. register — bo'sh ism
try:
    _Worker.register(s, '  ', 'b@t.uz', 'pw123456')
    raise AssertionError('empty name should raise ValueError')
except ValueError:
    print('✅ empty name blocked')

# 7. register — email format
try:
    _Worker.register(s, 'X', 'no-at-sign', 'pw123456')
    raise AssertionError('bad email should raise ValueError')
except ValueError:
    print('✅ bad email blocked')

# 8. register — qisqa parol
try:
    _Worker.register(s, 'X', 'c@t.uz', '123')
    raise AssertionError('short password should raise ValueError')
except ValueError:
    print('✅ short password blocked')

# 9. authenticate — to'g'ri
u = _Worker.authenticate(s, 'ali@t.uz', 'pw123456')
assert u and u.id == w.id
assert isinstance(u, _Worker)
print(f'✅ authenticate: {u!r}')

# 10. authenticate — noto'g'ri parol
assert _Worker.authenticate(s, 'ali@t.uz', 'wrong') is None
print('✅ wrong password → None')

# 11. authenticate — noto'g'ri email
assert _Worker.authenticate(s, 'nobody@t.uz', 'pw123456') is None
print('✅ unknown email → None')

# 12. authenticate — rol mos emas
assert _Employer.authenticate(s, 'ali@t.uz', 'pw123456') is None
print('✅ wrong role → None')

# 13. check_password
assert u.check_password('pw123456')
assert not u.check_password('wrong')
print('✅ check_password')

# 14. Employer ham xuddi shu class — company bilan
e = _Employer.register(s, 'Aziz', 'aziz@t.uz', 'pw123456')
assert e.role == 'employer'
assert e.company == ''  # company='' default
print(f'✅ employer register: {e!r}')

# 15. _create_record — company kwargs
e2 = _Employer._create_record(s, 'Bek', 'bek@t.uz', 'pw123456', company='Acme')
assert e2['company'] == 'Acme'
print('✅ _create_record company kwarg')

# 16. DB'da parol hash, ochiq emas
record = s.find_one('users', email='ali@t.uz')
assert 'pw123456' not in record['password_hash']
assert '$' in record['password_hash']
print('✅ password stored as hash, not plaintext')

s.close()
os.remove('test_user.db')
print('\n🎉 User class works')