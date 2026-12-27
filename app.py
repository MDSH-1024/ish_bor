# app.py
import os
import time
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from storage import SQLStorage
from constants import (
    REGIONS, CATEGORIES, JOB_TYPES,
    SERVICES, ADMIN_TG, ADMIN_PHONE,
)
from seed import load_env, seed_admin
from worker import Worker
from work_giver import WorkGiver
from admin import Admin

STATS_MIN_THRESHOLD = 100  # shu songa yetguncha statistika ko'rinmaydi

load_env()

SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-change-me')
if SECRET_KEY == 'dev-change-me':
    print("⚠️  SECRET_KEY .env da yo'q — dev mode")

# ---------- XAVFSIZLIK / TIMEOUT SOZLAMALARI ----------
LOGIN_MAX_ATTEMPTS = 5       # nechta xato paroldan keyin bloklash
LOGIN_LOCKOUT_SECONDS = 300  # bloklash vaqti (5 daqiqa)
SESSION_MAX_AGE = 86400      # cookie umri (1 kun)
IDLE_TIMEOUT = 3600          # harakatsizlik timeouti (1 soat)

# email -> {'failures': int, 'locked_until': float}
LOGIN_ATTEMPTS = {}


storage = SQLStorage()
#seed(storage)
seed_admin(storage)

if not storage.all('admins'):
    print("⚠️  Admin yo'q. `python create_admin.py` ishlating")

app = FastAPI(title="ISH BOR")
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    max_age=SESSION_MAX_AGE,
    same_site="lax",
)

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / 'templates'))

templates.env.globals.update({
    'SERVICES': SERVICES,
    'REGIONS': REGIONS,
    'CATEGORIES': CATEGORIES,
    'JOB_TYPES': JOB_TYPES,
    'ADMIN_TG': ADMIN_TG,
    'ADMIN_PHONE': ADMIN_PHONE,
})

static_dir = BASE_DIR / 'static'
static_dir.mkdir(exist_ok=True)
app.mount('/static', StaticFiles(directory=str(static_dir)), name='static')


# ============ HELPERS ============
def current_user(request: Request):
    """Session'ni tekshiradi, harakatsizlik timeouti va o'chirilgan userni tozalaydi."""
    now = int(time.time())
    last_seen = request.session.get('last_seen')

    # 1. Harakatsizlik timeouti o'tgan bo'lsa — sessiyani tozalash
    if last_seen and (now - last_seen > IDLE_TIMEOUT):
        request.session.clear()
        return None

    role = request.session.get('role')
    uid = request.session.get('user_id')
    if not role or not uid:
        # Eski/yaroqsiz cookie qoldiqlarini tozalash
        if request.session:
            request.session.clear()
        return None

    u = None
    if role == 'admin':
        rec = storage.find_one('admins', id=uid)
        u = Admin(rec, storage) if rec else None
    elif role == 'worker':
        rec = storage.find_one('users', id=uid)
        u = Worker(rec, storage) if rec else None
    elif role == 'employer':
        rec = storage.find_one('users', id=uid)
        u = WorkGiver(rec, storage) if rec else None

    # 2. User DB dan o'chirilgan bo'lsa yoki rol mos kelmasa — tozalash
    if not u:
        request.session.clear()
        return None

    # 3. Faol sessiya — oxirgi faollik vaqtini yangilash
    request.session['last_seen'] = now
    return u


def get_worker(request: Request):
    u = current_user(request)
    return u if isinstance(u, Worker) else None


def get_employer(request: Request):
    u = current_user(request)
    return u if isinstance(u, WorkGiver) else None


def get_admin(request: Request):
    u = current_user(request)
    return u if isinstance(u, Admin) else None


# ============ HOME ============
@app.get('/', response_class=HTMLResponse)
def home(request: Request):
    vac = storage.all('vacancies')
    vac.sort(key=lambda v: v.get('created_at') or 0, reverse=True)
    users_count = len(storage.all('users'))
    vacancies_count = len(vac)
    show_stats = (vacancies_count >= STATS_MIN_THRESHOLD and
                  users_count >= STATS_MIN_THRESHOLD)
    return templates.TemplateResponse(request, 'home.html', {
        'user': current_user(request),
        'vacancies_count': vacancies_count,
        'users_count': users_count,
        'show_stats': show_stats,
        'latest_vacancies': vac[:6],
    })

# ============ AUTH ============
@app.get('/register', response_class=HTMLResponse)
def register_page(request: Request):
    if current_user(request):
        return RedirectResponse('/', status_code=303)
    return templates.TemplateResponse(request, 'register.html', {
        'user': None,
        'error': request.query_params.get('error'),
    })


@app.post('/register')
def register_post(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    company: str = Form(''),
    website: str = Form('')
):

    if website.strip():
        return RedirectResponse('/', status_code=303)
    try:
        if role == 'worker':
            u = Worker.register(storage, name, email, password)
        elif role == 'employer':
            if not company.strip():
                raise ValueError("Kompaniya nomi bo'sh bo'lishi mumkin emas")
            u = WorkGiver.register(storage, name, email, password, company)
        else:
            raise ValueError("Noto'g'ri rol")

        request.session['role'] = u.role
        request.session['user_id'] = u.id
        request.session['last_seen'] = int(time.time())

        dest = '/employer' if role == 'employer' else '/cabinet'
        return RedirectResponse(dest, status_code=303)
    except ValueError as e:
        return RedirectResponse(
            f'/register?error={quote(str(e))}', status_code=303)


