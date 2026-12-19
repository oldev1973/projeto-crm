"""Criação, consulta e mudança de status dos orçamentos."""

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_file, url_for

from models.clients import get_client, list_clients
from models.products import list_products
from models.quotes import (
    QuoteInputError,
    STATUSES,
    create_quote,
    get_quote,
    get_quote_items,
    list_client_quotes,
    list_quotes,
    update_quote_status,
)
from pdf.generator import build_quote_pdf


quotes = Blueprint("quotes", __name__, url_prefix="/orcamentos")
MAX_ITEMS = 50
MAX_QUANTITY = 10_000


def positive_integer(value, label, maximum):
    value = value.strip()
    if not value.isascii() or not value.isdecimal() or len(value) > 10:
        raise QuoteInputError(f"Informe {label} válido.")
    number = int(value)
    if not 1 <= number <= maximum:
        raise QuoteInputError(f"Informe {label} válido.")
    return number


def parse_quote_form(form):
    client_id = positive_integer(form.get("client_id", ""), "um cliente", 2_147_483_647)
    notes = form.get("notes", "").strip()
    if len(notes) > 2000:
        raise QuoteInputError("As observações devem ter no máximo 2000 caracteres.")
    product_ids = form.getlist("product_id")
    quantities = form.getlist("quantity")
    if not product_ids or len(product_ids) != len(quantities) or len(product_ids) > MAX_ITEMS:
        raise QuoteInputError("Adicione de 1 a 50 itens ao orçamento.")
    items = [
        (
            positive_integer(product_id, "um produto", 2_147_483_647),
            positive_integer(quantity, "uma quantidade", MAX_QUANTITY),
        )
        for product_id, quantity in zip(product_ids, quantities)
    ]
    return client_id, items, notes


@quotes.get("/")
def index():
    return render_template("quotes/list.html", quotes=list_quotes())


@quotes.route("/novo", methods=["GET", "POST"])
def create():
    selected_client = ""
    rows = [{"product_id": "", "quantity": "1"}]
    notes = ""
    if request.method == "POST":
        selected_client = request.form.get("client_id", "")
        notes = request.form.get("notes", "")
        ids = request.form.getlist("product_id")
        quantities = request.form.getlist("quantity")
        rows = [
            {"product_id": product_id, "quantity": quantities[index] if index < len(quantities) else ""}
            for index, product_id in enumerate(ids[:MAX_ITEMS])
        ] or rows
        try:
            client_id, selected_items, notes = parse_quote_form(request.form)
            quote_id = create_quote(client_id, selected_items, notes)
        except QuoteInputError as error:
            flash(str(error), "error")
        else:
            flash("Orçamento criado com sucesso.", "success")
            return redirect(url_for("quotes.detail", quote_id=quote_id))
    return render_template(
        "quotes/form.html",
        clients=list_clients(),
        products=list_products(),
        selected_client=selected_client,
        rows=rows,
        notes=notes,
    )


@quotes.get("/<int:quote_id>")
def detail(quote_id):
    quote = get_quote(quote_id)
    if quote is None:
        abort(404)
    return render_template(
        "quotes/detail.html", quote=quote, items=get_quote_items(quote_id), statuses=STATUSES
    )


@quotes.get("/<int:quote_id>/pdf")
def download_pdf(quote_id):
    quote = get_quote(quote_id)
    if quote is None:
        abort(404)
    company = {
        key: current_app.config.get(key)
        for key in (
            "COMPANY_NAME", "COMPANY_EMAIL", "COMPANY_PHONE",
            "COMPANY_ADDRESS", "COMPANY_LOGO",
        )
    }
    company["PROJECT_ROOT"] = current_app.root_path
    document = build_quote_pdf(quote, get_quote_items(quote_id), company)
    return send_file(
        document,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"orcamento-{quote_id}.pdf",
    )


@quotes.post("/<int:quote_id>/status")
def change_status(quote_id):
    if get_quote(quote_id) is None:
        abort(404)
    try:
        update_quote_status(quote_id, request.form.get("status", ""))
    except QuoteInputError as error:
        flash(str(error), "error")
    else:
        flash("Status atualizado com sucesso.", "success")
    return redirect(url_for("quotes.detail", quote_id=quote_id))


@quotes.get("/cliente/<int:client_id>")
def client_history(client_id):
    client = get_client(client_id)
    if client is None:
        abort(404)
    return render_template(
        "quotes/history.html", client=client, quotes=list_client_quotes(client_id)
    )
