from datetime import timedelta

from django.core import mail
from django.core.cache import cache
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.companies.models import Company
from .models import User

LOGIN = "/api/v1/auth/login/"


class AuthTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.company = Company.objects.create(name="A")
        make = lambda e, r: User.objects.create_user(e, "Test-pass-123", role=r, company=self.company)
        self.boss, self.driver = make("b@x.uz", "DIRECTOR"), make("d@x.uz", "DRIVER")

    def login(self, email="d@x.uz", client="driver", password="Test-pass-123"):
        return self.client.post(LOGIN, {"email": email, "password": password, "client": client},
                                format="json", HTTP_X_LOGIX="1")

    def test_wrong_password_and_wrong_app(self):
        self.assertEqual(self.login(password="x").status_code, 401)
        self.assertEqual(self.login(client="admin").status_code, 401)

    def test_rotation_and_logout(self):
        old = self.login().json()["refresh"]
        call = lambda url, token: self.client.post(url, {"client": "driver", "refresh": token}, format="json")
        new = call("/api/v1/auth/refresh/", old).json()["refresh"]
        self.assertIn(call("/api/v1/auth/refresh/", old).status_code, (401, 403))
        call("/api/v1/auth/logout/", new)
        self.assertIn(call("/api/v1/auth/refresh/", new).status_code, (401, 403))

    def test_web_cookie_needs_csrf_header(self):
        response = self.login("b@x.uz", "director")
        self.assertNotIn("refresh", response.json())
        self.assertTrue(response.cookies["refresh_director"]["httponly"])
        url = "/api/v1/auth/refresh/"
        self.assertEqual(self.client.post(url, {"client": "director"}).status_code, 403)
        self.assertEqual(self.client.post(url, {"client": "director"}, HTTP_X_LOGIX="1").status_code, 200)

    def test_brute_force_limited(self):
        codes = [self.login(password="x").status_code for _ in range(6)]
        self.assertEqual(codes[-1], 429)

    def test_expired_access(self):
        token = AccessToken.for_user(self.driver)
        token.set_exp(lifetime=-timedelta(seconds=1))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 401)

    def test_invite_and_set_password(self):
        self.client.force_authenticate(self.boss)
        data = {"email": "new@x.uz", "role": "SUPER_ADMIN"}
        self.assertEqual(self.client.post("/api/v1/users/", data).status_code, 400)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post("/api/v1/users/", {**data, "role": "DRIVER"}).status_code, 201)
        query = dict(p.split("=") for p in mail.outbox[0].body.split("?")[1].strip().split("&"))
        self.client = self.client_class()
        url = "/api/v1/auth/password/reset/confirm/"
        body = {**query, "password": "Zx9-long-secret"}
        self.assertEqual(self.client.post(url, body).status_code, 204)
        self.assertEqual(self.client.post(url, body).status_code, 400)
        self.assertEqual(self.login("new@x.uz", password="Zx9-long-secret").status_code, 200)

    def test_users_tenant_isolation(self):
        other = Company.objects.create(name="B")
        stranger = User.objects.create_user("s@x.uz", "Test-pass-123", role="DRIVER", company=other)
        self.client.force_authenticate(self.boss)
        self.assertNotIn(stranger.pk, [u["id"] for u in self.client.get("/api/v1/users/").json()["results"]])
        url = f"/api/v1/users/{stranger.pk}/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"full_name": "x"}, format="json").status_code, 404)

    def test_sessions_are_private_and_revocable(self):
        refresh = self.login().json()["refresh"]
        self.client.force_authenticate(self.driver)
        pk = self.client.get("/api/v1/auth/sessions/").json()[0]["id"]
        self.client.force_authenticate(self.boss)
        self.assertEqual(self.client.delete(f"/api/v1/auth/sessions/{pk}/").status_code, 404)
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.client.delete(f"/api/v1/auth/sessions/{pk}/").status_code, 204)
        response = self.client.post("/api/v1/auth/refresh/", {"client": "driver", "refresh": refresh}, format="json")
        self.assertIn(response.status_code, (401, 403))

    def test_email_verification(self):
        self.client.force_authenticate(self.boss)
        self.assertEqual(self.client.post("/api/v1/auth/email/verify/").status_code, 204)
        query = dict(p.split("=") for p in mail.outbox[0].body.split("?")[1].split("&"))
        url = "/api/v1/auth/email/verify/confirm/"
        self.assertEqual(self.client.post(url, query).status_code, 204)
        self.assertEqual(self.client.post(url, query).status_code, 400)

    def web(self, path, **data):
        return self.client.post(f"/api/v1/auth/code/{path}/", {"client": "driver-web", **data},
                                format="json", HTTP_X_LOGIX="1")

    def code(self):
        return mail.outbox[-1].body.split()[1]

    def test_code_login(self):
        self.assertEqual(self.login(client="driver-web").status_code, 400)
        self.assertEqual(self.web("login", email="b@x.uz", password="Test-pass-123").status_code, 401)
        self.assertEqual(self.web("login", email="d@x.uz", password="Test-pass-123").status_code, 200)
        wrong = "000000" if self.code() != "000000" else "111111"
        self.assertEqual(self.web("verify", email="d@x.uz", code=wrong).status_code, 400)
        response = self.web("verify", email="d@x.uz", code=self.code())
        self.assertTrue(response.cookies["refresh_driver-web"]["httponly"])
        self.assertEqual(self.web("verify", email="d@x.uz", code=self.code()).status_code, 400)

    def test_code_registration_only_local(self):
        data = {"email": "yangi@x.uz", "password": "Zx9-long-secret"}
        with self.settings(LOCAL_MODE=False):
            self.assertEqual(self.web("register", **data).status_code, 400)
        with self.settings(LOCAL_MODE=True):
            self.assertEqual(self.web("register", email="b@x.uz", password="Zx9-long-secret").status_code, 400)
            self.assertEqual(self.web("register", **data).status_code, 200)
            self.assertFalse(User.objects.filter(email="yangi@x.uz").exists())
            self.assertEqual(self.web("verify", email="yangi@x.uz", code=self.code()).status_code, 200)
        self.assertEqual(User.objects.get(email="yangi@x.uz").role, "DRIVER")
