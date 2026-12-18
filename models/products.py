"""Consultas de produtos e serviços no SQLite."""

import re

from db import get_db


PRICE_PATTERN = re.compile(r"^[0-9]+(?:[,.][0-9]{1,2})?$")


def parse_price_to_cents(value):
    value = value.strip()
    if not PRICE_PATTERN.fullmatch(value):
        raise ValueError("Informe um preço válido, como 150,00.")
    whole, _, fraction = value.replace(".", ",").partition(",")
    cents = int(whole) * 100 + int(fraction.ljust(2, "0") or "0")
    if cents > 999_999_999_99:
        raise ValueError("O preço informado é muito alto.")
    return cents


def format_price(cents):
    whole, fraction = divmod(cents, 100)
    return f"{whole:,}".replace(",", ".") + f",{fraction:02d}"


def list_products():
    return get_db().execute(
        "SELECT * FROM products ORDER BY name COLLATE NOCASE, id"
    ).fetchall()


def get_product(product_id):
    return get_db().execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()


def create_product(values):
    connection = get_db()
    with connection:
        cursor = connection.execute(
            """INSERT INTO products (name, description, unit_price_cents)
               VALUES (:name, :description, :unit_price_cents)""",
            values,
        )
    return cursor.lastrowid


def update_product(product_id, values):
    connection = get_db()
    with connection:
        connection.execute(
            """UPDATE products SET name = :name, description = :description,
               unit_price_cents = :unit_price_cents WHERE id = :id""",
            {**values, "id": product_id},
        )


def delete_product(product_id):
    connection = get_db()
    with connection:
        connection.execute("DELETE FROM products WHERE id = ?", (product_id,))
