# create_admin.py
"""
Admin yaratish uchun skript. Kodda credentials yo'q — interaktiv so'raydi.
Ishlatish:  python create_admin.py
"""
from storage import SQLStorage
from admin import Admin


if __name__ == '__main__':
    storage = SQLStorage('ishbor.db')

    if storage.all('admins'):
        print("⚠️  Admin allaqachon mavjud:")
        for a in storage.all('admins'):
            print(f"   [{a['id']}] {a['name']} | {a['email']}")
        if input("\nYana admin qo'shamizmi? (h/y): ").strip().lower() != 'h':
            storage.close()
            exit(0)

    print("\n--- YANGI ADMIN ---")
    name = input('Ism: ').strip()
    email = input('Email: ').strip()
    pwd = input('Parol (8+ belgi): ').strip()
    pwd2 = input('Parolni tasdiqlang: ').strip()
    if pwd != pwd2:
        print('❌ Parollar mos emas')
        storage.close()
        exit(1)

    try:
        Admin.create(storage, name, email, pwd)
        print(f"✅ Admin yaratildi: {email}")
    except ValueError as e:
        print(f"❌ {e}")
    finally:
        storage.close()