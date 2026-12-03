import re
from datetime import date, datetime, timedelta
from decimal import Decimal
from urllib.parse import quote

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, url_for)
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.horarios import duracao_total, horarios_livres
from app.models import (Agendamento, AgendamentoServico, Cliente,
                        Profissional, Servico)

bp = Blueprint("reserva", __name__)

DIAS_ADIANTE_MAX = 60
IDADE_RESPONSAVEL = 12
DIAS_CURTOS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho",
         "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]


def serializador():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"],
                                  salt="confirmacao")


def ler_servicos(origem):
    ids = {int(v) for v in origem.getlist("servicos") if v.isdigit()}
    if not ids:
        return []
    servicos = (Servico.query
                .filter(Servico.id.in_(ids), Servico.ativo.is_(True))
                .order_by(Servico.nome).all())
    return servicos if len(servicos) == len(ids) else []


def candidatos(servicos):
    ativos = (Profissional.query.filter_by(ativo=True)
              .order_by(Profissional.nome).all())
    return [p for p in ativos if all(s in p.servicos for s in servicos)]


def escolher(origem, servicos):
    opcao = origem.get("profissional", "")
    todos = candidatos(servicos)
    if opcao == "qualquer":
        return "qualquer", todos
    if opcao.isdigit():
        escolhido = [p for p in todos if p.id == int(opcao)]
        if escolhido:
            return opcao, escolhido
    return None, []


def livres_do_dia(profissionais, dia, servicos):
    mapa = {}
    for p in profissionais:
        for h in horarios_livres(p, dia, servicos):
            mapa.setdefault(h, p)
    return dict(sorted(mapa.items()))


def data_valida(texto, minimo, maximo):
    try:
        d = date.fromisoformat(texto)
    except (TypeError, ValueError):
        return None
    return d if minimo <= d <= maximo else None


def resumo_da(servicos):
    return {"minutos": sum(s.duracao_min for s in servicos),
            "preco": sum((s.preco for s in servicos), Decimal(0))}


def nome_do_barbeiro(opcao, profs):
    return "Qualquer profissional" if opcao == "qualquer" else profs[0].nome


def ler_pedido(origem):
    servicos = ler_servicos(origem)
    if not servicos:
        return None, "Escolha pelo menos um serviço."
    opcao, profs = escolher(origem, servicos)
    if not profs:
        return None, "Escolha um profissional que faça os serviços selecionados."
    hoje = date.today()
    dia = data_valida(origem.get("dia"), hoje, hoje + timedelta(days=DIAS_ADIANTE_MAX))
    if dia is None:
        return None, "Escolha um dia válido."
    try:
        hora = datetime.strptime(origem.get("hora", ""), "%H:%M").time()
    except ValueError:
        return None, "Escolha um horário válido."
    return {"servicos": servicos, "profs": profs, "opcao": opcao,
            "dia": dia, "hora": hora}, None


def pedido_url(pedido):
    return {"servicos": [s.id for s in pedido["servicos"]],
            "profissional": pedido["opcao"],
            "inicio": pedido["dia"].isoformat(),
            "dia": pedido["dia"].isoformat()}


def telefone(texto):
    digitos = re.sub(r"\D", "", texto or "")
    if len(digitos) in (12, 13) and digitos.startswith("55"):
        digitos = digitos[2:]
    if len(digitos) in (10, 11) and digitos[0] != "0":
        return digitos
    return None


def validar_cliente(form):
    erros = []
    nome = form.get("nome", "").strip()
    if not 2 <= len(nome) <= 100:
        erros.append("Informe seu nome (de 2 a 100 caracteres).")

    whatsapp = telefone(form.get("whatsapp"))
    if whatsapp is None:
        erros.append("Informe um WhatsApp válido, com DDD.")

    hoje = date.today()
    try:
        nascimento = date.fromisoformat(form.get("data_nascimento", ""))
    except ValueError:
        nascimento = None
    if nascimento is None or nascimento > hoje or nascimento.year < 1900:
        erros.append("Informe uma data de nascimento válida.")
        nascimento = None

    resp_nome = resp_whatsapp = None
    if nascimento is not None:
        idade = hoje.year - nascimento.year - (
            (hoje.month, hoje.day) < (nascimento.month, nascimento.day))
        if idade < IDADE_RESPONSAVEL:
            resp_nome = form.get("responsavel_nome", "").strip()
            resp_whatsapp = telefone(form.get("responsavel_whatsapp"))
            if not 2 <= len(resp_nome) <= 100:
                erros.append("Informe o nome do responsável.")
            if resp_whatsapp is None:
                erros.append("Informe um WhatsApp válido do responsável.")

    return erros, {"nome": nome, "whatsapp": whatsapp, "nascimento": nascimento,
                   "resp_nome": resp_nome, "resp_whatsapp": resp_whatsapp}


def tela_dados(pedido, valores=None):
    servicos = pedido["servicos"]
    return render_template(
        "dados.html", pedido=pedido, ids=[s.id for s in servicos],
        resumo=resumo_da(servicos), valores=valores or {},
        hoje=date.today().isoformat(),
        profissional=nome_do_barbeiro(pedido["opcao"], pedido["profs"]))


@bp.route("/")
def inicio():
    return render_template("inicio.html")


