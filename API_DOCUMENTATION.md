# API (/api/v1)
Auth: `Authorization: Bearer <access>`. Ro'yxatlar: ?page, page_size (max 100), search. Xato: {"error":{...}}.

| Yo'l | Metodlar | Kim |
|---|---|---|
| health/ | GET | hamma |
| auth/login, refresh, logout | POST (client=admin/director/driver; web: X-Logix: 1) | hamma |
| auth/me, sessions, logout-all, password/*, email/* | | docs/AUTH.md |
| users/ | GET POST PATCH | Super admin, Direktor |
| companies/ | GET POST PATCH | Super admin; Direktor o'ziniki |
| drivers, vehicles, vehicle-documents, service-records, routes | CRUD | ofis |
| orders/, orders/{id}/status/ | CRUD, POST | ofis |
| deliveries/, deliveries/{id}/status/ | GET POST | ofis; haydovchi o'ziniki |
| tracking/, tracking/live/ | GET POST | haydovchi yuboradi; live - ofis |
| payments, expenses | CRUD | Super admin, Direktor |
| analytics/summary, report, export?type=&as= | GET | ofis (eksport: direktor) |
| notifications/, unread-count, read-all, broadcast | | egasi; broadcast - super admin |
| audit/, system/errors/ | GET | audit: direktor+; errors: super admin |
| ws/live/, ws/notifications/ | WebSocket, birinchi xabar {"token":...} | autentifikatsiyalangan |
