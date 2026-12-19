"""Orçamentos, instantâneos dos dados e indicadores."""

from datetime import datetime, timezone

from db import get_db


STATUSES = ("Enviado", "Aprovado", "Recusado")


def format_local_date(value):
    if not value:
        return ""
    created_utc = datetime.fromisoformat(value).replace(tzinfo=timezone.utc)
    return created_utc.astimezone().strftime("%d/%m/%Y")


class QuoteInputError(ValueError):
    """Dados de cadastro inexistentes ou inválidos para um orçamento."""


def create_quote(client_id, selected_items, notes):
    connection = get_db()
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        client = connection.execute(
            "SELECT * FROM clients WHERE id = ?", (client_id,)
        ).fetchone()
        if client is None:
            raise QuoteInputError("Selecione um cliente válido.")

        product_ids = list({product_id for product_id, _ in selected_items})
        placeholders = ", ".join("?" for _ in product_ids)
        products = connection.execute(
            f"SELECT * FROM products WHERE id IN ({placeholders})", product_ids
        ).fetchall()
        product_by_id = {product["id"]: product for product in products}
        if len(product_by_id) != len(product_ids):
            raise QuoteInputError("Um dos produtos selecionados não está disponível.")

        lines = []
        for product_id, quantity in selected_items:
            product = product_by_id[product_id]
            line_total = product["unit_price_cents"] * quantity
            lines.append((product, quantity, line_total))
        total_cents = sum(line_total for _, _, line_total in lines)

        cursor = connection.execute(
            """INSERT INTO quotes
               (client_id, client_name, client_email, client_phone, client_company,
                notes, total_cents)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                client_id,
                client["name"],
                client["email"],
                client["phone"],
                client["company"],
                notes or None,
                total_cents,
            ),
        )
        quote_id = cursor.lastrowid
        connection.executemany(
            """INSERT INTO quote_items
               (quote_id, product_id, product_name, product_description,
                quantity, unit_price_cents, line_total_cents)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    quote_id,
                    product["id"],
                    product["name"],
                    product["description"],
                    quantity,
                    product["unit_price_cents"],
                    line_total,
                )
                for product, quantity, line_total in lines
            ],
        )
    return quote_id


def list_quotes():
    return get_db().execute(
        "SELECT * FROM quotes ORDER BY id DESC"
    ).fetchall()


def recent_quotes(limit=5):
    return get_db().execute(
        "SELECT * FROM quotes ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()


def quote_counts():
    return get_db().execute(
        """SELECT COUNT(*) AS created,
           SUM(CASE WHEN status = 'Aprovado' THEN 1 ELSE 0 END) AS approved,
           SUM(CASE WHEN status = 'Recusado' THEN 1 ELSE 0 END) AS refused
           FROM quotes"""
    ).fetchone()


def get_quote(quote_id):
    return get_db().execute("SELECT * FROM quotes WHERE id = ?", (quote_id,)).fetchone()


def get_quote_items(quote_id):
    return get_db().execute(
        "SELECT * FROM quote_items WHERE quote_id = ? ORDER BY id", (quote_id,)
    ).fetchall()


def list_client_quotes(client_id):
    return get_db().execute(
        "SELECT * FROM quotes WHERE client_id = ? ORDER BY id DESC", (client_id,)
    ).fetchall()


def update_quote_status(quote_id, status):
    if status not in STATUSES:
        raise QuoteInputError("Selecione um status válido.")
    connection = get_db()
    with connection:
        connection.execute(
            "UPDATE quotes SET status = ? WHERE id = ?", (status, quote_id)
        )
