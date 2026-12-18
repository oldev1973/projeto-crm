"""Fluxo de acesso e abertura do navegador sem servidor real."""

import re
import tempfile
import unittest
from pathlib import Path

from app import create_app, serve_application


def csrf_token(response):
    html = response.get_data(as_text=True)
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    if match is None:
        raise AssertionError("Token CSRF ausente do formulário")
    return match.group(1)


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.app = create_app(
            {"DATABASE": str(root / "test.sqlite3"), "TESTING": True},
            root / "config.py",
        )
        self.client = self.app.test_client()

    def login(self, username="admin", password=None):
        login_page = self.client.get("/login")
        return self.client.post(
            "/login",
            data={
                "username": username,
                "password": password or self.app.config["ADMIN_PASSWORD"],
                "csrf_token": csrf_token(login_page),
            },
            follow_redirects=True,
        )

    def test_login_requires_valid_credentials_and_protects_home(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        self.assertIn("/login", self.client.get("/").headers["Location"])
        invalid = self.login(password="senha-incorreta")
        self.assertIn("Usuário ou senha inválidos", invalid.get_data(as_text=True))
        self.assertEqual(self.client.get("/").status_code, 302)
        valid = self.login()
        self.assertEqual(valid.status_code, 200)
        self.assertIn("Bem-vindo ao seu CRM", valid.get_data(as_text=True))
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_logout_requires_post_and_csrf_then_closes_session(self):
        self.login()
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.client.post("/logout").status_code, 400)
        token = csrf_token(self.client.get("/"))
        response = self.client.post(
            "/logout", data={"csrf_token": token}, follow_redirects=True
        )
        self.assertIn("Você saiu do sistema", response.get_data(as_text=True))
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_login_rejects_missing_or_invalid_csrf(self):
        data = {"username": "admin", "password": self.app.config["ADMIN_PASSWORD"]}
        self.assertEqual(self.client.post("/login", data=data).status_code, 400)
        self.assertEqual(
            self.client.post("/login", data={**data, "csrf_token": "invalid"}).status_code,
            400,
        )

    def test_visiting_home_before_login_does_not_invalidate_form(self):
        token = csrf_token(self.client.get("/login"))
        self.assertEqual(self.client.get("/").status_code, 302)
        response = self.client.post(
            "/login",
            data={
                "username": "admin",
                "password": self.app.config["ADMIN_PASSWORD"],
                "csrf_token": token,
            },
        )
        self.assertEqual(response.status_code, 302)

    def test_login_page_has_mobile_layout_and_static_assets(self):
        response = self.client.get("/login")
        html = response.get_data(as_text=True)
        self.assertIn('name="viewport"', html)
        self.assertIn("cdn.tailwindcss.com", html)
        self.assertIn("static/css/app.css", html)
        self.assertIn("static/js/app.js", html)
        asset = self.client.get("/static/js/app.js")
        self.assertEqual(asset.status_code, 200)
        asset.close()


class BrowserStartupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.app = create_app(
            {"DATABASE": str(root / "test.sqlite3"), "TESTING": True},
            root / "config.py",
        )
        self.events = []

    def factory(self, host, port, app):
        self.events.append(("bind", host, port))

        class FakeServer:
            def serve_forever(inner_self):
                self.events.append(("serve",))

            def server_close(inner_self):
                self.events.append(("close",))

        return FakeServer()

    def opener(self, url):
        self.events.append(("open", url))

    def test_normal_start_opens_once_after_binding(self):
        self.app.config.update(TESTING=False, AUTO_OPEN_BROWSER=True)
        serve_application(self.app, self.factory, self.opener)
        self.assertEqual(
            self.events,
            [
                ("bind", "127.0.0.1", 5000),
                ("open", "http://127.0.0.1:5000/"),
                ("serve",),
                ("close",),
            ],
        )

    def test_test_mode_and_manual_mode_do_not_open(self):
        serve_application(self.app, self.factory, self.opener)
        self.assertNotIn("open", [event[0] for event in self.events])
        self.events.clear()
        self.app.config.update(TESTING=False, AUTO_OPEN_BROWSER=False)
        serve_application(self.app, self.factory, self.opener)
        self.assertNotIn("open", [event[0] for event in self.events])


if __name__ == "__main__":
    unittest.main()
