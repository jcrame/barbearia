import click
from app import db
from app.models import Profissional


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