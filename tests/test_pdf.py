"""Download, conteúdo e paginação dos PDFs sem dados pessoais."""

import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from io import BytesIO
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

from app import create_app
from pdf.generator import build_quote_pdf


def csrf_token(response):
    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"', response.get_data(as_text=True)
    )
    if match is None:
        raise AssertionError("Token CSRF ausente")
    return match.group(1)


class PdfTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.database_path = root / "test.sqlite3"
        self.app = create_app(
            {"DATABASE": str(self.database_path), "TESTING": True}, root / "config.py"
        )
        self.client = self.app.test_client()
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.execute(
                "INSERT INTO clients (name, email, phone) VALUES (?, ?, ?)",
                ("Ana Costa", "ana@example.com", "11999999999"),
            )
            connection.execute(
                "INSERT INTO products (name, description, unit_price_cents) VALUES (?, ?, ?)",
                ("Consultoria", "Análise inicial", 12550),
            )
            connection.commit()

    def login_and_create_quote(self):
        token = csrf_token(self.client.get("/login"))
        self.client.post(
            "/login",
            data={
                "username": "admin",
                "password": self.app.config["ADMIN_PASSWORD"],
                "csrf_token": token,
            },
        )
        token = csrf_token(self.client.get("/orcamentos/novo"))
        response = self.client.post(
            "/orcamentos/novo",
            data={
                "client_id": "1", "product_id": "1", "quantity": "2",
                "notes": "Entrega em 30 dias", "csrf_token": token,
            },
        )
        self.assertEqual(response.status_code, 302)

    def test_download_requires_login_and_contains_proposal(self):
        self.login_and_create_quote()
        anonymous = self.app.test_client()
        self.assertIn("/login", anonymous.get("/orcamentos/1/pdf").headers["Location"])
        token = csrf_token(self.client.get("/orcamentos/1"))
        self.client.post(
            "/orcamentos/1/status",
            data={"status": "Aprovado", "csrf_token": token},
        )
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.execute("UPDATE clients SET name = 'Nome Atualizado' WHERE id = 1")
            connection.execute("UPDATE products SET name = 'Produto Atualizado' WHERE id = 1")
            connection.commit()
        response = self.client.get("/orcamentos/1/pdf")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/pdf")
        self.assertIn("orcamento-1.pdf", response.headers["Content-Disposition"])
        self.assertTrue(response.data.startswith(b"%PDF-"))
        text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(response.data)).pages)
        for expected in (
            "Empresa Exemplo", "contato@exemplo.com", "Ana Costa", "Consultoria",
            "Análise inicial", "2", "R$ 125,50", "R$ 251,00", "Aprovado",
            "Entrega em 30 dias", "Página 1",
        ):
            self.assertIn(expected, text)
        self.assertNotIn("Nome Atualizado", text)
        self.assertNotIn("Produto Atualizado", text)
        self.assertEqual(self.client.get("/orcamentos/999/pdf").status_code, 404)
        self.assertFalse(list(self.database_path.parent.glob("*.pdf")))

    def test_long_items_and_notes_span_pages_without_losing_content(self):
        quote = {
            "id": 42, "status": "Aprovado", "created_at": "2026-12-18 10:00:00",
            "client_name": "Cliente Fictício", "client_company": "Empresa Teste",
            "client_email": "cliente@example.com", "client_phone": "11999999999",
            "total_cents": 18 * 9999, "notes": "Observação longa. " * 100 + "FIM DAS OBSERVAÇÕES",
        }
        items = [
            {
                "product_name": f"Item {index:02d}",
                "product_description": "Descrição detalhada para conferir a quebra de linha. " * 18 + f" FIM ITEM {index:02d}",
                "quantity": 1, "unit_price_cents": 9999, "line_total_cents": 9999,
            }
            for index in range(1, 19)
        ]
        company = {
            "COMPANY_NAME": "Empresa Exemplo", "COMPANY_EMAIL": "contato@exemplo.com",
            "COMPANY_PHONE": "(11) 0000-0000", "COMPANY_ADDRESS": "Rua Exemplo, 100",
            "COMPANY_LOGO": "", "PROJECT_ROOT": str(self.database_path.parent),
        }
        reader = PdfReader(build_quote_pdf(quote, items, company))
        self.assertGreaterEqual(len(reader.pages), 3)
        pages = [page.extract_text() for page in reader.pages]
        text = "\n".join(pages)
        normalized_text = re.sub(r"\s+", " ", text)
        for index in range(1, 19):
            self.assertIn(f"Item {index:02d}", text)
            self.assertIn(f"FIM ITEM {index:02d}", normalized_text)
        self.assertIn("FIM DAS OBSERVAÇÕES", normalized_text)
        self.assertIn("R$ 1.799,82", text)
        for number, page in enumerate(pages, 1):
            self.assertIn(f"Página {number}", page)

    def test_custom_png_and_jpeg_logo(self):
        quote = {
            "id": 1, "status": "Recusado", "created_at": "2026-12-18 10:00:00",
            "client_name": "Ana Costa", "client_company": None,
            "client_email": "ana@example.com", "client_phone": "11999999999",
            "total_cents": 100, "notes": None,
        }
        items = [{
            "product_name": "Serviço", "product_description": "Exemplo", "quantity": 1,
            "unit_price_cents": 100, "line_total_cents": 100,
        }]
        for extension in ("png", "jpg"):
            path = self.database_path.parent / f"logo.{extension}"
            Image.new("RGB", (180, 70), (37, 99, 235)).save(path)
            company = {
                "COMPANY_NAME": "Empresa Exemplo", "COMPANY_EMAIL": "contato@exemplo.com",
                "COMPANY_PHONE": "(11) 0000-0000", "COMPANY_ADDRESS": "Rua Exemplo",
                "COMPANY_LOGO": str(path), "PROJECT_ROOT": str(self.database_path.parent),
            }
            reader = PdfReader(build_quote_pdf(quote, items, company))
            xobjects = reader.pages[0]["/Resources"]["/XObject"].get_object()
            self.assertTrue(
                any(image.get_object()["/Subtype"] == "/Image" for image in xobjects.values())
            )

    def test_extreme_description_wraps_without_layout_error(self):
        quote = {
            "id": 7, "status": "Enviado", "created_at": "2026-12-18 10:00:00",
            "client_name": "Ana Costa", "client_company": None,
            "client_email": "ana@example.com", "client_phone": "11999999999",
            "total_cents": 100, "notes": None,
        }
        item = {
            "product_name": "Texto longo", "product_description": "x" * 900 + "\n" * 50 + "FIM",
            "quantity": 1, "unit_price_cents": 100, "line_total_cents": 100,
        }
        company = {
            "COMPANY_NAME": "Empresa Exemplo", "COMPANY_EMAIL": "contato@exemplo.com",
            "COMPANY_PHONE": "(11) 0000-0000", "COMPANY_ADDRESS": "Rua Exemplo",
            "COMPANY_LOGO": "", "PROJECT_ROOT": str(self.database_path.parent),
        }
        pages = PdfReader(build_quote_pdf(quote, [item], company)).pages
        self.assertIn("FIM", "\n".join(page.extract_text() for page in pages))


if __name__ == "__main__":
    unittest.main()
