import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage import SQLStorage
from admin import Admin
from worker import Worker
from work_giver import WorkGiver


if os.path.exists('test_admin.db'):
    os.remove('test_admin.db')
s = SQLStorage('test_admin.db')

# setup
admin = Admin.create(s, 'Admin', 'admin@test.uz', 'admin123')
w1 = Worker.register(s, 'Ali',  'ali@t.uz',  'pw123456')
w2 = Worker.register(s, 'Vali', 'vali@t.uz', 'pw123456')
e1 = WorkGiver.register(s, 'Aziz', 'aziz@t.uz', 'pw123456', 'Acme')
e2 = WorkGiver.register(s, 'Bek',  'bek@t.uz',  'pw123456', 'Beta')

v1 = e1.post_job('Frontend', 'IT va Telekom', 'Toshkent shahri',
                 '5M', "To'liq stavka", 'desc')
v2 = e1.post_job('Sales', 'Savdo', 'Samarqand',
                 '3M', "To'liq stavka", 'desc')
v3 = e2.post_job('Designer', 'Marketing', 'Buxoro',
                 '4M', "To'liq stavka", 'desc')

w1.apply_to_job(v1['id'], 'msg1')
w2.apply_to_job(v1['id'], 'msg2')
w1.post_resume('Ali Valiyev', '90 123 45 67', 'Frontend dev',
               '5y', 'TATU', 'React')
w1.save_job(v1['id'])

# 1. Admin.create
assert admin.id and admin.email == 'admin@test.uz'
print(f'✅ Admin.create: {admin!r}')

try:
    Admin.create(s, 'X', 'admin@test.uz', 'pw123456')
    raise AssertionError('dup email')
except ValueError:
    print('✅ Admin.create dup email blocked')

try:
    Admin.create(s, 'X', 'x@test.uz', 'short')
    raise AssertionError('short password')
except ValueError:
    print('✅ Admin.create short password blocked')

a = Admin.authenticate(s, 'admin@test.uz', 'admin123')
assert a and a.id == admin.id
assert a.check_password('admin123')
assert not a.check_password('wrong')
print('✅ Admin.authenticate + check_password')

# auth isolation
assert Admin.authenticate(s, 'admin@test.uz', 'wrong') is None
assert Admin.authenticate(s, 'ali@t.uz', 'pw123456') is None
assert Worker.authenticate(s, 'admin@test.uz', 'admin123') is None
print('✅ auth isolation')

# read
assert len(admin.list_users()) == 4
assert len(admin.list_employers()) == 2
print('✅ list_users + list_employers')

assert len(admin.list_vacancies()) == 3
print('✅ list_vacancies')

# delete_vacancy
v_tmp = e2.post_job('Tmp', 'IT va Telekom', 'Toshkent shahri',
                    '5M', "To'liq stavka", 'desc')
assert admin.delete_vacancy(v_tmp['id']) is True
assert s.find_one('vacancies', id=v_tmp['id']) is None
print('✅ delete_vacancy')

try:
    admin.delete_vacancy(999)
    raise AssertionError('missing')
except ValueError:
    print('✅ delete_vacancy missing')

# change_user_role
res = admin.change_user_role(w1.id, 'employer')
assert res['role'] == 'employer'
res = admin.change_user_role(w1.id, 'worker')
assert res['role'] == 'worker'
print('✅ change_user_role worker ↔ employer')

try:
    admin.change_user_role(w1.id, 'admin')
    raise AssertionError('admin role not allowed')
except ValueError:
    print('✅ change_user_role → admin blocked')

try:
    admin.change_user_role(999, 'worker')
    raise AssertionError('missing')
except ValueError:
    print('✅ change_user_role missing')

# delete_user worker cascade
assert len(s.find('applications', worker_id=w1.id)) == 1
assert len(s.find('resumes', worker_id=w1.id)) == 1
assert len(s.find('saved_jobs', worker_id=w1.id)) == 1

assert admin.delete_user(w1.id) is True
assert s.find_one('users', id=w1.id) is None
assert len(s.find('applications', worker_id=w1.id)) == 0
assert len(s.find('resumes', worker_id=w1.id)) == 0
assert len(s.find('saved_jobs', worker_id=w1.id)) == 0
print('✅ delete_user worker cascade')

# delete_user employer cascade (e2)
assert admin.delete_user(e2.id) is True
assert s.find_one('users', id=e2.id) is None
assert s.find_one('vacancies', id=v3['id']) is None
print('✅ delete_user employer cascade')

# delete_user employer cascade (e1: 2 vacancies + apps to v1)
assert len(s.find('applications', vacancy_id=v1['id'])) == 1  # w2's
assert admin.delete_user(e1.id) is True
assert s.find_one('users', id=e1.id) is None
assert s.find_one('vacancies', id=v1['id']) is None
assert len(s.find('applications', vacancy_id=v1['id'])) == 0
print('✅ delete_user employer + apps to vacancies')

# w2 survived
assert s.find_one('users', id=w2.id) is not None
print('✅ w2 survived cascade')

try:
    admin.delete_user(999)
    raise AssertionError('missing')
except ValueError:
    print('✅ delete_user missing')

# statistics
stats = admin.statistics()
assert stats['total_users'] == 1
assert stats['workers'] == 1
assert stats['employers'] == 0
assert stats['total_vacancies'] == 0
assert stats['total_applications'] == 0
assert set(stats.keys()) == {'total_users', 'workers', 'employers',
                              'total_vacancies', 'total_applications'}
print(f'✅ statistics: {stats}')

s.close()
os.remove('test_admin.db')
print('\n🎉 Admin class works')