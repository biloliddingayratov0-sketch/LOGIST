# Eng oson yo'l (Windows)
Python 3.12+ va Node.js 22 LTS kifoya. LOGIX papkasida:

    powershell -ExecutionPolicy Bypass -File .\start.ps1

`.env` o'zi yaratiladi (LOCAL_MODE=1: SQLite, Docker shart emas). Bu rejim faqat sinov uchun, bitta server jarayonida ishlaydi.

---
# O'rnatish (Windows PowerShell)
Kerak: Python 3.12+, Node.js 22 LTS, Docker Desktop. Loyihani OneDrive'dan tashqariga oching.

    cd C:\Projects\LOGIX
    copy .env.example .env
    docker compose --env-file .env -f infrastructure/docker-compose.yml up -d
    cd backend
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver 0.0.0.0:8000

Har biri alohida terminalda:

    cd C:\Projects\LOGIX\frontend\admin-panel ; npm install ; npm run dev
    cd C:\Projects\LOGIX\frontend\director-panel ; npm install ; npm run dev

Driver: `ipconfig` bilan IPv4 toping, .env dagi DJANGO_ALLOWED_HOSTS ga qo'shing.

    cd C:\Projects\LOGIX\frontend\driver-app
    Set-Content .env "EXPO_PUBLIC_API_URL=http://SIZNING_IP:8000/api/v1"
    npm install
    npx expo start -c
