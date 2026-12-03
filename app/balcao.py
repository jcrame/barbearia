from datetime import date, datetime, timedelta

from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.auth import login_obrigatorio
from app.horarios import duracao_total, horarios_livres
from app.models import (Agendamento, AgendamentoServico, Cliente,
                        Profissional)
from app.reserva import DIAS_ADIANTE_MAX, data_valida, validar_cliente

bp = Blueprint("balcao", __name__)


def profissional_alvo(origem):
    """Profissional comum só agenda para si. O administrador escolhe."""
    if session.get("perfil") == "administrador":
        escolhido = origem.get("profissional", "")
        if escolhido.isdigit():
            p = db.session.get(Profissional, int(escolhido))
            if p is not None and p.ativo:
                return p
        return (Profissional.query.filter_by(ativo=True)
                .order_by(Profissional.nome).first())
    return db.session.get(Profissional, session["profissional_id"])


def disponiveis(profissional):
    return sorted((s for s in profissional.servicos if s.ativo),
                  key=lambda s: s.nome)


def servicos_marcados(origem, profissional):
    ids = {int(v) for v in origem.getlist("servicos") if v.isdigit()}
    escolhidos = [s for s in disponiveis(profissional) if s.id in ids]
    return escolhidos if len(escolhidos) == len(ids) else []


def tela(profissional, dia, servicos, valores=None):
    livres = horarios_livres(profissional, dia, servicos) if servicos else []
    hoje = date.today()
    return render_template(
        "balcao.html", profissional=profissional,
        profissionais=(Profissional.query.filter_by(ativo=True)
                       .order_by(Profissional.nome).all()
                       if session.get("perfil") == "administrador" else []),
        disponiveis=disponiveis(profissional), servicos=servicos,
        marcados={s.id for s in servicos}, dia=dia, livres=livres,
        hoje=hoje.isoformat(),
        limite=(hoje + timedelta(days=DIAS_ADIANTE_MAX)).isoformat(),
        valores=valores or {})


@bp.route("/balcao")
@login_obrigatorio
def pagina():
    profissional = profissional_alvo(request.args)
    if profissional is None:
        flash("Cadastre um profissional primeiro.")
        return redirect(url_for("agenda.agenda_do_dia"))
    hoje = date.today()
    dia = data_valida(request.args.get("dia"), hoje,
                      hoje + timedelta(days=DIAS_ADIANTE_MAX)) or hoje
    return tela(profissional, dia, servicos_marcados(request.args, profissional))


@bp.route("/balcao", methods=["POST"])
@login_obrigatorio
def salvar():
    profissional = profissional_alvo(request.form)
    if profissional is None:
        return redirect(url_for("agenda.agenda_do_dia"))
    hoje = date.today()
    dia = data_valida(request.form.get("dia"), hoje,
                      hoje + timedelta(days=DIAS_ADIANTE_MAX))
    servicos = servicos_marcados(request.form, profissional)
    if dia is None or not servicos:
        flash("Escolha os serviços e um dia válido.")
        return redirect(url_for("balcao.pagina", profissional=profissional.id))

    try:
        hora = datetime.strptime(request.form.get("hora", ""), "%H:%M").time()
    except ValueError:
        flash("Escolha um horário.")
        return tela(profissional, dia, servicos, request.form)

    erros, d = validar_cliente(request.form)
    if erros:
        for erro in erros:
            flash(erro)
        return tela(profissional, dia, servicos, request.form)

    try:
        # trava o profissional e refaz o cálculo antes de gravar
        (Profissional.query.filter_by(id=profissional.id)
         .with_for_update().all())
        if hora not in horarios_livres(profissional, dia, servicos):
            db.session.rollback()
            flash("Esse horário não está mais disponível. Escolha outro.")
            return tela(profissional, dia, servicos, request.form)

        cliente = Cliente.query.filter(
            Cliente.whatsapp == d["whatsapp"],
            Cliente.data_nascimento == d["nascimento"],
            db.func.lower(Cliente.nome) == d["nome"].lower()).first()
        if cliente is None:
            cliente = Cliente(nome=d["nome"], whatsapp=d["whatsapp"],
                              data_nascimento=d["nascimento"])
        cliente.responsavel_nome = d["resp_nome"]
        cliente.responsavel_whatsapp = d["resp_whatsapp"]

        fim = (datetime.combine(dia, hora)
               + timedelta(minutes=duracao_total(servicos))).time()
        agendamento = Agendamento(cliente=cliente, profissional=profissional,
                                  data=dia, hora_inicio=hora,
                                  hora_fim_prevista=fim)
        agendamento.itens = [
            AgendamentoServico(servico_id=s.id, duracao_min=s.duracao_min,
                               preco=s.preco) for s in servicos]
        db.session.add(agendamento)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash("Não foi possível concluir. Tente novamente.")
        return tela(profissional, dia, servicos, request.form)

    flash("Agendamento salvo.")
    return redirect(url_for("agenda.agenda_do_dia", dia=dia.isoformat(),
                            profissional=profissional.id))