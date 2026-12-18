"""Valida a preparação inicial sem tocar no banco real do usuário."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from werkzeug.security import check_password_hash

from app import create_app


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.config_path = root / "config.py"
        self.database_path = root / "test.sqlite3"
        self.overrides = {"DATABASE": str(self.database_path), "TESTING": True}

    def make_app(self):
        return create_app(self.overrides, self.config_path)

    def test_schema_admin_and_password_hash(self):
        app = self.make_app()
        self.assertTrue(self.config_path.is_file())
        with closing(sqlite3.connect(self.database_path)) as connection:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            self.assertTrue(
                {"users", "clients", "products", "quotes", "quote_items"}
                <= tables
            )
            username, password_hash = connection.execute(
                "SELECT username, password_hash FROM users"
            ).fetchone()
        self.assertEqual(username, "admin")
        self.assertNotEqual(password_hash, app.config["ADMIN_PASSWORD"])
        self.assertTrue(check_password_hash(password_hash, app.config["ADMIN_PASSWORD"]))

    def test_restart_preserves_config_and_data(self):
        first = self.make_app()
        original_config = self.config_path.read_text(encoding="utf-8")
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.execute(
                "INSERT INTO clients (name, email, phone) VALUES (?, ?, ?)",
                ("Cliente Teste", "teste@example.com", "11999999999"),
            )
            connection.commit()
            original_hash = connection.execute(
                "SELECT password_hash FROM users WHERE username = 'admin'"
            ).fetchone()[0]
        second = self.make_app()
        self.assertEqual(first.config["SECRET_KEY"], second.config["SECRET_KEY"])
        self.assertEqual(original_config, self.config_path.read_text(encoding="utf-8"))
        with closing(sqlite3.connect(self.database_path)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM clients").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 1)
            self.assertEqual(
                connection.execute(
                    "SELECT password_hash FROM users WHERE username = 'admin'"
                ).fetchone()[0],
                original_hash,
            )


if __name__ == "__main__":
    unittest.main()
