from flask import Flask, redirect, url_for, flash, request
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect, CSRFError
from config import Config

db = SQLAlchemy()
csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    csrf.init_app(app)

    from app import (models, auth, agenda, servicos, profissionais,
                     disponibilidade, reserva, adiantamento, remarcar, balcao,
                     bloqueios, semana)
    from app.comandos import registrar_comandos
    registrar_comandos(app)
    app.register_blueprint(reserva.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(agenda.bp)
    app.register_blueprint(servicos.bp)
    app.register_blueprint(profissionais.bp)
    app.register_blueprint(disponibilidade.bp)
    app.register_blueprint(adiantamento.bp)
    app.register_blueprint(remarcar.bp)
    app.register_blueprint(balcao.bp)
    app.register_blueprint(bloqueios.bp)
    app.register_blueprint(semana.bp)

    @app.errorhandler(CSRFError)
    def csrf_invalido(erro):
        flash("Formulário inválido ou expirado. Tente novamente.")
        if request.path.startswith("/agendar"):
            return redirect(url_for("reserva.agendar"))
        return redirect(url_for("auth.login"))    

    return app