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

# ===================== SETUP =====================
# B modeli (post-moderation):
#   post_job → pending_payment → pay_vacancy → approved (darhol)
#   reject_vacancy: approved → rejected (draft/pending_payment dan mumkin emas)

admin = Admin.create(s, 'Admin', 'admin@test.uz', 'admin123')
w1 = Worker.register(s, 'Ali',  'ali@t.uz',  'pw123456')
w2 = Worker.register(s, 'Vali', 'vali@t.uz', 'pw123456')
e1 = WorkGiver.register(s, 'Aziz', 'aziz@t.uz', 'pw123456', 'Acme')
e2 = WorkGiver.register(s, 'Bek',  'bek@t.uz',  'pw123456', 'Beta')

# 5 ta vakansiya (har xil status)
v_draft = e1.post_job('Draft', 'IT va Telekom', 'Toshkent shahri',
                      '5M', "To'liq stavka", 'desc')               # pending_payment
v_approved1 = e1.pay_vacancy(
    e1.post_job('Approved1', 'IT va Telekom', 'Toshkent shahri',
                '5M', "To'liq stavka", 'desc')['id'])             # approved
v_approved2 = e1.pay_vacancy(
    e1.post_job('Approved2', 'Savdo', 'Samarqand',
                '3M', "To'liq stavka", 'desc')['id'])             # approved
v_rejected = admin.reject_vacancy(
    e1.pay_vacancy(
        e1.post_job('Rejected1', 'Moliya', 'Buxoro',
                    '4M', "To'liq stavka", 'desc')['id'])['id'])   # rejected
v_e2 = e2.pay_vacancy(
    e2.post_job('E2Job', 'IT va Telekom', 'Toshkent shahri',
                '6M', "To'liq stavka", 'desc')['id'])             # approved

# Arizalar + rezyume + saved
w1.apply_to_job(v_approved1['id'], 'msg1')
w2.apply_to_job(v_approved1['id'], 'msg2')
w1.post_resume('Ali Valiyev', '90 123 45 67', 'Frontend dev',
               '5y', 'TATU', 'React')
w1.save_job(v_approved1['id'])

# ===================== TESTS =====================

# --- 1-4: Admin.create + auth ---
assert admin.id and admin.email == 'admin@test.uz'
print(f'✅ Admin.create: {admin!r}')

try:
    Admin.create(s, 'X', 'admin@test.uz', 'pw123456')
    raise AssertionError('dup email should raise')
except ValueError:
    print('✅ Admin.create dup email blocked')

try:
    Admin.create(s, 'X', 'x@test.uz', 'short')
    raise AssertionError('short password should raise')
except ValueError:
    print('✅ Admin.create short password blocked')

a = Admin.authenticate(s, 'admin@test.uz', 'admin123')
assert a and a.id == admin.id
assert a.check_password('admin123')
assert not a.check_password('wrong')
print('✅ Admin.authenticate + check_password')

# --- 5-7: auth isolation ---
assert Admin.authenticate(s, 'admin@test.uz', 'wrong') is None
assert Admin.authenticate(s, 'ali@t.uz', 'pw123456') is None
assert Worker.authenticate(s, 'admin@test.uz', 'admin123') is None
print('✅ auth isolation (admins jadvali vs users jadvali)')

# --- 8-9: list_users + list_employers ---
assert len(admin.list_users()) == 4
assert len(admin.list_employers()) == 2
print('✅ list_users (4) + list_employers (2)')

# --- 10-14: list_vacancies + filters ---
assert len(admin.list_vacancies()) == 5
assert len(admin.list_vacancies(status='pending_payment')) == 1
assert len(admin.list_vacancies(status='approved')) == 3
assert len(admin.list_vacancies(status='rejected')) == 1
print('✅ list_vacancies + filters')

# --- 15: list_payments ---
assert len(admin.list_payments()) == 4
print('✅ list_payments (4)')

