"""Conexão SQLite e preparação idempotente do banco local."""

import sqlite3
from pathlib import Path

from flask import current_app, g
from werkzeug.security import generate_password_hash


SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db():
    if "db" not in g:
        database_path = Path(current_app.config["DATABASE"])
        database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


def close_db(error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    connection = get_db()
    connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    admin_username = current_app.config["ADMIN_USERNAME"]
    existing_admin = connection.execute(
        "SELECT id FROM users WHERE username = ?", (admin_username,)
    ).fetchone()
    if existing_admin is None:
        connection.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (
                admin_username,
                generate_password_hash(current_app.config["ADMIN_PASSWORD"]),
            ),
        )
        connection.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
