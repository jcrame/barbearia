# Corte Fino – Sistema de agendamento para barbearias

**Aluno:** (Juan Guzman)

## Objetivo
Sistema web de reservas que calcula os horários livres de cada barbeiro pela
duração dos serviços e permite avisar o próximo cliente quando o barbeiro
termina antes, para aproveitar melhor o tempo.

## Tecnologias
Python (Flask), MariaDB/MySQL, HTML, CSS e JavaScript.

## Principais funcionalidades
- Reserva online pelo cliente, com horários livres calculados pela duração dos serviços
- Reserva no balcão pelo profissional
- Cadastro de serviços, profissionais, horários de trabalho e bloqueios
- Agenda do dia e visão da semana, com concluir, falta, cancelar e remarcar
- Aviso de adiantamento: mensagem pronta para o WhatsApp do próximo cliente
- Login com perfis de profissional e administrador

## Como rodar
1. Criar o ambiente: `py -3.13 -m venv venv` e ativar com `venv\Scripts\activate`
2. Instalar: `pip install -r requirements.txt`
3. Criar o banco com `banco/schema.sql`
4. Copiar `.env.example` para `.env` e preencher
5. Criar o administrador: `flask --app run criar-admin`
6. Rodar: `python run.py`

## Documentação
Mapa do código, registro de uso da IA e planejamento na pasta `docs`.

