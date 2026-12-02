from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class Profissional(db.Model):
    __tablename__ = "profissionais"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    senha_hash = db.Column(db.String(255), nullable=False)
    perfil = db.Column(
        db.Enum("profissional", "administrador"),
        nullable=False,
        default="profissional",
    )
    ativo = db.Column(db.Boolean, nullable=False, default=True)

    def definir_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def conferir_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)