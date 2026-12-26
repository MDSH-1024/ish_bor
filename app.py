# app.py
"""
ISH BOR — FastAPI web application.
Ishga tushirish:  uvicorn app:app --reload
"""
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from storage import SQLStorage
from constants import SERVICES, ADMIN_TG, ADMIN_PHONE
from seed import load_env, seed
from worker import Worker
from work_giver import WorkGiver
from admin import Admin

from fastapi import Form
from fastapi.responses import RedirectResponse
from urllib.parse import quote
from constants import (REGIONS, CATEGORIES, JOB_TYPES, SERVICES,
                       ADMIN_TG, ADMIN_PHONE)

# ============ STARTUP ============
load_env()

SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-change-me')
if SECRET_KEY == 'dev-change-me':
    print("⚠️  SECRET_KEY .env da yo'q — dev mode")

storage = SQLStorage('ishbor.db')
seed(storage)

if not storage.all('admins'):
    print("⚠️  Admin yo'q. `python create_admin.py` ishlating")


# ============ APP ============
app = FastAPI(title="ISH BOR")
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / 'templates'))

# Global template vars — hamma template'da mavjud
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
    """Session'dan joriy user obyektini qaytaradi yoki None."""
    role = request.session.get('role')
    uid = request.session.get('user_id')
    if not role or not uid:
        return None
    if role == 'admin':
        rec = storage.find_one('admins', id=uid)
        return Admin(rec, storage) if rec else None
    if role == 'worker':
        rec = storage.find_one('users', id=uid)
        return Worker(rec, storage) if rec else None
    if role == 'employer':
        rec = storage.find_one('users', id=uid)
        return WorkGiver(rec, storage) if rec else None
    return None


# ============ ROUTES ============
@app.get('/', response_class=HTMLResponse)
def home(request: Request):
    vac = [v for v in storage.all('vacancies') if v['status'] == 'approved']
    return templates.TemplateResponse(request, 'home.html', {
        'user': current_user(request),
        'vacancies_count': len(vac),
        'users_count': len(storage.all('users')),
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
):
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
        return RedirectResponse('/', status_code=303)
    except ValueError as e:
        return RedirectResponse(f'/register?error={quote(str(e))}',
                                status_code=303)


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
    for cls in (Worker, WorkGiver):
        u = cls.authenticate(storage, email, password)
        if u:
            request.session['role'] = u.role
            request.session['user_id'] = u.id
            return RedirectResponse('/', status_code=303)
    a = Admin.authenticate(storage, email, password)
    if a:
        request.session['role'] = 'admin'
        request.session['user_id'] = a.id
        return RedirectResponse('/admin', status_code=303)
    return RedirectResponse(
        f'/login?error={quote("Email yoki parol noto‘g‘ri")}',
        status_code=303,
    )


@app.get('/logout')
def logout(request: Request):
    request.session.clear()
    return RedirectResponse('/', status_code=303)