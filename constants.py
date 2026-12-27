# constants.py
"""
ISH BOR — qat'iy ro'yxatlar (katalog).
User erkin yozmaydi — UI dropdown yoki CLI tanlov shu ro'yxatdan.
"""

REGIONS = [
    'Toshkent shahri',
    'Toshkent viloyati',
    'Andijon',
    'Buxoro',
    'Farg‘ona',
    'Jizzax',
    'Xorazm',
    'Namangan',
    'Navoiy',
    'Qashqadaryo',
    'Qoraqalpog‘iston',
    'Samarqand',
    'Sirdaryo',
    'Surxondaryo',
]

CATEGORIES = [
    'IT va Telekom',
    'Savdo',
    'Marketing',
    'Moliya',
    'Ta’lim',
    'Tibbiyot',
    'Qurilish',
    'Xizmat ko‘rsatish',
    'Logistika',
    'Ishlab chiqarish',
    'Restoran va mehmonxona',
    'Boshqa',
]

JOB_TYPES = [
    "To'liq stavka",
    "Yarim stavka",
    'Masofadan',
    'Shartnoma asosida',
    'Amaliyot',
]

SERVICES = [
    {'id': 'resume_simple', 'name': 'Oddiy rezyume',
     'price': 5000, 'unit': "so'm",
     'desc': "Ma'lumotlaringiz asosida oddiy rezyume"},
    {'id': 'resume_pro', 'name': 'Professional CV',
     'price': 10000, 'unit': "so'm",
     'desc': "Zamonaviy dizaynda professional CV"},
    {'id': 'slides', 'name': 'Slayd tayyorlash',
     'price': 15000, 'unit': "so'mdan",
     'desc': "Taqdimotlar uchun chiroyli slaydlar"},
    {'id': 'ai_video', 'name': 'AI video',
     'price': 100000, 'unit': "so'mdan",
     'desc': "Sun'iy intellekt yordamida videolar"},
    {'id': 'tg_bot', 'name': 'Telegram bot yaratish',
     'price': 500000, 'unit': "so'mdan",
     'desc': "Biznesingiz uchun bot"},
    {'id': 'website', 'name': 'Sayt yaratish',
     'price': 100, 'unit': "$ dan",
     'desc': "Landing page yoki onlayn do'kon"},
    {'id': 'mobile', 'name': 'Mobil ilova yaratish',
     'price': None, 'unit': "Kelishiladi",
     'desc': "iOS va Android uchun mobil ilovalar"},
         {'id': 'audio_greeting', 'name': 'Audio tabrik (tug‘ilgan kun)',
     'price': 50000, 'unit': "so'm",
     'desc': "Tug‘ilgan kun uchun ovozli tabrik"},
    {'id': 'video_greeting', 'name': 'Video tabrik (tug‘ilgan kun)',
     'price': 100000, 'unit': "so'm",
     'desc': "Tug‘ilgan kun uchun video tabrik"},
]

ADMIN_TG = 'https://t.me/umidjonadilov1'
ADMIN_PHONE = '77 166 08 17'