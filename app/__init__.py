from flask import Flask, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from config import Config

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    from app import models, auth, agenda
    from app.comandos import registrar_comandos
    registrar_comandos(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(agenda.bp)

    @app.route("/")
    def inicio():
        return redirect(url_for("auth.login"))

    return app