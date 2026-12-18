"""Fluxos dos cadastros com dados fictícios e banco temporário."""

import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app import create_app


def token_from(response):
    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"', response.get_data(as_text=True)
    )
    if match is None:
        raise AssertionError("Token CSRF ausente")
    return match.group(1)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.database_path = root / "test.sqlite3"
        self.app = create_app(
            {"DATABASE": str(self.database_path), "TESTING": True}, root / "config.py"
        )
        self.client = self.app.test_client()
        token = token_from(self.client.get("/login"))
        response = self.client.post(
            "/login",
            data={
                "username": "admin",
                "password": self.app.config["ADMIN_PASSWORD"],
                "csrf_token": token,
            },
        )
        self.assertEqual(response.status_code, 302)

    def post_form(self, path, data):
        token_path = path
        if path.endswith("/excluir"):
            token_path = "/clientes/" if path.startswith("/clientes/") else "/produtos/"
        token = token_from(self.client.get(token_path))
        return self.client.post(
            path, data={**data, "csrf_token": token}, follow_redirects=True
        )

    def count(self, table):
        with closing(sqlite3.connect(self.database_path)) as connection:
            return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_clients_create_search_edit_and_delete(self):
        response = self.post_form(
            "/clientes/novo",
            {
                "name": "  Ana Costa  ",
                "email": "ana@example.com",
                "phone": "(11) 99999-9999",
                "company": "Exemplo Ltda",
                "notes": "Cliente de teste",
            },
        )
        self.assertIn("Cliente cadastrado", response.get_data(as_text=True))
        self.assertEqual(self.count("clients"), 1)
        self.assertIn("Ana Costa", self.client.get("/clientes/?q=Ana").get_data(as_text=True))
        self.assertIn("Nenhum cliente encontrado", self.client.get("/clientes/?q=Bruno").get_data(as_text=True))
        self.assertIn("Nenhum cliente encontrado", self.client.get("/clientes/?q=%25").get_data(as_text=True))
        response = self.post_form(
            "/clientes/1/editar",
            {
                "name": "Ana Silva",
                "email": "ana.silva@example.com",
                "phone": "11988888888",
                "company": "",
                "notes": "",
            },
        )
        self.assertIn("Cliente atualizado", response.get_data(as_text=True))
        self.assertIn("Ana Silva", self.client.get("/clientes/").get_data(as_text=True))
        response = self.post_form("/clientes/1/excluir", {})
        self.assertIn("Cliente excluído", response.get_data(as_text=True))
        self.assertEqual(self.count("clients"), 0)

    def test_clients_reject_invalid_data_and_delete_without_csrf(self):
        response = self.post_form(
            "/clientes/novo",
            {"name": " ", "email": "invalido", "phone": "123", "company": "", "notes": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Informe um e-mail válido", response.get_data(as_text=True))
        self.assertIn("Informe um telefone válido", response.get_data(as_text=True))
        self.assertEqual(self.count("clients"), 0)
        self.assertEqual(self.client.post("/clientes/1/excluir").status_code, 400)

    def test_products_create_edit_price_and_delete(self):
        response = self.post_form(
            "/produtos/novo",
            {"name": "Consultoria", "description": "Sessão de teste", "unit_price": "125,50"},
        )
        self.assertIn("cadastrado", response.get_data(as_text=True))
        with closing(sqlite3.connect(self.database_path)) as connection:
            self.assertEqual(connection.execute("SELECT unit_price_cents FROM products").fetchone()[0], 12550)
        self.assertIn("R$ 125,50", self.client.get("/produtos/").get_data(as_text=True))
        response = self.post_form(
            "/produtos/1/editar",
            {"name": "Consultoria Premium", "description": "Plano atualizado", "unit_price": "200.75"},
        )
        self.assertIn("atualizado", response.get_data(as_text=True))
        self.assertIn("R$ 200,75", self.client.get("/produtos/").get_data(as_text=True))
        response = self.post_form("/produtos/1/excluir", {})
        self.assertIn("excluído", response.get_data(as_text=True))
        self.assertEqual(self.count("products"), 0)

    def test_products_reject_invalid_price(self):
        for price in ("-1", "10,999", "1.234,56", "abc"):
            response = self.post_form(
                "/produtos/novo",
                {"name": "Teste", "description": "Teste de preço", "unit_price": price},
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn("preço válido", response.get_data(as_text=True))
        missing_description = self.post_form(
            "/produtos/novo",
            {"name": "Teste", "description": "", "unit_price": "10,00"},
        )
        self.assertIn("Campo obrigatório", missing_description.get_data(as_text=True))
        self.assertEqual(self.count("products"), 0)

    def test_linked_records_cannot_be_deleted(self):
        self.post_form(
            "/clientes/novo",
            {"name": "Maria", "email": "maria@example.com", "phone": "11999999999", "company": "", "notes": ""},
        )
        self.post_form(
            "/produtos/novo",
            {"name": "Serviço", "description": "Serviço de teste", "unit_price": "50,00"},
        )
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.execute(
                """INSERT INTO quotes (client_id, client_name, client_email, client_phone, total_cents)
                   VALUES (1, 'Maria', 'maria@example.com', '11999999999', 5000)"""
            )
            connection.execute(
                """INSERT INTO quote_items
                   (quote_id, product_id, product_name, quantity, unit_price_cents, line_total_cents)
                   VALUES (1, 1, 'Serviço', 1, 5000, 5000)"""
            )
            connection.commit()
        client_response = self.post_form("/clientes/1/excluir", {})
        product_response = self.post_form("/produtos/1/excluir", {})
        self.assertIn("não pode ser excluído", client_response.get_data(as_text=True))
        self.assertIn("não pode ser excluído", product_response.get_data(as_text=True))
        self.assertEqual(self.count("clients"), 1)
        self.assertEqual(self.count("products"), 1)


if __name__ == "__main__":
    unittest.main()
