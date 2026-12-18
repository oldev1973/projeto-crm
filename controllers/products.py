"""Formulários e rotas do cadastro de produtos e serviços."""

import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField
from wtforms.validators import DataRequired, Length, ValidationError

from models.products import (
    create_product,
    delete_product,
    get_product,
    list_products,
    parse_price_to_cents,
    update_product,
)


products = Blueprint("products", __name__, url_prefix="/produtos")


def strip_text(value):
    return value.strip() if isinstance(value, str) else value


class ProductForm(FlaskForm):
    name = StringField("Nome", filters=[strip_text], validators=[DataRequired(message="Campo obrigatório."), Length(max=120, message="Use no máximo 120 caracteres.")])
    description = TextAreaField("Descrição", filters=[strip_text], validators=[DataRequired(message="Campo obrigatório."), Length(max=1000, message="Use no máximo 1000 caracteres.")])
    unit_price = StringField("Preço unitário (R$)", filters=[strip_text], validators=[DataRequired(message="Campo obrigatório.")])

    def validate_unit_price(self, field):
        try:
            parse_price_to_cents(field.data or "")
        except ValueError as error:
            raise ValidationError(str(error)) from error


def form_values(form):
    return {
        "name": form.name.data,
        "description": form.description.data or None,
        "unit_price_cents": parse_price_to_cents(form.unit_price.data),
    }


@products.get("/")
def index():
    return render_template("products/list.html", products=list_products())


@products.route("/novo", methods=["GET", "POST"])
def create():
    form = ProductForm()
    if form.validate_on_submit():
        create_product(form_values(form))
        flash("Produto ou serviço cadastrado com sucesso.", "success")
        return redirect(url_for("products.index"))
    return render_template("products/form.html", form=form, editing=False)


@products.route("/<int:product_id>/editar", methods=["GET", "POST"])
def edit(product_id):
    product = get_product(product_id)
    if product is None:
        abort(404)
    if request.method == "GET":
        form = ProductForm(data={
            "name": product["name"],
            "description": product["description"],
            "unit_price": f"{product['unit_price_cents'] // 100},{product['unit_price_cents'] % 100:02d}",
        })
    else:
        form = ProductForm()
    if form.validate_on_submit():
        update_product(product_id, form_values(form))
        flash("Produto ou serviço atualizado com sucesso.", "success")
        return redirect(url_for("products.index"))
    return render_template("products/form.html", form=form, editing=True)


@products.post("/<int:product_id>/excluir")
def delete(product_id):
    if get_product(product_id) is None:
        abort(404)
    try:
        delete_product(product_id)
    except sqlite3.IntegrityError:
        flash("Este produto ou serviço possui orçamentos e não pode ser excluído.", "error")
    else:
        flash("Produto ou serviço excluído com sucesso.", "success")
    return redirect(url_for("products.index"))
