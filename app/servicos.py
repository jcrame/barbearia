from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import db
from app.auth import login_obrigatorio, somente_admin
from app.models import Servico

bp = Blueprint("servicos", __name__)


def validar(form, servico_id=None):
    erros = []
    nome = form.get("nome", "").strip()
    if not nome:
        erros.append("Informe o nome do serviço.")
    elif len(nome) > 80:
        erros.append("O nome pode ter no máximo 80 caracteres.")
    else:
        existente = Servico.query.filter(
            db.func.lower(Servico.nome) == nome.lower()).first()
        if existente and existente.id != servico_id:
            erros.append("Já existe um serviço com esse nome.")

    try:
        duracao = int(form.get("duracao_min", ""))
    except ValueError:
        duracao = None
    if duracao is None or not 1 <= duracao <= 600:
        erros.append("A duração deve ser um número inteiro de 1 a 600 minutos.")

    try:
        preco = Decimal(form.get("preco", "").replace(",", "."))
        if not preco.is_finite():
            preco = None
    except InvalidOperation:
        preco = None
    if preco is None or not 0 <= preco <= Decimal("9999.99"):
        erros.append("O preço deve ser um valor de 0 a 9999,99.")

    try:
        intervalo = int(form.get("intervalo_min", "") or "0")
    except ValueError:
        intervalo = None
    if intervalo is None or not 0 <= intervalo <= 600:
        erros.append("O intervalo deve ser um número inteiro de 0 a 600 minutos.")

    dados = {"nome": nome, "duracao_min": duracao, "preco": preco,
             "intervalo_min": intervalo}
    return erros, dados


def tela(editando=None, valores=None):
    servicos = Servico.query.order_by(Servico.ativo.desc(), Servico.nome).all()
    return render_template("servicos.html", servicos=servicos,
                           editando=editando, valores=valores or {})


@bp.route("/servicos", methods=["GET", "POST"])
@login_obrigatorio
@somente_admin
def lista():
    if request.method == "POST":
        erros, dados = validar(request.form)
        if erros:
            for erro in erros:
                flash(erro)
            return tela(valores=request.form)
        db.session.add(Servico(**dados))
        db.session.commit()
        flash("Serviço salvo.")
        return redirect(url_for("servicos.lista"))
    return tela()


@bp.route("/servicos/<int:servico_id>/editar", methods=["GET", "POST"])
@login_obrigatorio
@somente_admin
def editar(servico_id):
    servico = db.get_or_404(Servico, servico_id)
    if request.method == "POST":
        erros, dados = validar(request.form, servico_id)
        if erros:
            for erro in erros:
                flash(erro)
            return tela(editando=servico, valores=request.form)
        for campo, valor in dados.items():
            setattr(servico, campo, valor)
        db.session.commit()
        flash("Serviço atualizado.")
        return redirect(url_for("servicos.lista"))
    valores = {"nome": servico.nome, "duracao_min": servico.duracao_min,
               "preco": f"{servico.preco:.2f}".replace(".", ","),
               "intervalo_min": servico.intervalo_min}
    return tela(editando=servico, valores=valores)


@bp.route("/servicos/<int:servico_id>/alternar", methods=["POST"])
@login_obrigatorio
@somente_admin
def alternar(servico_id):
    servico = db.get_or_404(Servico, servico_id)
    servico.ativo = not servico.ativo
    db.session.commit()
    flash("Serviço ativado." if servico.ativo else "Serviço inativado.")
    return redirect(url_for("servicos.lista"))