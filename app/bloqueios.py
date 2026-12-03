from datetime import date, timedelta

from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)

from app import db
from app.auth import login_obrigatorio
from app.balcao import profissional_alvo
from app.disponibilidade import ler_hora, sobrepoe
from app.models import Agendamento, Bloqueio

bp = Blueprint("bloqueios", __name__)

DIAS_ADIANTE_MAX = 365


def ler_dia(texto):
    hoje = date.today()
    try:
        dia = date.fromisoformat(texto or "")
    except ValueError:
        return None
    return dia if hoje <= dia <= hoje + timedelta(days=DIAS_ADIANTE_MAX) else None


def tela(profissional, dia, valores=None):
    from app.models import Profissional
    bloqueios = (Bloqueio.query
                 .filter(Bloqueio.profissional_id == profissional.id,
                         Bloqueio.data >= date.today())
                 .order_by(Bloqueio.data, Bloqueio.hora_inicio).all())
    admin = session.get("perfil") == "administrador"
    return render_template(
        "bloqueios.html", profissional=profissional, dia=dia,
        bloqueios=bloqueios, valores=valores or {},
        profissionais=(Profissional.query.filter_by(ativo=True)
                       .order_by(Profissional.nome).all() if admin else []),
        hoje=date.today().isoformat(),
        limite=(date.today() + timedelta(days=DIAS_ADIANTE_MAX)).isoformat())


@bp.route("/bloqueios")
@login_obrigatorio
def pagina():
    profissional = profissional_alvo(request.args)
    if profissional is None:
        flash("Cadastre um profissional primeiro.")
        return redirect(url_for("agenda.agenda_do_dia"))
    return tela(profissional, ler_dia(request.args.get("dia")) or date.today())


@bp.route("/bloqueios", methods=["POST"])
@login_obrigatorio
def salvar():
    profissional = profissional_alvo(request.form)
    if profissional is None:
        return redirect(url_for("agenda.agenda_do_dia"))

    dia = ler_dia(request.form.get("data"))
    inicio = ler_hora(request.form.get("hora_inicio", ""))
    fim = ler_hora(request.form.get("hora_fim", ""))
    motivo = request.form.get("motivo", "").strip()

    erros = []
    if dia is None:
        erros.append("Informe uma data válida, de hoje em diante.")
    if inicio is None or fim is None:
        erros.append("Informe horários válidos.")
    elif fim <= inicio:
        erros.append("O horário final deve ser depois do inicial.")
    if len(motivo) > 100:
        erros.append("O motivo pode ter no máximo 100 caracteres.")

    if not erros:
        outros = Bloqueio.query.filter_by(profissional_id=profissional.id,
                                          data=dia).all()
        if any(sobrepoe(inicio, fim, b.hora_inicio, b.hora_fim) for b in outros):
            erros.append("Esse bloqueio se sobrepõe a outro da mesma data.")
        marcados = Agendamento.query.filter_by(
            profissional_id=profissional.id, data=dia, status="agendado").all()
        if any(sobrepoe(inicio, fim, a.hora_inicio, a.hora_fim_prevista)
               for a in marcados):
            erros.append("Já existe agendamento nesse horário. "
                         "Cancele ou remarque antes de bloquear.")

    if erros:
        for erro in erros:
            flash(erro)
        return tela(profissional, dia or date.today(), request.form)

    db.session.add(Bloqueio(profissional_id=profissional.id, data=dia,
                            hora_inicio=inicio, hora_fim=fim,
                            motivo=motivo or None))
    db.session.commit()
    flash("Bloqueio salvo.")
    return redirect(url_for("bloqueios.pagina", profissional=profissional.id,
                            dia=dia.isoformat()))


@bp.route("/bloqueios/<int:bloqueio_id>/remover", methods=["POST"])
@login_obrigatorio
def remover(bloqueio_id):
    bloqueio = db.get_or_404(Bloqueio, bloqueio_id)
    admin = session.get("perfil") == "administrador"
    if not admin and bloqueio.profissional_id != session["profissional_id"]:
        flash("Você não tem permissão para alterar este bloqueio.")
        return redirect(url_for("agenda.agenda_do_dia"))
    profissional_id = bloqueio.profissional_id
    db.session.delete(bloqueio)
    db.session.commit()
    flash("Bloqueio removido.")
    return redirect(url_for("bloqueios.pagina", profissional=profissional_id))