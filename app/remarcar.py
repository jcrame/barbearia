from datetime import date, datetime, timedelta

from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.agenda import acoes_permitidas
from app.auth import login_obrigatorio
from app.horarios import livres_por_duracao
from app.models import Agendamento, Profissional

bp = Blueprint("remarcar", __name__)

DIAS_ADIANTE_MAX = 60
RECUSA_PRAZO = "O prazo para alterar já passou."


def agendamento_permitido(agendamento_id):
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    admin = session.get("perfil") == "administrador"
    if not admin and agendamento.profissional_id != session["profissional_id"]:
        return None
    return agendamento


def duracao_min(agendamento):
    inicio = datetime.combine(agendamento.data, agendamento.hora_inicio)
    fim = datetime.combine(agendamento.data, agendamento.hora_fim_prevista)
    return int((fim - inicio).total_seconds() // 60)


def voltar_agenda(agendamento):
    return redirect(url_for("agenda.agenda_do_dia",
                            dia=agendamento.data.isoformat(),
                            profissional=agendamento.profissional_id))


def ler_dia(texto, padrao):
    hoje = date.today()
    try:
        dia = date.fromisoformat(texto or "")
    except ValueError:
        return padrao
    return dia if hoje <= dia <= hoje + timedelta(days=DIAS_ADIANTE_MAX) else padrao


def conferir(agendamento_id):
    """Devolve (agendamento, redirecionamento). Um dos dois é None."""
    agendamento = agendamento_permitido(agendamento_id)
    if agendamento is None:
        flash("Você não tem permissão para alterar este agendamento.")
        return None, redirect(url_for("agenda.agenda_do_dia"))
    if agendamento.status != "agendado":
        flash("Este agendamento já foi finalizado.")
        return None, voltar_agenda(agendamento)
    if not acoes_permitidas(agendamento, datetime.now())["remarcar"]:
        flash(RECUSA_PRAZO)
        return None, voltar_agenda(agendamento)
    return agendamento, None


@bp.route("/agendamentos/<int:agendamento_id>/remarcar")
@login_obrigatorio
def pagina(agendamento_id):
    agendamento, saida = conferir(agendamento_id)
    if saida is not None:
        return saida
    hoje = date.today()
    dia = ler_dia(request.args.get("dia"), max(hoje, agendamento.data))
    livres = livres_por_duracao(agendamento.profissional, dia,
                                duracao_min(agendamento),
                                ignorar_id=agendamento.id)
    return render_template(
        "remarcar.html", agendamento=agendamento, dia=dia, livres=livres,
        hoje=hoje.isoformat(),
        limite=(hoje + timedelta(days=DIAS_ADIANTE_MAX)).isoformat(),
        ontem=dia - timedelta(days=1) if dia > hoje else None,
        amanha=dia + timedelta(days=1)
        if dia < hoje + timedelta(days=DIAS_ADIANTE_MAX) else None,
        nomes=", ".join(i.servico.nome for i in agendamento.itens))


@bp.route("/agendamentos/<int:agendamento_id>/remarcar", methods=["POST"])
@login_obrigatorio
def confirmar(agendamento_id):
    agendamento, saida = conferir(agendamento_id)
    if saida is not None:
        return saida
    dia = ler_dia(request.form.get("dia"), None)
    try:
        hora = datetime.strptime(request.form.get("hora", ""), "%H:%M").time()
    except ValueError:
        hora = None
    if dia is None or hora is None:
        flash("Escolha um dia e um horário válidos.")
        return redirect(url_for("remarcar.pagina", agendamento_id=agendamento.id))

    minutos = duracao_min(agendamento)
    try:
        # trava o profissional e refaz o cálculo antes de mudar o horário
        (Profissional.query.filter_by(id=agendamento.profissional_id)
         .with_for_update().all())
        livres = livres_por_duracao(agendamento.profissional, dia, minutos,
                                    ignorar_id=agendamento.id)
        if hora not in livres:
            db.session.rollback()
            flash("Esse horário não está mais disponível. Escolha outro.")
            return redirect(url_for("remarcar.pagina",
                                    agendamento_id=agendamento.id,
                                    dia=dia.isoformat()))
        agendamento.data = dia
        agendamento.hora_inicio = hora
        agendamento.hora_fim_prevista = (datetime.combine(dia, hora)
                                         + timedelta(minutes=minutos)).time()
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash("Não foi possível concluir. Tente novamente.")
        return redirect(url_for("remarcar.pagina", agendamento_id=agendamento.id))

    flash("Agendamento remarcado.")
    return voltar_agenda(agendamento)