import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage import SQLStorage
from work_giver import WorkGiver
from worker import Worker


if os.path.exists('test_work_giver.db'):
    os.remove('test_work_giver.db')
s = SQLStorage('test_work_giver.db')

# ---- setup ----
wg  = WorkGiver.register(s, 'Aziz', 'aziz@t.uz', 'pw123456', 'Acme MChJ')
wg2 = WorkGiver.register(s, 'Bek',  'bek@t.uz',  'pw123456', 'Beta')
w   = Worker.register(s, 'Ali', 'ali@t.uz', 'pw123456')

# 1. register — bo'sh kompaniya
try:
    WorkGiver.register(s, 'X', 'x@t.uz', 'pw123456', '')
    raise AssertionError('empty company should raise')
except ValueError:
    print('✅ register empty company blocked')

# 2. register — success
assert wg.role == 'employer'
assert wg.company == 'Acme MChJ'
print(f'✅ register: {wg!r}')

# 3. post_job → draft
job = wg.post_job(
    'Frontend dasturchi',
    'IT va Telekom',
    'Toshkent shahri',
    "5 000 000 so'm",
    "To'liq stavka",
    'React bilan ishlash tajribasi',
)
assert job['status'] == 'pending_payment'
assert job['paid'] == 0
assert job['employer_id'] == wg.id
assert job['company'] == 'Acme MChJ'
print('✅ post_job → draft (pending_payment, paid=0)')

# 4-7. post_job validation
for bad_args, msg in [
    (('', 'IT va Telekom', 'Toshkent shahri', '5M', "To'liq stavka", 'd'), 'empty title'),
    (('T', 'Yomon kategoriya', 'Toshkent shahri', '5M', "To'liq stavka", 'd'), 'bad category'),
    (('T', 'IT va Telekom', 'Yomon region', '5M', "To'liq stavka", 'd'), 'bad region'),
    (('T', 'IT va Telekom', 'Toshkent shahri', '5M', 'Yomon tur', 'd'), 'bad job_type'),
    (('T', 'IT va Telekom', 'Toshkent shahri', '', "To'liq stavka", 'd'), 'empty salary'),
    (('T', 'IT va Telekom', 'Toshkent shahri', '5M', "To'liq stavka", ''), 'empty desc'),
]:
    try:
        wg.post_job(*bad_args)
        raise AssertionError(f'{msg} should raise')
    except ValueError:
        print(f'✅ post_job {msg} blocked')

# 8. my_jobs
assert len(wg.my_jobs()) == 1
assert len(wg.my_jobs(status='pending_payment')) == 1
assert len(wg.my_jobs(status='pending')) == 0
print('✅ my_jobs (all + filter)')

# 9. pay_vacancy
paid = wg.pay_vacancy(job['id'])
assert paid['status'] == 'approved'
assert paid['paid'] == 1
print('✅ pay_vacancy → approved, paid=1')

# 10. pay_vacancy again → ValueError
try:
    wg.pay_vacancy(job['id'])
    raise AssertionError('already paid should raise')
except ValueError:
    print('✅ pay_vacancy already paid → ValueError')

# 11. pay_vacancy not owner
try:
    wg2.pay_vacancy(job['id'])
    raise AssertionError('not owner should raise')
except ValueError:
    print('✅ pay_vacancy not owner → ValueError')

# 12. pay_vacancy missing
try:
    wg.pay_vacancy(999)
    raise AssertionError('missing should raise')
except ValueError:
    print('✅ pay_vacancy missing → ValueError')

# 13. my_payments
pays = wg.my_payments()
assert len(pays) == 1
assert pays[0]['amount'] == 5000
assert pays[0]['payment_type'] == 'vacancy'
assert pays[0]['status'] == 'success'
print('✅ my_payments')

# 14. Simulate admin approve → worker applies
s.update('vacancies', job['id'], status='approved')
w.apply_to_job(job['id'], 'Men bu ishga mosman')
print('✅ worker applied (admin approve simulated)')

# 15. view_applications
apps = wg.view_applications()
assert len(apps) == 1
assert apps[0]['worker']['name'] == 'Ali'
assert apps[0]['vacancy_id'] == job['id']
print('✅ view_applications with worker')

# 16. view_applications + resume
w.post_resume('Ali Valiyev', '90 123 45 67', 'Frontend dasturchi',
              '5 yil', 'TATU', 'React')
apps = wg.view_applications(job['id'])
assert apps[0]['resume']['position'] == 'Frontend dasturchi'
print('✅ view_applications with resume')

# 17. view_applications not owned → []
apps = wg2.view_applications(job['id'])
assert apps == []
print('✅ view_applications not owned → []')

# 18. view_applications missing → ValueError
try:
    wg.view_applications(999)
    raise AssertionError('missing should raise')
except ValueError:
    print('✅ view_applications missing → ValueError')

# 19. delete_vacancy
assert wg.delete_vacancy(job['id']) is True
print('✅ delete_vacancy')

# 20. delete_vacancy not owned
job2 = wg.post_job('T', 'IT va Telekom', 'Toshkent shahri',
                   '5M', "To'liq stavka", 'desc')
try:
    wg2.delete_vacancy(job2['id'])
    raise AssertionError('not owner should raise')
except ValueError:
    print('✅ delete_vacancy not owned → ValueError')

# 21. delete_vacancy missing
try:
    wg.delete_vacancy(999)
    raise AssertionError('missing should raise')
except ValueError:
    print('✅ delete_vacancy missing → ValueError')

# 22. WorkGiver.authenticate — inherits from User
u = WorkGiver.authenticate(s, 'aziz@t.uz', 'pw123456')
assert u and isinstance(u, WorkGiver)
print('✅ authenticate inherits from User')

# 23. Worker.authenticate on employer email → None (role mismatch)
assert Worker.authenticate(s, 'aziz@t.uz', 'pw123456') is None
print('✅ role mismatch authenticate → None')

# 24. JOB_PRICE constant
assert WorkGiver.JOB_PRICE == 5000
print('✅ JOB_PRICE = 5000')

s.close()
os.remove('test_work_giver.db')
print('\n🎉 WorkGiver class works')