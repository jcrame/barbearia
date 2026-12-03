# Mapa do código

Cada regra do planejamento, onde está implementada e como mostrar na homologação.

## Regras de negócio

| Regra | O que faz | Onde está |
|---|---|---|
| RN01 | Duração total é a soma das durações mais o intervalo de cada serviço | `app/horarios.py`, função `duracao_total` |
| RN02 | Só oferece horário em que o atendimento cabe inteiro no expediente | `app/horarios.py`, `livres_por_duracao` (laço `while`) e `intervalo_livre` |
| RN03 | Dois agendamentos do mesmo profissional não se sobrepõem | `app/horarios.py`, `ocupacoes` e a condição de sobreposição. O cálculo é refeito dentro de uma transação com trava em `reserva.py` (`gravar`), `balcao.py` (`salvar`), `remarcar.py` (`confirmar`) e `adiantamento.py` (`aceitar`) |
| RN04 | O profissional só atende serviços vinculados a ele | `app/horarios.py`, `horarios_livres`. Também em `reserva.py` (`candidatos`) e `balcao.py` (`servicos_marcados`). Tabela `profissional_servico` |
| RN05 | Menor de 12 anos exige responsável | `app/reserva.py`, `validar_cliente` (constante `IDADE_RESPONSAVEL`) |
| RN06 | Cancelar e remarcar exigem 2 horas de antecedência | `app/agenda.py`, `acoes_permitidas` (constante `ANTECEDENCIA_CANCELAR_HORAS`). Conferido de novo em `remarcar.py` (`conferir`) |
| RN07 | Horários passados, pausas, folgas e bloqueios não podem ser reservados | `app/horarios.py`: `livres_por_duracao` (dia passado, horário antes de agora), `ocupacoes` (bloqueios). A pausa é o espaço entre dois expedientes |
| RN08 | Ao concluir, registra o horário real de término | `app/agenda.py`, `mudar_status` (campo `hora_fim_real`). O tempo que sobrou é liberado em `horarios.py`, `_ocupado_ate` |
| RN09 | Adiantamento só para o próximo cliente do mesmo profissional e dia, se o novo horário couber | `app/adiantamento.py`, função `proposta` |
| RN10 | Se o cliente aceita, o horário muda. Se recusa ou não responde, o original fica | `app/adiantamento.py`, `aceitar`. A recusa é o botão que volta à agenda sem alterar nada |
| RN11 | Falta só 15 minutos depois do início | `app/agenda.py`, `acoes_permitidas` (constante `TOLERANCIA_FALTA_MIN`) |
| RN12 | Serviço inativo some das novas reservas e continua no histórico | `app/servicos.py`, `alternar` (inativa em vez de apagar). `reserva.py` e `balcao.py` filtram só serviços ativos |

## Requisitos funcionais

| Requisito | Onde está |
|---|---|
| RF01 Cadastrar serviços | `app/servicos.py` e `templates/servicos.html` |
| RF02 Cadastrar profissionais e vínculo com serviços | `app/profissionais.py` e `templates/profissionais.html` |
| RF03 Horário de trabalho e bloqueios | `app/disponibilidade.py` (administrador) e `app/bloqueios.py` (profissional) |
| RF04 Cadastrar clientes | Criado junto com a reserva em `reserva.py` (`gravar`) e `balcao.py` (`salvar`) |
| RF05 Horários livres | `app/horarios.py` |
| RF06 Registrar agendamento | `app/reserva.py` (cliente) e `app/balcao.py` (balcão) |
| RF07 Cancelar e remarcar | `app/agenda.py` (cancelar) e `app/remarcar.py` |
| RF08 Agenda do dia e visão geral | `app/agenda.py` (dia) e `app/semana.py` (semana) |
| RF09 Concluir atendimento | `app/agenda.py`, `mudar_status` |
| RF10 Mensagem de adiantamento | `app/adiantamento.py` (link `wa.me` com mensagem pronta) |
| RF11 Falta e histórico | Falta em `app/agenda.py`. O histórico existe no banco, sem tela própria nesta versão |
| RF12 Login | `app/auth.py` |

## Banco de dados

| Tabela | Classe em `app/models.py` | Esquema |
|---|---|---|
| clientes | `Cliente` | `banco/schema.sql` |
| profissionais | `Profissional` | idem |
| servicos | `Servico` | idem |
| profissional_servico | `profissional_servico` (tabela de ligação) | idem |
| agendamentos | `Agendamento` | idem |
| agendamento_servicos | `AgendamentoServico` | idem |
| horarios_trabalho | `HorarioTrabalho` | idem |
| bloqueios | `Bloqueio` | idem |

## Segurança e validações

| Assunto | Onde está |
|---|---|
| Senha em hash | `app/models.py` (`definir_senha`, `conferir_senha`) |
| Segredos fora do código | `config.py` lê o `.env` com `os.getenv` |
| Login exigido | `app/auth.py`, decorador `login_obrigatorio` (confere o profissional no banco a cada página) |
| Só administrador | `app/auth.py`, decorador `somente_admin` |
| CSRF | `app/__init__.py` (`CSRFProtect`) e o campo `csrf_token` em cada formulário POST |
| Validação de cliente | `app/reserva.py`, `validar_cliente` |
| Validação de serviço | `app/servicos.py`, `validar` |
| Validação de profissional | `app/profissionais.py`, `validar` |
| Validação no banco | `CHECK`, `UNIQUE`, chaves estrangeiras em `banco/schema.sql` |
| Link de confirmação assinado | `app/reserva.py`, `serializador` |

## O que o sistema NÃO faz nesta versão

- Envio automático de WhatsApp (o sistema gera a mensagem pronta e o profissional envia).
- Cancelamento e remarcação feitos pelo próprio cliente (o pedido vem pelo WhatsApp).
- Histórico de atendimentos do cliente em tela própria.
- Limite de tentativas de login e recuperação de senha.
- Pagamento online e sincronização com Google Agenda.
- Aplicativo instalável de celular (o sistema é um site).