@app.get('/login', response_class=HTMLResponse)
def login_page(request: Request):
    if current_user(request):
        return RedirectResponse('/', status_code=303)
    return templates.TemplateResponse(request, 'login.html', {
        'user': None,
        'error': request.query_params.get('error'),
    })


@app.post('/login')
def login_post(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    email_clean = email.strip().lower()
    now = time.time()

    # 1. Bloklanganmi tekshirish
    rec_attempt = LOGIN_ATTEMPTS.get(email_clean)
    if rec_attempt and rec_attempt.get('locked_until', 0) > now:
        wait = int(rec_attempt['locked_until'] - now)
        mins = max(1, (wait + 59) // 60)
        msg = f"Juda ko'p noto'g'ri urinish. {mins} daqiqadan keyin qayta urinib ko'ring."
        return RedirectResponse(f'/login?error={quote(msg)}', status_code=303)

    # 2. Autentifikatsiya
    user_obj = None
    for cls in (Worker, WorkGiver):
        u = cls.authenticate(storage, email_clean, password)
        if u:
            user_obj = u
            break
    if not user_obj:
        a = Admin.authenticate(storage, email_clean, password)
        if a:
            user_obj = a

    # 3. Muvaffaqiyat
    if user_obj:
        LOGIN_ATTEMPTS.pop(email_clean, None)
        request.session['role'] = user_obj.role
        request.session['user_id'] = user_obj.id
        request.session['last_seen'] = int(now)

        if isinstance(user_obj, Admin):
            dest = '/admin'
        elif isinstance(user_obj, WorkGiver):
            dest = '/employer'
        else:
            dest = '/cabinet'
        return RedirectResponse(dest, status_code=303)

    # 4. Xato — urinishni hisoblash va timeout
    if not rec_attempt:
        rec_attempt = {'failures': 0, 'locked_until': 0}
        LOGIN_ATTEMPTS[email_clean] = rec_attempt

    rec_attempt['failures'] += 1
    left = LOGIN_MAX_ATTEMPTS - rec_attempt['failures']

    if rec_attempt['failures'] >= LOGIN_MAX_ATTEMPTS:
        rec_attempt['locked_until'] = now + LOGIN_LOCKOUT_SECONDS
        mins = LOGIN_LOCKOUT_SECONDS // 60
        msg = f"Juda ko'p xato ({LOGIN_MAX_ATTEMPTS} marta). {mins} daqiqaga bloklandi."
    else:
        msg = f"Email yoki parol noto'g'ri. Qolgan urinish: {left}"

    return RedirectResponse(f'/login?error={quote(msg)}', status_code=303)


@app.get('/logout')
def logout(request: Request):
    request.session.clear()
    resp = RedirectResponse('/', status_code=303)
    resp.delete_cookie('session')
    return resp


# ============ PUBLIC ============
@app.get('/jobs', response_class=HTMLResponse)
def jobs_page(request: Request,
              q: str = '',
              region: str = '',
              category: str = ''):
    error = None
    try:
        jobs = Worker.search(storage, keyword=q, region=region,
                             category=category)
    except ValueError as e:
        jobs = []
        error = str(e)
    return templates.TemplateResponse(request, 'jobs.html', {
        'user': current_user(request),
        'jobs': jobs,
        'q': q,
        'region': region,
        'category': category,
        'error': error,
    })


@app.get('/jobs/{job_id}', response_class=HTMLResponse)
def job_detail(request: Request, job_id: int,
               error: str = '', ok: str = ''):
    job = storage.find_one('vacancies', id=job_id)
    if not job:
        return templates.TemplateResponse(request, '404.html', {
            'user': current_user(request),
            'message': "Vakansiya topilmadi yoki o'chirilgan",
        }, status_code=404)
    u = current_user(request)
    applied = saved = False
    if isinstance(u, Worker):
        applied = bool(storage.find_one('applications',
                                        vacancy_id=job_id, worker_id=u.id))
        saved = bool(storage.find_one('saved_jobs',
                                      vacancy_id=job_id, worker_id=u.id))
    return templates.TemplateResponse(request, 'job_detail.html', {
        'user': u,
        'job': job,
        'applied': applied,
        'saved': saved,
        'error': error or None,
        'ok': ok or None,
    })


@app.get('/services', response_class=HTMLResponse)
def services_page(request: Request):
    return templates.TemplateResponse(request, 'services.html', {
        'user': current_user(request),
    })


@app.get('/about', response_class=HTMLResponse)
def about_page(request: Request):
    return templates.TemplateResponse(request, 'about.html', {
        'user': current_user(request),
    })


@app.get('/contact', response_class=HTMLResponse)
def contact_page(request: Request):
    return templates.TemplateResponse(request, 'contact.html', {
        'user': current_user(request),
    })


# ============ WORKER ============
@app.get('/cabinet', response_class=HTMLResponse)
def cabinet_page(request: Request, error: str = '', ok: str = ''):
    u = get_worker(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    return templates.TemplateResponse(request, 'cabinet.html', {
        'user': u,
        'apps': u.my_applications(),
        'saved': u.saved_jobs(),
        'resume': u.my_resume(),
        'error': error or None,
        'ok': ok or None,
    })


@app.post('/jobs/{job_id}/apply')
def job_apply(request: Request, job_id: int, message: str = Form('')):
    u = get_worker(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    try:
        u.apply_to_job(job_id, message)
    except ValueError as e:
        return RedirectResponse(
            f'/jobs/{job_id}?error={quote(str(e))}', status_code=303)
    return RedirectResponse(f'/jobs/{job_id}?ok=1', status_code=303)


@app.post('/jobs/{job_id}/save')
def job_save(request: Request, job_id: int):
    u = get_worker(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    try:
        u.save_job(job_id)
    except ValueError as e:
        return RedirectResponse(
            f'/jobs/{job_id}?error={quote(str(e))}', status_code=303)
    return RedirectResponse(f'/jobs/{job_id}', status_code=303)


@app.post('/jobs/{job_id}/unsave')
def job_unsave(request: Request, job_id: int):
    u = get_worker(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    u.unsave_job(job_id)
    return RedirectResponse(f'/jobs/{job_id}', status_code=303)


@app.post('/cabinet/resume')
def resume_save(request: Request,
                full_name: str = Form(...),
                phone: str = Form(...),
                position: str = Form(...),
                experience: str = Form(''),
                education: str = Form(''),
                skills: str = Form('')):
    u = get_worker(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    try:
        u.post_resume(full_name, phone, position,
                      experience, education, skills)
    except ValueError as e:
        return RedirectResponse(
            f'/cabinet?error={quote(str(e))}#resume', status_code=303)
    return RedirectResponse('/cabinet?ok=1#resume', status_code=303)


# ============ EMPLOYER ============
@app.get('/employer', response_class=HTMLResponse)
def employer_cabinet(request: Request, error: str = '', ok: str = ''):
    u = get_employer(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    jobs = u.my_jobs()
    vac_by_id = {j['id']: j for j in jobs}
    apps = u.view_applications()
    for a in apps:
        a['vacancy'] = vac_by_id.get(a['vacancy_id'])
    return templates.TemplateResponse(request, 'employer.html', {
        'user': u,
        'jobs': jobs,
        'apps': apps,
        'error': error or None,
        'ok': ok or None,
    })


@app.post('/employer/post')
def employer_post(
    request: Request,
    title: str = Form(...),
    category: str = Form(...),
    region: str = Form(...),
    salary: str = Form(...),
    job_type: str = Form(...),
    description: str = Form(...),
):
    u = get_employer(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    try:
        u.post_job(title, category, region, salary, job_type, description)
    except ValueError as e:
        return RedirectResponse(
            f'/employer?error={quote(str(e))}', status_code=303)
    return RedirectResponse('/employer?ok=1', status_code=303)


@app.post('/employer/delete/{job_id}')
def employer_delete(request: Request, job_id: int):
    u = get_employer(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    try:
        u.delete_vacancy(job_id)
    except ValueError as e:
        return RedirectResponse(
            f'/employer?error={quote(str(e))}', status_code=303)
    return RedirectResponse('/employer?ok=1', status_code=303)


# ============ ADMIN ============
@app.get('/admin', response_class=HTMLResponse)
def admin_panel(request: Request, error: str = '', ok: str = ''):
    u = get_admin(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    return templates.TemplateResponse(request, 'admin.html', {
        'user': u,
        'stats': u.statistics(),
        'users': u.list_users(),
        'vacancies': u.list_vacancies(),
        'error': error or None,
        'ok': ok or None,
    })


@app.post('/admin/delete-vacancy/{job_id}')
def admin_delete_vacancy(request: Request, job_id: int):
    u = get_admin(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    try:
        u.delete_vacancy(job_id)
    except ValueError as e:
        return RedirectResponse(
            f'/admin?error={quote(str(e))}', status_code=303)
    return RedirectResponse('/admin?ok=1', status_code=303)


@app.post('/admin/delete-user/{user_id}')
def admin_delete_user(request: Request, user_id: int):
    u = get_admin(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    try:
        u.delete_user(user_id)
    except ValueError as e:
        return RedirectResponse(
            f'/admin?error={quote(str(e))}', status_code=303)
    return RedirectResponse('/admin?ok=1', status_code=303)


@app.post('/admin/change-role/{user_id}')
def admin_change_role(request: Request, user_id: int, role: str = Form(...)):
    u = get_admin(request)
    if not u:
        return RedirectResponse('/login', status_code=303)
    try:
        u.change_user_role(user_id, role)
    except ValueError as e:
        return RedirectResponse(
            f'/admin?error={quote(str(e))}', status_code=303)
    return RedirectResponse('/admin?ok=1', status_code=303)