@bp.route("/agendar")
def agendar():
    marcados = {int(v) for v in request.args.getlist("servicos") if v.isdigit()}
    servicos = [s for s in Servico.query.filter_by(ativo=True).order_by(Servico.nome).all()
                if any(p.ativo for p in s.profissionais)]
    profissionais = [p for p in (Profissional.query.filter_by(ativo=True)
                                 .order_by(Profissional.nome).all()) if p.servicos]
    return render_template("agendar.html", servicos=servicos,
                           profissionais=profissionais, marcados=marcados,
                           opcao=request.args.get("profissional", "qualquer"))


@bp.route("/agendar/horarios")
def horarios():
    servicos = ler_servicos(request.args)
    if not servicos:
        flash("Escolha pelo menos um serviço.")
        return redirect(url_for("reserva.agendar"))
    opcao, profs = escolher(request.args, servicos)
    ids = [s.id for s in servicos]
    if not profs:
        flash("Nenhum profissional faz todos os serviços escolhidos. Escolha outra combinação.")
        return redirect(url_for("reserva.agendar", servicos=ids))

    hoje = date.today()
    limite = hoje + timedelta(days=DIAS_ADIANTE_MAX)
    inicio = data_valida(request.args.get("inicio"), hoje, limite) or hoje
    janela = [inicio + timedelta(days=i) for i in range(7)
              if inicio + timedelta(days=i) <= limite]
    dia = data_valida(request.args.get("dia"), hoje, limite)
    if dia not in janela:
        dia = janela[0]

    anterior = max(hoje, inicio - timedelta(days=7)) if inicio > hoje else None
    proximo = inicio + timedelta(days=7) if inicio + timedelta(days=7) <= limite else None
    return render_template(
        "horarios.html", ids=ids, opcao=opcao, inicio=inicio, dia=dia,
        dias=[{"data": d, "rotulo": DIAS_CURTOS[d.weekday()]} for d in janela],
        livres=livres_do_dia(profs, dia, servicos),
        anterior=anterior, proximo=proximo,
        mes=f"{MESES[dia.month - 1]} {dia.year}",
        servicos=servicos, resumo=resumo_da(servicos),
        profissional=nome_do_barbeiro(opcao, profs))


@bp.route("/agendar/dados", methods=["GET", "POST"])
def dados():
    origem = request.form if request.method == "POST" else request.args
    pedido, erro = ler_pedido(origem)
    if erro:
        flash(erro)
        return redirect(url_for("reserva.agendar"))

    if request.method == "GET":
        livres = livres_do_dia(pedido["profs"], pedido["dia"], pedido["servicos"])
        if pedido["hora"] not in livres:
            flash("Esse horário não está mais disponível. Escolha outro.")
            return redirect(url_for("reserva.horarios", **pedido_url(pedido)))
        return tela_dados(pedido)

    erros, cliente_dados = validar_cliente(request.form)
    if erros:
        for e in erros:
            flash(e)
        return tela_dados(pedido, valores=request.form)
    return gravar(pedido, cliente_dados)


def gravar(pedido, dados_cliente):
    servicos, profs = pedido["servicos"], pedido["profs"]
    dia, hora = pedido["dia"], pedido["hora"]
    try:
        # trava os profissionais para que duas reservas simultâneas não passem juntas
        (Profissional.query.filter(Profissional.id.in_([p.id for p in profs]))
         .with_for_update().all())
        profissional = livres_do_dia(profs, dia, servicos).get(hora)
        if profissional is None:
            db.session.rollback()
            flash("Esse horário acabou de ser ocupado. Escolha outro.")
            return redirect(url_for("reserva.horarios", **pedido_url(pedido)))

        cliente = Cliente.query.filter(
            Cliente.whatsapp == dados_cliente["whatsapp"],
            Cliente.data_nascimento == dados_cliente["nascimento"],
            db.func.lower(Cliente.nome) == dados_cliente["nome"].lower()).first()
        if cliente is None:
            cliente = Cliente(nome=dados_cliente["nome"],
                              whatsapp=dados_cliente["whatsapp"],
                              data_nascimento=dados_cliente["nascimento"])
        cliente.responsavel_nome = dados_cliente["resp_nome"]
        cliente.responsavel_whatsapp = dados_cliente["resp_whatsapp"]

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
        return tela_dados(pedido, valores=request.form)

    token = serializador().dumps(agendamento.id)
    return redirect(url_for("reserva.confirmado", token=token))


@bp.route("/agendar/confirmado/<token>")
def confirmado(token):
    try:
        agendamento_id = serializador().loads(token, max_age=3600)
    except BadSignature:
        flash("Este link expirou ou é inválido.")
        return redirect(url_for("reserva.inicio"))
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    nomes = ", ".join(i.servico.nome for i in agendamento.itens)
    total = sum((i.preco for i in agendamento.itens), Decimal(0))

    link = None
    numero = re.sub(r"\D", "", current_app.config.get("BARBEARIA_WHATSAPP", ""))
    if numero:
        texto = (f"Olá! Sou {agendamento.cliente.nome} e confirmo meu horário "
                 f"({nomes}) com {agendamento.profissional.nome} em "
                 f"{agendamento.data.strftime('%d/%m/%Y')} às "
                 f"{agendamento.hora_inicio.strftime('%H:%M')}.")
        link = f"https://wa.me/55{numero}?text={quote(texto)}"
    return render_template("confirmado.html", agendamento=agendamento,
                           nomes=nomes, total=total, link=link)