# Deploy (bitta Linux VPS + Docker)
Holat: konfiguratsiya yozilgan, lekin HECH QAYERGA deploy qilinmagan va Docker build sinalmagan.

Hosting: VPS (Hetzner, DigitalOcean yoki mahalliy provayder). Alternativ: Render/Railway (backend, PostgreSQL, Redis) - unda web va API same-site bo'lishi shart.

1. Domen oling; admin va panel subdomenlarini server IP siga yo'naltiring; 80/443 portlarni oching.
2. Docker o'rnating, loyihani ko'chiring.
3. `cp .env.production.example .env.production` va to'ldiring. SECRET: `openssl rand -base64 48`. Faylni git ga qo'shmang.
4. `docker compose --env-file .env.production -f infrastructure/docker-compose.prod.yml up -d --build`
5. `docker compose --env-file .env.production -f infrastructure/docker-compose.prod.yml exec backend python manage.py createsuperuser`
HTTPS ni Caddy avtomatik oladi.

## Zaxira nusxa
    docker compose --env-file .env.production -f infrastructure/docker-compose.prod.yml exec -T postgres pg_dump -U logix -Fc logix > backup.dump
Tiklash: `... exec -T postgres pg_restore -U logix -d logix --clean < backup.dump`

## Driver APK
eas.json dagi domenni almashtiring, keyin `npx eas-cli build -p android --profile preview` (Expo hisobi kerak).
iOS uchun Apple Developer hisobi (pullik) kerak.

## Productiondan oldin
Real SMTP, zaxira jadvali, monitoring, xarita provayderi (ochiq OSM serveri og'ir foydalanish uchun emas).

