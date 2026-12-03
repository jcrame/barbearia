from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app import db
from app.models import Profissional

bp = Blueprint("auth", __name__)


def login_obrigatorio(funcao):
    @wraps(funcao)
    def protegida(*args, **kwargs):
        profissional_id = session.get("profissional_id")
        profissional = db.session.get(Profissional, profissional_id) if profissional_id else None
        if profissional is None or not profissional.ativo:
            session.clear()
            return redirect(url_for("auth.login"))
        session["perfil"] = profissional.perfil
        session["nome"] = profissional.nome
        return funcao(*args, **kwargs)
    return protegida


def somente_admin(funcao):
    @wraps(funcao)
    def protegida(*args, **kwargs):
        if session.get("perfil") != "administrador":
            flash("Você não tem permissão para acessar esta área.")
            return redirect(url_for("agenda.agenda_do_dia"))
        return funcao(*args, **kwargs)
    return protegida


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")

        if not email or not senha:
            flash("Informe e-mail e senha.")
            return render_template("login.html", email=email)
        if "@" not in email or "." not in email.split("@")[-1]:
            flash("Informe um e-mail válido.")
            return render_template("login.html", email=email)

        profissional = Profissional.query.filter_by(email=email).first()
        if (profissional is None or not profissional.ativo
                or not profissional.conferir_senha(senha)):
            flash("E-mail ou senha incorretos.")
            return render_template("login.html", email=email)

        session.clear()
        session["profissional_id"] = profissional.id
        session["perfil"] = profissional.perfil
        session["nome"] = profissional.nome
        return redirect(url_for("agenda.agenda_do_dia"))

    return render_template("login.html", email="")


@bp.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("auth.login"))