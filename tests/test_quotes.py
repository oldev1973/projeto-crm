"""Orçamentos completos usando somente banco temporário."""

import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app import create_app
from models.quotes import quote_counts


def csrf_token(response):
    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"', response.get_data(as_text=True)
    )
    if match is None:
        raise AssertionError("Token CSRF ausente")
    return match.group(1)


class QuoteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.database_path = root / "test.sqlite3"
        self.app = create_app(
            {"DATABASE": str(self.database_path), "TESTING": True}, root / "config.py"
        )
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.executemany(
                "INSERT INTO clients (name, email, phone) VALUES (?, ?, ?)",
                [
                    ("Ana Costa", "ana@example.com", "11999999999"),
                    ("Bruno Lima", "bruno@example.com", "11888888888"),
                ],
            )
            connection.executemany(
                "INSERT INTO products (name, description, unit_price_cents) VALUES (?, ?, ?)",
                [
                    ("Consultoria", "Análise inicial", 12550),
                    ("Treinamento", "Aula prática", 20075),
                ],
            )
            connection.commit()
        self.client = self.app.test_client()
        token = csrf_token(self.client.get("/login"))
        response = self.client.post(
            "/login",
            data={
                "username": "admin",
                "password": self.app.config["ADMIN_PASSWORD"],
                "csrf_token": token,
            },
        )
        self.assertEqual(response.status_code, 302)

    def post_quote(self, data, follow_redirects=True):
        token = csrf_token(self.client.get("/orcamentos/novo"))
        return self.client.post(
            "/orcamentos/novo",
            data={**data, "csrf_token": token},
            follow_redirects=follow_redirects,
        )

    def standard_data(self):
        return {
            "client_id": "1",
            "product_id": ["1", "2"],
            "quantity": ["2", "3"],
            "notes": "Entrega em 30 dias",
            "total_cents": "1",
            "unit_price_cents": "1",
        }

    def count(self, table):
        with closing(sqlite3.connect(self.database_path)) as connection:
            return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_multiple_items_total_and_snapshots(self):
        response = self.post_quote(self.standard_data())
        html = response.get_data(as_text=True)
        self.assertIn("Orçamento criado com sucesso", html)
        self.assertIn("R$ 853,25", html)
        self.assertIn("Enviado", html)
        self.assertEqual(self.count("quote_items"), 2)
        with closing(sqlite3.connect(self.database_path)) as connection:
            saved = connection.execute(
                "SELECT client_name, total_cents, status FROM quotes"
            ).fetchone()
            lines = connection.execute(
                "SELECT quantity, unit_price_cents, line_total_cents FROM quote_items ORDER BY id"
            ).fetchall()
            self.assertEqual(saved, ("Ana Costa", 85325, "Enviado"))
            self.assertEqual(lines, [(2, 12550, 25100), (3, 20075, 60225)])
            connection.execute("UPDATE clients SET name = 'Ana Atualizada' WHERE id = 1")
            connection.execute(
                "UPDATE products SET name = 'Consultoria Nova', unit_price_cents = 99900 WHERE id = 1"
            )
            connection.commit()
        detail = self.client.get("/orcamentos/1").get_data(as_text=True)
        self.assertIn("Ana Costa", detail)
        self.assertIn("Consultoria", detail)
        self.assertNotIn("Consultoria Nova", detail)
        history = self.client.get("/orcamentos/cliente/1").get_data(as_text=True)
        self.assertIn("Orçamento #1", history)
        other_history = self.client.get("/orcamentos/cliente/2").get_data(as_text=True)
        self.assertIn("Nenhum orçamento para este cliente", other_history)

    def test_rejects_manipulated_or_invalid_items_without_partial_saving(self):
        for changed in (
            {"quantity": ["0", "3"]},
            {"quantity": ["1.5", "3"]},
            {"product_id": ["1", "999"]},
            {"client_id": "999"},
            {"quantity": ["2"]},
        ):
            response = self.post_quote({**self.standard_data(), **changed})
            self.assertEqual(response.status_code, 200)
            self.assertIn("border-red-200", response.get_data(as_text=True))
        self.assertEqual(self.count("quotes"), 0)
        self.assertEqual(self.count("quote_items"), 0)

    def test_status_dashboard_and_linked_deletion(self):
        self.post_quote(self.standard_data())
        with self.app.app_context():
            self.assertEqual(tuple(quote_counts()), (1, 0, 0))
        dashboard = self.client.get("/").get_data(as_text=True)
        self.assertIn("Orçamentos criados", dashboard)
        self.assertIn("Aprovados", dashboard)
        self.assertIn("Recusados", dashboard)
        token = csrf_token(self.client.get("/orcamentos/1"))
        approved = self.client.post(
            "/orcamentos/1/status",
            data={"status": "Aprovado", "csrf_token": token},
            follow_redirects=True,
        )
        self.assertIn("Status atualizado", approved.get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(tuple(quote_counts()), (1, 1, 0))
        self.assertEqual(self.client.post("/orcamentos/1/status", data={"status": "Recusado"}).status_code, 400)
        token = csrf_token(self.client.get("/orcamentos/1"))
        invalid = self.client.post(
            "/orcamentos/1/status",
            data={"status": "Desconhecido", "csrf_token": token},
            follow_redirects=True,
        )
        self.assertIn("status válido", invalid.get_data(as_text=True))
        with closing(sqlite3.connect(self.database_path)) as connection:
            self.assertEqual(connection.execute("SELECT status FROM quotes").fetchone()[0], "Aprovado")
        token = csrf_token(self.client.get("/orcamentos/1"))
        self.client.post(
            "/orcamentos/1/status", data={"status": "Recusado", "csrf_token": token}
        )
        with closing(sqlite3.connect(self.database_path)) as connection:
            self.assertEqual(connection.execute("SELECT status FROM quotes").fetchone()[0], "Recusado")
        with self.app.app_context():
            self.assertEqual(tuple(quote_counts()), (1, 0, 1))
        token = csrf_token(self.client.get("/clientes/"))
        client_delete = self.client.post(
            "/clientes/1/excluir", data={"csrf_token": token}, follow_redirects=True
        )
        self.assertIn("não pode ser excluído", client_delete.get_data(as_text=True))
        token = csrf_token(self.client.get("/produtos/"))
        product_delete = self.client.post(
            "/produtos/1/excluir", data={"csrf_token": token}, follow_redirects=True
        )
        self.assertIn("não pode ser excluído", product_delete.get_data(as_text=True))

    def test_transaction_rolls_back_if_item_insert_fails(self):
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.execute(
                """CREATE TRIGGER reject_item BEFORE INSERT ON quote_items
                   BEGIN SELECT RAISE(ABORT, 'falha simulada'); END"""
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.post_quote(self.standard_data(), follow_redirects=False)
        self.assertEqual(self.count("quotes"), 0)
        self.assertEqual(self.count("quote_items"), 0)

    def test_quote_pages_require_login(self):
        anonymous = self.app.test_client()
        for path in ("/orcamentos/", "/orcamentos/novo", "/orcamentos/1"):
            self.assertIn("/login", anonymous.get(path).headers["Location"])


if __name__ == "__main__":
    unittest.main()
