# Loyiha tuzilmasi
| Yo'l | Vazifa | Kirish nuqtasi |
|---|---|---|
| backend/config | sozlama, URL, WSGI | manage.py |
| backend/apps/core | health va testlar | views.py |
| frontend/admin-panel | Admin web | src/main.tsx |
| frontend/director-panel | Director web | src/main.tsx |
| frontend/driver-app | Haydovchi ilovasi | app/_layout.tsx |
| shared | TS turlari, API shartnomalari | types/health.ts |
| infrastructure | PostgreSQL va Redis | docker-compose.yml |
| docs | hujjatlar | |

Ishga tushirish: README.md. Env: ildizdagi .env.example (backend), har frontenddagi .env.example.
Web panellarda src/query.ts (QueryClient), src/Status.tsx (useQuery + invalidateQueries). Mutation birinchi yozish endpointi (03) bilan qo'shiladi.
