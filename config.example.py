"""Modelo público. O aplicativo cria config.py com segredos locais na primeira execução."""

from pathlib import Path

SECRET_KEY = "__SECRET_KEY__"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "__ADMIN_PASSWORD__"

COMPANY_NAME = "Empresa Exemplo"
COMPANY_EMAIL = "contato@exemplo.com"
COMPANY_PHONE = "(11) 0000-0000"
COMPANY_ADDRESS = "Rua Exemplo, 100 - São Paulo/SP"
COMPANY_LOGO = ""

DATABASE = str(Path(__file__).resolve().parent / "crm.sqlite3")
HOST = "127.0.0.1"
PORT = 5000
AUTO_OPEN_BROWSER = True
