# Tizim arxitekturasi
Holat: 01-bosqich. Faqat health endpoint va ilova qobiqlari mavjud; qolgani REJA.
```mermaid
flowchart LR
  A[Admin :5173] --> API
  D[Director :5174] --> API
  M[Driver Expo] --> API
  API[Django REST /api/v1] --> PG[(PostgreSQL)]
  API --> R[(Redis)]
  W[Django Channels: ws/notifications] --> R
  C[Celery - reja] --> R
```
- Klientlar faqat HTTP(S)/WebSocket orqali bog'lanadi; biznes mantiq backendda.
- Modular monolit: bitta baza va tranzaksiyalar; kichik jamoa uchun mikroservisdan sodda.
- Real vaqt: 08-bosqichda Channels (ASGI). Celery faqat fon vazifasi paydo bo'lsa.
