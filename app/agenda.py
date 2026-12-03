from datetime import date, datetime, timedelta

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from app import db
from app.adiantamento import proposta
from app.auth import login_obrigatorio
from app.models import Agendamento, Bloqueio, Profissional

bp = Blueprint("agenda", __name__)

TOLERANCIA_FALTA_MIN = 15
ANTECEDENCIA_CANCELAR_HORAS = 2
ROTULOS = {"agendado": "Agendado", "concluido": "Concluído",
           "falta": "Falta", "cancelado": "Cancelado"}
RECUSAS = {
    "concluir": "Só é possível concluir um atendimento do dia, depois do horário de início.",
    "falta": "A falta só pode ser registrada 15 minutos depois do início.",
    "cancelar": "O prazo para alterar já passou.",
}


def ler_dia(texto):
    try:
        dia = date.fromisoformat(texto or "")
    except ValueError:
        return date.today()
    if abs((dia - date.today()).days) > 400:
        return date.today()
    return dia


def profissional_da_tela():
    logado = db.session.get(Profissional, session["profissional_id"])
    if session.get("perfil") == "administrador":
        escolhido = request.args.get("profissional", "")
        if escolhido.isdigit():
            outro = db.session.get(Profissional, int(escolhido))
            if outro is not None:
                return outro
    return logado


def acoes_permitidas(agendamento, agora):
    nenhuma = {"concluir": False, "falta": False, "cancelar": False,
               "adiantar": False, "remarcar": False}
    if agendamento.status == "concluido":
        return {**nenhuma, "adiantar": proposta(agendamento) is not None}
    if agendamento.status != "agendado":
        return nenhuma
    inicio = datetime.combine(agendamento.data, agendamento.hora_inicio)
    com_antecedencia = inicio - agora >= timedelta(hours=ANTECEDENCIA_CANCELAR_HORAS)
    return {
        **nenhuma,
        "concluir": agendamento.data == agora.date() and agora >= inicio,
        "falta": agora >= inicio + timedelta(minutes=TOLERANCIA_FALTA_MIN),
        "cancelar": com_antecedencia,
        "remarcar": com_antecedencia,
    }


@bp.route("/agenda")
@login_obrigatorio
def agenda_do_dia():
    profissional = profissional_da_tela()
    dia = ler_dia(request.args.get("dia"))
    agora = datetime.now()
    agendamentos = (Agendamento.query
                    .filter_by(profissional_id=profissional.id, data=dia)
                    .order_by(Agendamento.hora_inicio).all())
    linhas = [{"a": a, "acoes": acoes_permitidas(a, agora)} for a in agendamentos]
    resumo = {
        "atendimentos": sum(1 for a in agendamentos
                            if a.status in ("agendado", "concluido")),
        "concluidos": sum(1 for a in agendamentos if a.status == "concluido"),
        "faltas": sum(1 for a in agendamentos if a.status == "falta"),
        "cancelados": sum(1 for a in agendamentos if a.status == "cancelado"),
    }
    bloqueios = (Bloqueio.query
                 .filter_by(profissional_id=profissional.id, data=dia)
                 .order_by(Bloqueio.hora_inicio).all())
    admin = session.get("perfil") == "administrador"
    profissionais = (Profissional.query.filter_by(ativo=True)
                     .order_by(Profissional.nome).all() if admin else [])
    return render_template(
        "agenda.html", nome=session["nome"], perfil=session["perfil"],
        profissional=profissional, profissionais=profissionais, dia=dia,
        ontem=dia - timedelta(days=1), amanha=dia + timedelta(days=1),
        hoje=date.today(), linhas=linhas, rotulos=ROTULOS,
        resumo=resumo, bloqueios=bloqueios)


@bp.route("/agendamentos/<int:agendamento_id>/<acao>", methods=["POST"])
@login_obrigatorio
def mudar_status(agendamento_id, acao):
    if acao not in ("concluir", "falta", "cancelar"):
        abort(404)
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    admin = session.get("perfil") == "administrador"
    if not admin and agendamento.profissional_id != session["profissional_id"]:
        flash("Você não tem permissão para alterar este agendamento.")
        return redirect(url_for("agenda.agenda_do_dia"))

    voltar = redirect(url_for("agenda.agenda_do_dia",
                              dia=agendamento.data.isoformat(),
                              profissional=agendamento.profissional_id))
    if agendamento.status != "agendado":
        flash("Este agendamento já foi finalizado.")
        return voltar

    agora = datetime.now()
    if not acoes_permitidas(agendamento, agora)[acao]:
        flash(RECUSAS[acao])
        return voltar

    if acao == "concluir":
        agendamento.status = "concluido"
        agendamento.hora_fim_real = agora.time().replace(microsecond=0)
        db.session.commit()
        if proposta(agendamento) is not None:
            flash("Atendimento concluído. Dá para adiantar o próximo cliente.")
            return redirect(url_for("adiantamento.pagina",
                                    agendamento_id=agendamento.id))
        flash("Atendimento concluído.")
        return voltar

    if acao == "falta":
        agendamento.status = "falta"
        flash("Falta registrada.")
    else:
        agendamento.status = "cancelado"
        flash("Agendamento cancelado.")
    db.session.commit()
    return voltar