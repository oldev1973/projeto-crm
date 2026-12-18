"""Consultas de clientes no SQLite."""

from db import get_db


def list_clients(search=""):
    connection = get_db()
    if search:
        escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return connection.execute(
            "SELECT * FROM clients WHERE name LIKE ? ESCAPE '\\' ORDER BY name COLLATE NOCASE, id",
            (f"%{escaped}%",),
        ).fetchall()
    return connection.execute(
        "SELECT * FROM clients ORDER BY name COLLATE NOCASE, id"
    ).fetchall()


def get_client(client_id):
    return get_db().execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()


def create_client(values):
    connection = get_db()
    with connection:
        cursor = connection.execute(
            """INSERT INTO clients (name, email, phone, company, notes)
               VALUES (:name, :email, :phone, :company, :notes)""",
            values,
        )
    return cursor.lastrowid


def update_client(client_id, values):
    connection = get_db()
    with connection:
        connection.execute(
            """UPDATE clients SET name = :name, email = :email, phone = :phone,
               company = :company, notes = :notes WHERE id = :id""",
            {**values, "id": client_id},
        )


def delete_client(client_id):
    connection = get_db()
    with connection:
        connection.execute("DELETE FROM clients WHERE id = ?", (client_id,))
