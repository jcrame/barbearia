from datetime import date
import click
from app import db
from app.horarios import horarios_livres, duracao_total
from app.models import Profissional, Servico


def registrar_comandos(app):
    @app.cli.command("criar-admin")
    def criar_admin():
        """Cadastra o primeiro administrador."""
        nome = click.prompt("Nome")
        email = click.prompt("E-mail").strip().lower()
        senha = click.prompt("Senha", hide_input=True, confirmation_prompt=True)

        if len(senha) < 8:
            click.echo("A senha precisa ter pelo menos 8 caracteres.")
            return
        if Profissional.query.filter_by(email=email).first():
            click.echo("Já existe um profissional com esse e-mail.")
            return

        admin = Profissional(nome=nome, email=email, perfil="administrador")
        admin.definir_senha(senha)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrador {nome} criado.")

    @app.cli.command("horarios-livres")
    def horarios_livres_cmd():
        """Mostra os horários livres de um profissional num dia."""
        profissional_id = click.prompt("ID do profissional", type=int)
        texto_data = click.prompt("Data (AAAA-MM-DD)")
        texto_ids = click.prompt("IDs dos serviços, separados por vírgula")
        try:
            dia = date.fromisoformat(texto_data)
            ids = {int(i) for i in texto_ids.split(",")}
        except ValueError:
            click.echo("Data ou IDs inválidos.")
            return

        profissional = db.session.get(Profissional, profissional_id)
        servicos = Servico.query.filter(Servico.id.in_(ids)).all()
        if profissional is None or len(servicos) != len(ids):
            click.echo("Profissional ou serviço não encontrado.")
            return

        click.echo(f"Duração total: {duracao_total(servicos)} min")
        livres = horarios_livres(profissional, dia, servicos)
        if livres:
            click.echo(", ".join(h.strftime("%H:%M") for h in livres))
        else:
            click.echo("Nenhum horário livre.")