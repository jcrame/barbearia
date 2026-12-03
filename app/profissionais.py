import re
from flask import (Blueprint, render_template, request, redirect, url_for,
                   flash, session)
from sqlalchemy.exc import IntegrityError
from app import db
from app.auth import login_obrigatorio, somente_admin
from app.models import Profissional, Servico

bp = Blueprint("profissionais", __name__)

EMAIL_OK = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def ids_marcados(form):
    return [int(v) for v in form.getlist("servicos") if v.isdigit()]


def validar(form, profissional=None):
    erros = []
    nome = form.get("nome", "").strip()
    if not nome:
        erros.append("Informe o nome do profissional.")
    elif len(nome) > 100:
        erros.append("O nome pode ter no máximo 100 caracteres.")

    email = form.get("email", "").strip().lower()
    if not EMAIL_OK.match(email) or len(email) > 120:
        erros.append("Informe um e-mail válido.")
    else:
        existente = Profissional.query.filter_by(email=email).first()
        if existente and (profissional is None or existente.id != profissional.id):
            erros.append("Já existe um profissional com esse e-mail.")

    senha = form.get("senha", "")
    if profissional is None and not senha:
        erros.append("Informe a senha.")
    elif senha and len(senha) < 8:
        erros.append("A senha precisa ter pelo menos 8 caracteres.")

    perfil = form.get("perfil", "")
    if perfil not in ("profissional", "administrador"):
        erros.append("Escolha um perfil válido.")
    elif (profissional is not None
          and profissional.id == session.get("profissional_id")
          and perfil != "administrador"):
        erros.append("Você não pode tirar o seu próprio perfil de administrador.")

    ids = set(ids_marcados(form))
    servicos = (Servico.query.filter(Servico.id.in_(ids), Servico.ativo.is_(True)).all()
                if ids else [])
    if len(servicos) != len(ids):
        erros.append("Há um serviço inválido na seleção.")

    dados = {"nome": nome, "email": email, "senha": senha,
             "perfil": perfil, "servicos": servicos}
    return erros, dados


def tela(editando=None, valores=None, marcados=None):
    profissionais = Profissional.query.order_by(
        Profissional.ativo.desc(), Profissional.nome).all()
    servicos = Servico.query.filter_by(ativo=True).order_by(Servico.nome).all()
    return render_template("profissionais.html", profissionais=profissionais,
                           servicos=servicos, editando=editando,
                           valores=valores or {}, marcados=marcados or [])


@bp.route("/profissionais", methods=["GET", "POST"])
@login_obrigatorio
@somente_admin
def lista():
    if request.method == "POST":
        erros, dados = validar(request.form)
        if erros:
            for erro in erros:
                flash(erro)
            return tela(valores=request.form, marcados=ids_marcados(request.form))
        novo = Profissional(nome=dados["nome"], email=dados["email"],
                            perfil=dados["perfil"])
        novo.definir_senha(dados["senha"])
        novo.servicos = dados["servicos"]
        db.session.add(novo)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Já existe um profissional com esse e-mail.")
            return tela(valores=request.form, marcados=ids_marcados(request.form))
        flash("Profissional salvo.")
        return redirect(url_for("profissionais.lista"))
    return tela()


@bp.route("/profissionais/<int:profissional_id>/editar", methods=["GET", "POST"])
@login_obrigatorio
@somente_admin
def editar(profissional_id):
    profissional = db.get_or_404(Profissional, profissional_id)
    if request.method == "POST":
        erros, dados = validar(request.form, profissional)
        if erros:
            for erro in erros:
                flash(erro)
            return tela(editando=profissional, valores=request.form,
                        marcados=ids_marcados(request.form))
        profissional.nome = dados["nome"]
        profissional.email = dados["email"]
        profissional.perfil = dados["perfil"]
        profissional.servicos = dados["servicos"]
        if dados["senha"]:
            profissional.definir_senha(dados["senha"])
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Já existe um profissional com esse e-mail.")
            return tela(editando=profissional, valores=request.form,
                        marcados=ids_marcados(request.form))
        flash("Profissional atualizado.")
        return redirect(url_for("profissionais.lista"))
    valores = {"nome": profissional.nome, "email": profissional.email,
               "perfil": profissional.perfil}
    return tela(editando=profissional, valores=valores,
                marcados=[s.id for s in profissional.servicos])


@bp.route("/profissionais/<int:profissional_id>/alternar", methods=["POST"])
@login_obrigatorio
@somente_admin
def alternar(profissional_id):
    profissional = db.get_or_404(Profissional, profissional_id)
    if profissional.id == session.get("profissional_id"):
        flash("Você não pode inativar a sua própria conta.")
        return redirect(url_for("profissionais.lista"))
    profissional.ativo = not profissional.ativo
    db.session.commit()
    flash("Profissional ativado." if profissional.ativo else "Profissional inativado.")
    return redirect(url_for("profissionais.lista"))