"""Formulários e rotas do cadastro de clientes."""

import re
import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from models.clients import (
    create_client,
    delete_client,
    get_client,
    list_clients,
    update_client,
)


clients = Blueprint("clients", __name__, url_prefix="/clientes")
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE_PATTERN = re.compile(r"^[0-9()+.\-/ ]+$")


def strip_text(value):
    return value.strip() if isinstance(value, str) else value


class ClientForm(FlaskForm):
    name = StringField("Nome", filters=[strip_text], validators=[DataRequired(message="Campo obrigatório."), Length(max=120, message="Use no máximo 120 caracteres.")])
    email = StringField("E-mail", filters=[strip_text], validators=[DataRequired(message="Campo obrigatório."), Length(max=254, message="Use no máximo 254 caracteres.")])
    phone = StringField("Telefone", filters=[strip_text], validators=[DataRequired(message="Campo obrigatório."), Length(max=25, message="Use no máximo 25 caracteres.")])
    company = StringField("Empresa (opcional)", filters=[strip_text], validators=[Optional(), Length(max=120, message="Use no máximo 120 caracteres.")])
    notes = TextAreaField("Observações", filters=[strip_text], validators=[Optional(), Length(max=2000, message="Use no máximo 2000 caracteres.")])

    def validate_email(self, field):
        if field.data and not EMAIL_PATTERN.fullmatch(field.data):
            raise ValidationError("Informe um e-mail válido.")

    def validate_phone(self, field):
        if field.data and (
            not PHONE_PATTERN.fullmatch(field.data)
            or sum(character.isdigit() for character in field.data) < 7
        ):
            raise ValidationError("Informe um telefone válido com pelo menos 7 dígitos.")


def form_values(form):
    return {
        "name": form.name.data,
        "email": form.email.data,
        "phone": form.phone.data,
        "company": form.company.data or None,
        "notes": form.notes.data or None,
    }


@clients.get("/")
def index():
    search = request.args.get("q", "").strip()[:120]
    return render_template(
        "clients/list.html", clients=list_clients(search), search=search
    )


@clients.route("/novo", methods=["GET", "POST"])
def create():
    form = ClientForm()
    if form.validate_on_submit():
        create_client(form_values(form))
        flash("Cliente cadastrado com sucesso.", "success")
        return redirect(url_for("clients.index"))
    return render_template("clients/form.html", form=form, editing=False)


@clients.route("/<int:client_id>/editar", methods=["GET", "POST"])
def edit(client_id):
    client = get_client(client_id)
    if client is None:
        abort(404)
    form = ClientForm(data=dict(client)) if request.method == "GET" else ClientForm()
    if form.validate_on_submit():
        update_client(client_id, form_values(form))
        flash("Cliente atualizado com sucesso.", "success")
        return redirect(url_for("clients.index"))
    return render_template("clients/form.html", form=form, editing=True)


@clients.post("/<int:client_id>/excluir")
def delete(client_id):
    if get_client(client_id) is None:
        abort(404)
    try:
        delete_client(client_id)
    except sqlite3.IntegrityError:
        flash("Este cliente possui orçamentos e não pode ser excluído.", "error")
    else:
        flash("Cliente excluído com sucesso.", "success")
    return redirect(url_for("clients.index"))
