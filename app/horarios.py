from datetime import datetime, timedelta
from app.models import Agendamento, Bloqueio, HorarioTrabalho

PASSO_MIN = 30
STATUS_QUE_OCUPAM = ("agendado", "concluido")


def duracao_total(servicos):
    """RN01: soma das durações mais o intervalo de preparo de cada serviço."""
    return sum(s.duracao_min + s.intervalo_min for s in servicos)


def _intervalo(dia, inicio, fim):
    return datetime.combine(dia, inicio), datetime.combine(dia, fim)


def _ocupado_ate(agendamento):
    """RN08: atendimento concluído libera o tempo que sobrou."""
    if agendamento.status == "concluido" and agendamento.hora_fim_real:
        return min(agendamento.hora_fim_real, agendamento.hora_fim_prevista)
    return agendamento.hora_fim_prevista


def ocupacoes(profissional, dia, ignorar_id=None):
    consulta = Agendamento.query.filter(
        Agendamento.profissional_id == profissional.id,
        Agendamento.data == dia,
        Agendamento.status.in_(STATUS_QUE_OCUPAM))
    if ignorar_id is not None:
        consulta = consulta.filter(Agendamento.id != ignorar_id)
    ocupados = [_intervalo(dia, a.hora_inicio, _ocupado_ate(a))
                for a in consulta.all()]
    for b in Bloqueio.query.filter_by(profissional_id=profissional.id, data=dia).all():
        ocupados.append(_intervalo(dia, b.hora_inicio, b.hora_fim))
    return ocupados


def intervalo_livre(profissional, dia, inicio, fim, ignorar_id=None):
    """Diz se [inicio, fim] cabe num expediente sem bater em nada (RN02, RN03, RN07)."""
    expedientes = HorarioTrabalho.query.filter_by(
        profissional_id=profissional.id, dia_semana=dia.weekday()).all()
    dentro = any(_intervalo(dia, e.hora_inicio, e.hora_fim)[0] <= inicio
                 and fim <= _intervalo(dia, e.hora_inicio, e.hora_fim)[1]
                 for e in expedientes)
    if not dentro:
        return False
    return not any(inicio < oc_fim and oc_inicio < fim
                   for oc_inicio, oc_fim in ocupacoes(profissional, dia, ignorar_id))


def livres_por_duracao(profissional, dia, minutos, agora=None, ignorar_id=None):
    """Horários de início em que cabem 'minutos' seguidos (RN02, RN03, RN07)."""
    agora = agora or datetime.now()
    if minutos <= 0 or dia < agora.date():
        return []

    duracao = timedelta(minutes=minutos)
    expedientes = (HorarioTrabalho.query
                   .filter_by(profissional_id=profissional.id, dia_semana=dia.weekday())
                   .order_by(HorarioTrabalho.hora_inicio).all())
    ocupados = ocupacoes(profissional, dia, ignorar_id)

    livres = []
    for e in expedientes:
        inicio, fim = _intervalo(dia, e.hora_inicio, e.hora_fim)
        t = inicio
        while t + duracao <= fim:                       # RN02: cabe inteiro
            fim_do_atendimento = t + duracao
            if t >= agora and not any(                  # RN07 e RN03
                    t < oc_fim and oc_inicio < fim_do_atendimento
                    for oc_inicio, oc_fim in ocupados):
                livres.append(t.time())
            t += timedelta(minutes=PASSO_MIN)
    return livres


def horarios_livres(profissional, dia, servicos, agora=None):
    if not servicos:
        return []
    # RN04: o profissional precisa fazer todos os serviços, e eles precisam estar ativos
    if any(s not in profissional.servicos or not s.ativo for s in servicos):
        return []
    return livres_por_duracao(profissional, dia, duracao_total(servicos), agora)