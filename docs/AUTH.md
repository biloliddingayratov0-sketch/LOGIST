# Autentifikatsiya (03-bosqich)
| Ilova | Rollar | Refresh token |
|---|---|---|
| Admin | SUPER_ADMIN | HttpOnly cookie |
| Director | DIRECTOR, DISPATCHER | HttpOnly cookie |
| Driver | DRIVER | SecureStore |

- Access 10 daqiqa; refresh 7 kun, har safar almashadi. Logout refreshni bekor qiladi; access muddati tugaguncha yashaydi.
- Parol almashsa barcha tokenlar bekor bo'ladi.
- Ro'yxatdan o'tish faqat taklif: POST /users/ (SUPER_ADMIN hamma rol; DIRECTOR: DISPATCHER, DRIVER, CUSTOMER). Havolada parol o'rnatish = email tasdiqlash.
- Sessiyalar: /auth/logout-all/. Limit: email 5/min, IP 30/min.
- DEBUG rejimida email terminalga chiqadi. Real email uchun EMAIL_BACKEND va EMAIL_* sozlanadi.
- Productionda web va API bitta saytda (same-site) va HTTPS bo'lishi kerak.
- API ruxsatlari jadvali: SECURITY_ARCHITECTURE.md.
- Sessiyalar ro'yxati: GET /auth/sessions/, yopish: DELETE /auth/sessions/{id}/.
- Email tasdiqlash: POST /auth/email/verify/ va /confirm/.
