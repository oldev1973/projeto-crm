"""Acesso ao sistema e proteção das páginas."""

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from flask_wtf import FlaskForm
from werkzeug.security import check_password_hash
from wtforms import PasswordField, StringField
from wtforms.validators import DataRequired

from db import get_db


auth = Blueprint("auth", __name__)


class LoginForm(FlaskForm):
    username = StringField("Usuário", validators=[DataRequired()])
    password = PasswordField("Senha", validators=[DataRequired()])


def require_login():
    if request.endpoint in {"auth.login", "static"}:
        return None
    user_id = session.get("user_id")
    g.user = None
    if user_id is not None:
        g.user = get_db().execute(
            "SELECT id, username FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    if g.user is None:
        if user_id is not None:
            session.pop("user_id", None)
        return redirect(url_for("auth.login"))
    return None


@auth.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = get_db().execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (form.username.data.strip(),),
        ).fetchone()
        if user is not None and check_password_hash(user["password_hash"], form.password.data):
            session.clear()
            session["user_id"] = user["id"]
            flash("Acesso autorizado. Bem-vindo!", "success")
            return redirect(url_for("index"))
        flash("Usuário ou senha inválidos.", "error")
    elif request.method == "POST" and not form.csrf_token.errors:
        flash("Preencha usuário e senha.", "error")
    return render_template("login.html", form=form)


@auth.post("/logout")
def logout():
    session.clear()
    flash("Você saiu do sistema.", "success")
    return redirect(url_for("auth.login"))
