from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import db
from app.auth import login_obrigatorio, somente_admin
from app.models import Profissional, HorarioTrabalho, Bloqueio

bp = Blueprint("disponibilidade", __name__)

DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]


def ler_hora(texto):
    try:
        return datetime.strptime(texto, "%H:%M").time()
    except ValueError:
        return None


def sobrepoe(inicio1, fim1, inicio2, fim2):
    return inicio1 < fim2 and inicio2 < fim1


def voltar(profissional_id):
    return redirect(url_for("disponibilidade.pagina", profissional_id=profissional_id))


@bp.route("/profissionais/<int:profissional_id>/disponibilidade")
@login_obrigatorio
@somente_admin
def pagina(profissional_id):
    profissional = db.get_or_404(Profissional, profissional_id)
    horarios = (HorarioTrabalho.query.filter_by(profissional_id=profissional.id)
                .order_by(HorarioTrabalho.dia_semana, HorarioTrabalho.hora_inicio).all())
    bloqueios = (Bloqueio.query.filter(Bloqueio.profissional_id == profissional.id,
                                       Bloqueio.data >= date.today())
                 .order_by(Bloqueio.data, Bloqueio.hora_inicio).all())
    return render_template("disponibilidade.html", profissional=profissional,
                           horarios=horarios, bloqueios=bloqueios, dias=DIAS)


@bp.route("/profissionais/<int:profissional_id>/horarios", methods=["POST"])
@login_obrigatorio
@somente_admin
def adicionar_horario(profissional_id):
    profissional = db.get_or_404(Profissional, profissional_id)
    dia = request.form.get("dia_semana", "")
    inicio = ler_hora(request.form.get("hora_inicio", ""))
    fim = ler_hora(request.form.get("hora_fim", ""))

    erros = []
    if not dia.isdigit() or int(dia) not in range(7):
        erros.append("Escolha um dia da semana válido.")
    if inicio is None or fim is None:
        erros.append("Informe horários válidos.")
    elif fim <= inicio:
        erros.append("O horário final deve ser depois do inicial.")

    if not erros:
        existentes = HorarioTrabalho.query.filter_by(
            profissional_id=profissional.id, dia_semana=int(dia)).all()
        if any(sobrepoe(inicio, fim, h.hora_inicio, h.hora_fim) for h in existentes):
            erros.append("Esse horário se sobrepõe a outro do mesmo dia.")

    if erros:
        for erro in erros:
            flash(erro)
    else:
        db.session.add(HorarioTrabalho(profissional_id=profissional.id,
                                       dia_semana=int(dia),
                                       hora_inicio=inicio, hora_fim=fim))
        db.session.commit()
        flash("Horário de trabalho salvo.")
    return voltar(profissional.id)


@bp.route("/horarios/<int:horario_id>/remover", methods=["POST"])
@login_obrigatorio
@somente_admin
def remover_horario(horario_id):
    horario = db.get_or_404(HorarioTrabalho, horario_id)
    profissional_id = horario.profissional_id
    db.session.delete(horario)
    db.session.commit()
    flash("Horário de trabalho removido.")
    return voltar(profissional_id)


@bp.route("/profissionais/<int:profissional_id>/bloqueios", methods=["POST"])
@login_obrigatorio
@somente_admin
def adicionar_bloqueio(profissional_id):
    profissional = db.get_or_404(Profissional, profissional_id)
    try:
        dia = date.fromisoformat(request.form.get("data", ""))
    except ValueError:
        dia = None
    inicio = ler_hora(request.form.get("hora_inicio", ""))
    fim = ler_hora(request.form.get("hora_fim", ""))
    motivo = request.form.get("motivo", "").strip()

    erros = []
    if dia is None:
        erros.append("Informe uma data válida.")
    elif dia < date.today():
        erros.append("A data do bloqueio não pode ser no passado.")
    if inicio is None or fim is None:
        erros.append("Informe horários válidos.")
    elif fim <= inicio:
        erros.append("O horário final deve ser depois do inicial.")
    if len(motivo) > 100:
        erros.append("O motivo pode ter no máximo 100 caracteres.")

    if not erros:
        existentes = Bloqueio.query.filter_by(
            profissional_id=profissional.id, data=dia).all()
        if any(sobrepoe(inicio, fim, b.hora_inicio, b.hora_fim) for b in existentes):
            erros.append("Esse bloqueio se sobrepõe a outro da mesma data.")

    if erros:
        for erro in erros:
            flash(erro)
    else:
        db.session.add(Bloqueio(profissional_id=profissional.id, data=dia,
                                hora_inicio=inicio, hora_fim=fim,
                                motivo=motivo or None))
        db.session.commit()
        flash("Bloqueio salvo.")
    return voltar(profissional.id)


@bp.route("/bloqueios/<int:bloqueio_id>/remover", methods=["POST"])
@login_obrigatorio
@somente_admin
def remover_bloqueio(bloqueio_id):
    bloqueio = db.get_or_404(Bloqueio, bloqueio_id)
    profissional_id = bloqueio.profissional_id
    db.session.delete(bloqueio)
    db.session.commit()
    flash("Bloqueio removido.")
    return voltar(profissional_id)