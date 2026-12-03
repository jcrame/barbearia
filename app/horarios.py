from datetime import datetime, timedelta
from app.models import Agendamento, Bloqueio, HorarioTrabalho

PASSO_MIN = 30
STATUS_QUE_OCUPAM = ("agendado", "concluido")


def duracao_total(servicos):
    """RN01: soma das durações mais o intervalo de preparo de cada serviço."""
    return sum(s.duracao_min + s.intervalo_min for s in servicos)


def _intervalo(dia, inicio, fim):
    return datetime.combine(dia, inicio), datetime.combine(dia, fim)


def horarios_livres(profissional, dia, servicos, agora=None):
    agora = agora or datetime.now()

    # RN07: dia que já passou não tem horário
    if not servicos or dia < agora.date():
        return []

    # RN04: o profissional precisa fazer todos os serviços, e eles precisam estar ativos
    if any(s not in profissional.servicos or not s.ativo for s in servicos):
        return []

    duracao = timedelta(minutes=duracao_total(servicos))

    expedientes = (HorarioTrabalho.query
                   .filter_by(profissional_id=profissional.id, dia_semana=dia.weekday())
                   .order_by(HorarioTrabalho.hora_inicio).all())

    ocupados = []
    agendamentos = Agendamento.query.filter(
        Agendamento.profissional_id == profissional.id,
        Agendamento.data == dia,
        Agendamento.status.in_(STATUS_QUE_OCUPAM)).all()
    for a in agendamentos:
        ocupados.append(_intervalo(dia, a.hora_inicio, a.hora_fim_prevista))
    for b in Bloqueio.query.filter_by(profissional_id=profissional.id, data=dia).all():
        ocupados.append(_intervalo(dia, b.hora_inicio, b.hora_fim))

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