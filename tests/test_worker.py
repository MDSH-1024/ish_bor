import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage import SQLStorage
from worker import Worker


if os.path.exists('test_worker.db'):
    os.remove('test_worker.db')
s = SQLStorage('test_worker.db')

# ---- setup ----
w = Worker.register(s, 'Ali', 'ali@t.uz', 'pw123456')

v1 = s.insert('vacancies', {
    'title': 'Frontend dasturchi', 'company': 'Acme',
    'employer_id': 100, 'category': 'IT va Telekom', 'region': 'Toshkent shahri',
    'salary': '5M', 'job_type': "To'liq",
    'description': 'React va Vue bilish kerak',
    'status': 'approved', 'paid': 1, 'created_at': int(time.time()),
})
v2 = s.insert('vacancies', {
    'title': 'Sotuv menejeri', 'company': 'Beta',
    'employer_id': 101, 'category': 'Savdo', 'region': 'Samarqand',
    'salary': '3M', 'job_type': "To'liq",
    'description': 'Mijozlar bilan ishlash',
    'status': 'approved', 'paid': 1, 'created_at': int(time.time()),
})
v3_pending = s.insert('vacancies', {
    'title': 'Grafik dizayner', 'company': 'Gamma',
    'employer_id': 102, 'category': 'Marketing', 'region': 'Toshkent',
    'salary': '4M', 'job_type': "To'liq",
    'description': 'Figma',
    'status': 'pending', 'paid': 1, 'created_at': int(time.time()),
})

# ---- 1-6: search ----
assert len(w.search_jobs()) == 2
print('✅ search all approved')

jobs = w.search_jobs(keyword='react')
assert len(jobs) == 1 and jobs[0]['id'] == v1['id']
print('✅ search keyword')

jobs = w.search_jobs(region='Samarqand')
assert len(jobs) == 1 and jobs[0]['id'] == v2['id']
print('✅ search region')

jobs = w.search_jobs(category='IT va Telekom')
assert len(jobs) == 1 and jobs[0]['id'] == v1['id']
print('✅ search category')

jobs = w.search_jobs(keyword='frontend', region='Toshkent shahri', category='IT va Telekom')
assert len(jobs) == 1
print('✅ search combined')

jobs = w.search_jobs(keyword='grafik')
assert len(jobs) == 0
print('✅ pending not shown')

# ---- 7-11: applications ----
a = w.apply_to_job(v1['id'], 'Tajribam bor')
assert a['id'] and a['worker_id'] == w.id and a['vacancy_id'] == v1['id']
print('✅ apply')

try:
    w.apply_to_job(999)
    raise AssertionError('missing vacancy should raise')
except ValueError:
    print('✅ apply missing vacancy')

try:
    w.apply_to_job(v3_pending['id'])
    raise AssertionError('pending should raise')
except ValueError:
    print('✅ apply pending vacancy')

try:
    w.apply_to_job(v1['id'])
    raise AssertionError('duplicate should raise')
except ValueError:
    print('✅ apply duplicate')

apps = w.my_applications()
assert len(apps) == 1
assert apps[0]['vacancy']['title'] == 'Frontend dasturchi'
print('✅ my_applications with vacancy joined')

# ---- 12-16: saved_jobs ----
assert w.save_job(v1['id']) is True
print('✅ save_job')

assert w.save_job(v1['id']) is False
print('✅ save_job duplicate → False')

try:
    w.save_job(999)
    raise AssertionError('missing vacancy should raise')
except ValueError:
    print('✅ save_job missing vacancy')

jobs = w.saved_jobs()
assert len(jobs) == 1 and jobs[0]['id'] == v1['id']
print('✅ saved_jobs')

assert w.unsave_job(v1['id']) is True
assert w.unsave_job(v1['id']) is False
assert w.saved_jobs() == []
print('✅ unsave_job')

# ---- 17-22: resume ----
r = w.post_resume('Ali Valiyev', '90 123 45 67', 'Frontend dasturchi',
                  '5 yil tajriba', 'TATU', 'React, Vue')
assert r['worker_id'] == w.id
print('✅ post_resume new')

r2 = w.post_resume('Ali Valiyev', '90 123 45 67', 'Senior dasturchi',
                   '6 yil', 'TATU', 'React, Vue, TS')
assert r2['id'] == r['id']
assert r2['position'] == 'Senior dasturchi'
print('✅ post_resume upsert (same id)')

try:
    w.post_resume('', '90', 'Dev')
    raise AssertionError('empty name should raise')
except ValueError:
    print('✅ post_resume empty name')

try:
    w.post_resume('X', '90', '')
    raise AssertionError('empty position should raise')
except ValueError:
    print('✅ post_resume empty position')

r3 = w.my_resume()
assert r3['id'] == r['id']
print('✅ my_resume')

r4 = w.post_resume('Ali', None, 'Dev')
assert r4['phone'] is None
print('✅ post_resume phone=None')


# ---- 22-23: search_jobs validation ----
try:
    w.search_jobs(region='Toshkent')      # noto'g'ri — "Toshkent shahri" kerak
    raise AssertionError('invalid region should raise')
except ValueError:
    print('✅ search_jobs invalid region → ValueError')

try:
    w.search_jobs(category='IT')          # noto'g'ri — "IT va Telekom" kerak
    raise AssertionError('invalid category should raise')
except ValueError:
    print('✅ search_jobs invalid category → ValueError')

s.close()
os.remove('test_worker.db')
print('\n🎉 Worker class works')
