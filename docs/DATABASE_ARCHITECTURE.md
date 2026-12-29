# Baza arxitekturasi (02-bosqich)
```mermaid
erDiagram
  Company ||--o{ User : has
  Company ||--o{ Vehicle : owns
  Company ||--o{ Order : owns
  User ||--o| DriverProfile : is
  Vehicle ||--o{ VehicleDocument : has
  Order ||--o{ Delivery : fulfilled_by
  DriverProfile ||--o{ Delivery : performs
  Vehicle ||--o{ Delivery : used_in
  Delivery ||--o{ DeliveryStatusHistory : logs
  Delivery ||--o| Route : follows
  Delivery ||--o{ GPSLocation : tracked
  Order ||--o{ Payment : paid_by
  Company ||--o{ Expense : spends
  User ||--o{ Notification : receives
  User ||--o{ AuditLog : acts
```
- Tenant: biznes jadvallarida `company_id` (NOT NULL); so'rovlar foydalanuvchi kompaniyasi bo'yicha filtrlanadi.
- Indekslar: (company_id, status), (company_id, created_at), GPSLocation (delivery_id, recorded_at).
- Unique: foydalanuvchi email; (company_id, davlat raqami); (company_id, buyurtma raqami).
- O'chirish: moliya, buyurtma va audit o'chirilmaydi (PROTECT + arxivlash).
- Migratsiya: custom User birinchi migratsiyadan OLDIN. 02-bosqichda bajarildi.
