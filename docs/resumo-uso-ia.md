# Resumo do uso de IA – Corte Fino

Aluno: Juan Guzman · Projeto: Corte Fino (Flask + MariaDB)

Este resumo reúne, por etapa, como a IA (Claude) foi usada. A coluna "Decisão do aluno" está marcada onde o aluno deve confirmar ou completar com as próprias palavras, conforme o `registro-ia.md`.

## Como a IA foi usada, em geral
- Atuou como guia passo a passo: explicou cada código antes de eu rodar.
- Eu criei os arquivos, rodei os testes e relatei os erros. A IA ajudou a achar a causa.
- Nenhuma senha ou segredo foi enviado ao GitHub de propósito. Quando isso aconteceu por engano, o repositório foi recriado e a senha trocada.

## Registro por etapa

| Etapa | O que pedi à IA | O que a IA sugeriu | Decisão do aluno | Teste |
|---|---|---|---|---|
| Planejamento (Miro) | Requisitos, regras, fluxos, telas e banco | Lista RF01–RF12, RN01–RN12, jornadas, fluxogramas, telas T01–T08, 8 tabelas, escopo | O tema, o aviso de adiantamento por mensagem pronta, o limite de 12 anos e o cancelamento pelo profissional | Conferência com o professor (aprovado) |
| Ambiente | Passos para instalar e criar o repositório | Python 3.13 (compatível com AlwaysData), venv, Git, .gitignore, .env | Usar 3.13 em vez de 3.15 | `py -3.13 --version`, `git status` |
| Banco | Criar o schema | 8 tabelas e uma restrição de teste | Manter as 8 tabelas | INSERT inválido foi recusado |
| Segurança do .env | Evitar vazamento de senha | .env fora do Git, .env.example só com exemplos | Trocar a senha do root e usar usuário limitado  | `git ls-files` sem o .env |
| Login | Autenticação | Hash scrypt, sessão com cookie seguro, decoradores de acesso | Incluir CSRF em todos os formulários | 5 testes: sem login, senha errada, e-mail inexistente, login certo, sair |
| Serviços | CRUD de serviços | Rotas, validações, inativar em vez de apagar | Validações extras e proteção para profissional comum  | Cadastrar, editar, inativar e 4 dados inválidos |
| Profissionais e expediente | Cadastros | Vínculo profissional–serviço, horários de trabalho | | Cadastro e vínculo testados |
| Horários livres | Cálculo de disponibilidade | Soma de duração, passo de 30 min, regra de sobreposição | | Comando de teste `horarios-livres` |
| Reserva do cliente | Fluxo em 3 passos | Transação com bloqueio de linha (`with_for_update`) e READ COMMITTED contra reserva dupla | Responsável obrigatório para menor de 12 | Testes de reserva confirmados |
| Agenda do dia | Concluir, faltar, cancelar | Gravar o fim real do atendimento | | Testes da agenda confirmados |
| Adiantamento | Avisar próximo cliente | Mensagem de WhatsApp pronta, ganho mínimo de 5 min | Aviso por mensagem pronta, sem envio automático | Confirmado |
| Remarcar, balcão, bloqueios, semana | Funções restantes | Regra de 2 h de antecedência, bloqueios, visão semanal | | Todos confirmados |
| Documentação | README e mapa do código | Textos explicativos | Revisar e ajustar | Conferido |

## Erros em que a IA ajudou
- Python 3.15 incompatível com o AlwaysData: instalado o 3.13.
- Credenciais reais no GitHub: senha trocada e repositório recriado limpo.
- `IndentationError` por colar trechos parciais: substituir o arquivo inteiro.
- "CSRF token missing": faltava o campo oculto nos formulários de serviços.
- `TemplateNotFound`: faltava criar o arquivo `horarios.html`.
- "Nenhum horário livre": o profissional não tinha serviços vinculados (RN04).

## O que eu entendi e consigo explicar
1. Por que o hash não é reversível?
O hash transforma uma senha em um código que não pode ser convertido novamente na senha original e serve  como de seguraça das senhas dos usuarios mesmo alguem entrar no banco de dados.
2. Por que validar no servidor e não só no navegador?
Porque as validações do navegador podem ser burladas ou desativadas e no servidor tem mair segurança e impede dados errados no banco de dados.
3. Por que recalcular o horário dentro da transação?
Para garantir que o horário ainda esteja disponível no momento de confirmar a reserva. Isso evita que dois clientes reservem o mesmo horário ao mesmo tempo.
4. Por que guardar o fim real do atendimento?
Para saber exatamente quando o serviço terminou. Assim, o sistema consegue identificar se o barbeiro terminou antes do previsto e oferecer ao próximo cliente a possibilidade de adiantar seu horário.

## Limites do uso de IA
A IA pode errar. Todo código foi executado e testado por mim, e os erros acima mostram que o resultado foi verificado, não copiado às cegas.
