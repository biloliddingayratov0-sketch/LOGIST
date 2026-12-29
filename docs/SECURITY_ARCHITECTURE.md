# Xavfsizlik (auth - 03-bosqich rejasi)
| Rol | Ko'lam | Ruxsat |
|---|---|---|
| SUPER_ADMIN | platforma | kompaniya, foydalanuvchi, sozlama, audit |
| DIRECTOR | o'z kompaniyasi | boshqaruv, moliya, hisobot |
| DISPATCHER | o'z kompaniyasi | buyurtma, biriktirish, kuzatuv; moliya yo'q |
| DRIVER | o'zi va biriktirilgani | holat yangilash, GPS |
| CUSTOMER | o'z buyurtmalari (kelajak) | ko'rish |

- Ruxsat faqat backendda; standart DRF ruxsati IsAuthenticated. Begona tenant obyektiga 404.
- JWT: qisqa access, rotatsiyalanadigan va bekor qilinadigan refresh. Mobilda SecureStore; webda HttpOnly cookie + CSRF.
- Login uchun rate limit. Secretlar faqat .env da; klient env qiymatlari ommaviy.
- Audit: kirish, rol, moliya, status o'zgarishlari.
- GPS: aniq rozilik, faqat faol yetkazish paytida, saqlash muddati cheklanadi.
