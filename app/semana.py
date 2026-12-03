from datetime import date, timedelta

from flask import Blueprint, render_template, request, session

from app import db
from app.auth import login_obrigatorio
from app.models import Agendamento, Profissional

bp = Blueprint("semana", __name__)

DIAS_CURTOS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def ler_dia(texto):
    try:
        dia = date.fromisoformat(texto or "")
    except ValueError:
        return date.today()
    return dia if abs((dia - date.today()).days) <= 400 else date.today()


@bp.route("/semana")
@login_obrigatorio
def pagina():
    admin = session.get("perfil") == "administrador"
    dia = ler_dia(request.args.get("dia"))
    segunda = dia - timedelta(days=dia.weekday())
    dias = [segunda + timedelta(days=i) for i in range(7)]

    todos = []
    escolhido = request.args.get("profissional", "todos")
    if admin:
        todos = (Profissional.query.filter_by(ativo=True)
                 .order_by(Profissional.nome).all())
        profs = todos
        if escolhido.isdigit():
            profs = [p for p in todos if p.id == int(escolhido)] or todos
    else:
        profs = [db.session.get(Profissional, session["profissional_id"])]
        escolhido = str(profs[0].id)

    agendamentos = (Agendamento.query
                    .filter(Agendamento.profissional_id.in_([p.id for p in profs]),
                            Agendamento.data >= dias[0],
                            Agendamento.data <= dias[-1],
                            Agendamento.status.in_(("agendado", "concluido", "falta")))
                    .order_by(Agendamento.data, Agendamento.hora_inicio).all())
    grade = {p.id: {d: [] for d in dias} for p in profs}
    for a in agendamentos:
        grade[a.profissional_id][a.data].append(a)

    return render_template(
        "semana.html", dias=dias, rotulos=DIAS_CURTOS, profs=profs, grade=grade,
        todos=todos, escolhido=escolhido, hoje=date.today(), admin=admin,
        anterior=segunda - timedelta(days=7), proxima=segunda + timedelta(days=7),
        dia=dia)