"""Entrada do CRM local."""

import secrets
import webbrowser
from pathlib import Path
from runpy import run_path

from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect
from werkzeug.serving import make_server

from controllers.auth import auth, require_login
from controllers.clients import clients
from controllers.products import products
from db import init_app
from models.products import format_price


ROOT = Path(__file__).resolve().parent
CONFIG_TEMPLATE = ROOT / "config.example.py"


def ensure_config(config_path):
    config_path = Path(config_path)
    if config_path.exists():
        return config_path
    config_path.parent.mkdir(parents=True, exist_ok=True)
    template = CONFIG_TEMPLATE.read_text(encoding="utf-8")
    generated = template.replace("__SECRET_KEY__", secrets.token_urlsafe(48))
    generated = generated.replace("__ADMIN_PASSWORD__", secrets.token_urlsafe(24))
    try:
        with config_path.open("x", encoding="utf-8") as output:
            output.write(generated)
    except FileExistsError:
        pass
    return config_path


def create_app(config_overrides=None, config_path=None):
    config_path = ensure_config(config_path or ROOT / "config.py")
    settings = run_path(str(config_path))
    app = Flask(__name__)
    app.config.update({key: value for key, value in settings.items() if key.isupper()})
    if config_overrides:
        app.config.update(config_overrides)
    init_app(app)
    CSRFProtect(app)
    app.register_blueprint(auth)
    app.register_blueprint(clients)
    app.register_blueprint(products)
    app.before_request(require_login)
    app.jinja_env.filters["brl"] = format_price

    @app.get("/")
    def index():
        return render_template("dashboard.html")

    return app


def serve_application(application, server_factory=None, browser_open=None):
    """Escuta apenas no computador local e abre uma única aba quando configurado."""
    server_factory = server_factory or make_server
    browser_open = browser_open or webbrowser.open
    host = "127.0.0.1"
    server = server_factory(host, application.config["PORT"], application)
    try:
        if application.config["AUTO_OPEN_BROWSER"] and not application.config["TESTING"]:
            browser_open(
                f"http://{host}:{application.config['PORT']}/"
            )
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    serve_application(create_app())
