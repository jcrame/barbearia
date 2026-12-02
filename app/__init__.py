from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    from app import models
    from app.comandos import registrar_comandos
    registrar_comandos(app)

    @app.route("/")
    def inicio():
        return "Corte Fino no ar"

    @app.route("/teste-banco")
    def teste_banco():
        total = db.session.execute(db.text("SELECT COUNT(*) FROM servicos")).scalar()
        return f"Conectado ao banco. Serviços cadastrados: {total}"

    return app