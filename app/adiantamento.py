import re
from datetime import datetime
from urllib.parse import quote

from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.auth import login_obrigatorio
from app.horarios import intervalo_livre
from app.models import Agendamento, Profissional

bp = Blueprint("adiantamento", __name__)

GANHO_MINIMO_MIN = 5


def proposta(concluido):
    """RN09: calcula se dá para adiantar o próximo cliente do mesmo dia."""
    if concluido.status != "concluido" or concluido.hora_fim_real is None:
        return None
    dia = concluido.data
    agora = datetime.now().replace(second=0, microsecond=0)
    base = max(datetime.combine(dia, concluido.hora_fim_real), agora)
    if base.date() != dia:
        return None

    proximo = (Agendamento.query
               .filter(Agendamento.profissional_id == concluido.profissional_id,
                       Agendamento.data == dia,
                       Agendamento.status == "agendado",
                       Agendamento.hora_inicio > concluido.hora_inicio)
               .order_by(Agendamento.hora_inicio).first())
    if proximo is None:
        return None

    inicio_atual = datetime.combine(dia, proximo.hora_inicio)
    ganho = int((inicio_atual - base).total_seconds() // 60)
    if ganho < GANHO_MINIMO_MIN:
        return None

    duracao = datetime.combine(dia, proximo.hora_fim_prevista) - inicio_atual
    novo_fim = base + duracao
    if not intervalo_livre(concluido.profissional, dia, base, novo_fim,
                           ignorar_id=proximo.id):
        return None
    return {"proximo": proximo, "novo_inicio": base, "novo_fim": novo_fim,
            "ganho": ganho}


def mensagem(dados, concluido):
    proximo = dados["proximo"]
    cliente = proximo.cliente
    antigo = proximo.hora_inicio.strftime("%H:%M")
    novo = dados["novo_inicio"].strftime("%H:%M")
    barbeiro = concluido.profissional.nome
    primeiro = cliente.nome.split()[0]
    if cliente.responsavel_nome:
        texto = (f"Oi, {cliente.responsavel_nome.split()[0]}! O {barbeiro} terminou "
                 f"antes. O horário de {primeiro} das {antigo} pode ser às {novo}. "
                 f"Conseguem vir agora?")
    else:
        texto = (f"Oi, {primeiro}! O {barbeiro} terminou antes. Seu horário das "
                 f"{antigo} pode ser às {novo}. Consegue vir agora?")
    destino = cliente.responsavel_whatsapp or cliente.whatsapp
    numero = re.sub(r"\D", "", destino or "")
    link = f"https://wa.me/55{numero}?text={quote(texto)}" if numero else None
    return texto, link


def agendamento_permitido(agendamento_id):
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    admin = session.get("perfil") == "administrador"
    if not admin and agendamento.profissional_id != session["profissional_id"]:
        return None
    return agendamento


def voltar_agenda(agendamento):
    return redirect(url_for("agenda.agenda_do_dia",
                            dia=agendamento.data.isoformat(),
                            profissional=agendamento.profissional_id))


@bp.route("/agendamentos/<int:agendamento_id>/adiantar")
@login_obrigatorio
def pagina(agendamento_id):
    concluido = agendamento_permitido(agendamento_id)
    if concluido is None:
        flash("Você não tem permissão para alterar este agendamento.")
        return redirect(url_for("agenda.agenda_do_dia"))
    dados = proposta(concluido)
    if dados is None:
        flash("Não há como adiantar o próximo cliente agora.")
        return voltar_agenda(concluido)
    texto, link = mensagem(dados, concluido)
    return render_template("adiantar.html", concluido=concluido, dados=dados,
                           texto=texto, link=link)


@bp.route("/agendamentos/<int:agendamento_id>/adiantar/aceitar", methods=["POST"])
@login_obrigatorio
def aceitar(agendamento_id):
    concluido = agendamento_permitido(agendamento_id)
    if concluido is None:
        flash("Você não tem permissão para alterar este agendamento.")
        return redirect(url_for("agenda.agenda_do_dia"))
    try:
        # trava o profissional e confere tudo de novo antes de mudar o horário
        (Profissional.query.filter_by(id=concluido.profissional_id)
         .with_for_update().all())
        dados = proposta(concluido)
        if dados is None or str(dados["proximo"].id) != request.form.get("proximo", ""):
            db.session.rollback()
            flash("Não foi possível adiantar: a situação da agenda mudou.")
            return voltar_agenda(concluido)
        proximo = dados["proximo"]
        proximo.hora_inicio = dados["novo_inicio"].time()
        proximo.hora_fim_prevista = dados["novo_fim"].time()
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash("Não foi possível concluir. Tente novamente.")
        return voltar_agenda(concluido)
    flash("Horário adiantado.")
    return voltar_agenda(concluido)