# --- 16: reject_vacancy — approved → rejected ---
v_temp = e2.pay_vacancy(
    e2.post_job('Temp', 'IT va Telekom', 'Toshkent shahri',
                '5M', "To'liq stavka", 'desc')['id'])
r = admin.reject_vacancy(v_temp['id'])
assert r['status'] == 'rejected'
print('✅ reject_vacancy approved → rejected')

# --- 17: reject_vacancy — pending_payment → xato ---
try:
    admin.reject_vacancy(v_draft['id'])
    raise AssertionError('draft should not be rejectable')
except ValueError:
    print('✅ reject_vacancy pending_payment → ValueError')

# --- 18: reject_vacancy — already rejected ---
try:
    admin.reject_vacancy(v_temp['id'])
    raise AssertionError('already rejected should raise')
except ValueError:
    print('✅ reject_vacancy already rejected → ValueError')

# --- 19: reject_vacancy — missing ---
try:
    admin.reject_vacancy(999)
    raise AssertionError('missing should raise')
except ValueError:
    print('✅ reject_vacancy missing → ValueError')

# --- 20-21: delete_vacancy ---
assert admin.delete_vacancy(v_temp['id']) is True
assert s.find_one('vacancies', id=v_temp['id']) is None
print('✅ delete_vacancy')

try:
    admin.delete_vacancy(999)
    raise AssertionError('missing should raise')
except ValueError:
    print('✅ delete_vacancy missing → ValueError')

# --- 22-24: change_user_role ---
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
    raise AssertionError('missing should raise')
except ValueError:
    print('✅ change_user_role missing → ValueError')

# --- 25: delete_user — worker cascade ---
assert len(s.find('applications', worker_id=w1.id)) == 1
assert len(s.find('resumes', worker_id=w1.id)) == 1
assert len(s.find('saved_jobs', worker_id=w1.id)) == 1

assert admin.delete_user(w1.id) is True
assert s.find_one('users', id=w1.id) is None
assert len(s.find('applications', worker_id=w1.id)) == 0
assert len(s.find('resumes', worker_id=w1.id)) == 0
assert len(s.find('saved_jobs', worker_id=w1.id)) == 0
print('✅ delete_user (worker cascade)')

# --- 26: delete_user — employer cascade (e2: 1 vacancy + 2 payments) ---
assert admin.delete_user(e2.id) is True
assert s.find_one('users', id=e2.id) is None
assert s.find_one('vacancies', id=v_e2['id']) is None
print('✅ delete_user (employer cascade)')

# --- 27: delete_user — employer cascade (e1: 4 vacancies + apps) ---
assert len(s.find('applications', vacancy_id=v_approved1['id'])) == 1
assert admin.delete_user(e1.id) is True
assert s.find_one('users', id=e1.id) is None
assert s.find_one('vacancies', id=v_approved1['id']) is None
assert len(s.find('applications', vacancy_id=v_approved1['id'])) == 0
print('✅ delete_user (employer + apps to vacancies deleted)')

# w2 tirik qoldi (arizasi o'chdi, lekin o'zi emas)
assert s.find_one('users', id=w2.id) is not None
print('✅ w2 (worker) survived cascade')

# --- 28: delete_user — missing ---
try:
    admin.delete_user(999)
    raise AssertionError('missing should raise')
except ValueError:
    print('✅ delete_user missing → ValueError')

# --- 29: statistics ---
stats = admin.statistics()
assert stats['total_users'] == 1            # faqat w2
assert stats['workers'] == 1
assert stats['employers'] == 0
assert stats['total_vacancies'] == 0
assert stats['pending_payment_vacancies'] == 0
assert stats['approved_vacancies'] == 0
assert stats['rejected_vacancies'] == 0
assert stats['total_applications'] == 0
assert stats['total_payments'] == 0
assert stats['total_income'] == 0
assert 'pending_vacancies' not in stats     # B modeli — bu kalit yo'q
print(f'✅ statistics: {stats}')

s.close()
os.remove('test_admin.db')
print('\n🎉 Admin class works (post-moderation B)')