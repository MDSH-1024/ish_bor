import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage import SQLStorage
from work_giver import WorkGiver
from worker import Worker


if os.path.exists('test_work_giver.db'):
    os.remove('test_work_giver.db')
s = SQLStorage('test_work_giver.db')

wg  = WorkGiver.register(s, 'Aziz', 'aziz@t.uz', 'pw123456', 'Acme MChJ')
wg2 = WorkGiver.register(s, 'Bek',  'bek@t.uz',  'pw123456', 'Beta')
w   = Worker.register(s, 'Ali', 'ali@t.uz', 'pw123456')

# 1. register empty company
try:
    WorkGiver.register(s, 'X', 'x@t.uz', 'pw123456', '')
    raise AssertionError('empty company')
except ValueError:
    print('✅ register empty company blocked')

# 2. register success
assert wg.role == 'employer' and wg.company == 'Acme MChJ'
print(f'✅ register: {wg!r}')

# 3. post_job
job = wg.post_job(
    'Frontend dasturchi', 'IT va Telekom', 'Toshkent shahri',
    "5 000 000 so'm", "To'liq stavka", 'React tajribasi',
)
assert job['employer_id'] == wg.id
assert job['company'] == 'Acme MChJ'
assert 'status' not in job
assert 'paid' not in job
print('✅ post_job (no status/paid)')

# 4-9. validation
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

# 10. my_jobs
assert len(wg.my_jobs()) == 1
print('✅ my_jobs')

# 11-15: view_applications
w.apply_to_job(job['id'], 'Men bu ishga mosman')
print('✅ worker applied')

apps = wg.view_applications()
assert len(apps) == 1
assert apps[0]['worker']['name'] == 'Ali'
assert apps[0]['vacancy_id'] == job['id']
print('✅ view_applications with worker')

w.post_resume('Ali Valiyev', '90 123 45 67', 'Frontend dasturchi',
              '5 yil', 'TATU', 'React')
apps = wg.view_applications(job['id'])
assert apps[0]['resume']['position'] == 'Frontend dasturchi'
print('✅ view_applications with resume')

apps = wg2.view_applications(job['id'])
assert apps == []
print('✅ view_applications not owned → []')

try:
    wg.view_applications(999)
    raise AssertionError('missing')
except ValueError:
    print('✅ view_applications missing → ValueError')

# 16-18: delete_vacancy
assert wg.delete_vacancy(job['id']) is True
print('✅ delete_vacancy')

job2 = wg.post_job('T', 'IT va Telekom', 'Toshkent shahri',
                   '5M', "To'liq stavka", 'desc')
try:
    wg2.delete_vacancy(job2['id'])
    raise AssertionError('not owner')
except ValueError:
    print('✅ delete_vacancy not owned → ValueError')

try:
    wg.delete_vacancy(999)
    raise AssertionError('missing')
except ValueError:
    print('✅ delete_vacancy missing → ValueError')

# 19-20: authenticate
u = WorkGiver.authenticate(s, 'aziz@t.uz', 'pw123456')
assert u and isinstance(u, WorkGiver)
print('✅ authenticate inherits')

assert Worker.authenticate(s, 'aziz@t.uz', 'pw123456') is None
print('✅ role mismatch authenticate → None')

s.close()
os.remove('test_work_giver.db')
print('\n🎉 WorkGiver class works')