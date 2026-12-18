"""Entrada do CRM. Nesta fase, prepara configuração e banco."""

import secrets
from pathlib import Path
from runpy import run_path

from flask import Flask

from db import init_app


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

    @app.get("/")
    def index():
        return "CRM preparado. A tela de login será adicionada na Fase 2."

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=application.config["HOST"],
        port=application.config["PORT"],
        debug=False,
        use_reloader=False,
    )
