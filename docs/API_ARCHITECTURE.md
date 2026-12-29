# API arxitekturasi
Mavjud (02-bosqich): health, auth/login, auth/refresh, companies, drivers, vehicles, vehicle-documents, orders, deliveries (+status), routes, tracking, payments, expenses, notifications, audit, analytics/summary.
- Guruhlar: auth, users, companies, drivers, vehicles, orders, deliveries, routes, tracking, finance, analytics, notifications, audit, settings.
- Versiyalash: URL prefiksi /api/v1; buzuvchi o'zgarish -> v2.
- Pagination: `?page=1&page_size=20` (max 100). Filtrlash: `?status=&search=&ordering=`.
- Javob: obyekt yoki `{count,next,previous,results}`. Xato: `{"error":{"code","message","fields"}}`.
- Kontraktlar: shared/types, shared/api-contracts.
```mermaid
sequenceDiagram
  Client->>API: POST /auth/login/
  API-->>Client: access + refresh
  Client->>API: so'rov (Bearer access)
  API->>API: rol va company tekshiruvi
  API-->>Client: 200 / 401 / 403 / 404
  Client->>API: POST /auth/refresh/
  API-->>Client: yangi access
```

## WebSocket
`ws/notifications/`: ulangach birinchi xabar `{"token": "<access>"}`; keyin yangi bildirishnomalar keladi.
