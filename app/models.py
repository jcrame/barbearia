from werkzeug.security import generate_password_hash, check_password_hash
from app import db

profissional_servico = db.Table(
    "profissional_servico",
    db.Column("profissional_id", db.Integer,
              db.ForeignKey("profissionais.id"), primary_key=True),
    db.Column("servico_id", db.Integer,
              db.ForeignKey("servicos.id"), primary_key=True),
)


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
    servicos = db.relationship("Servico", secondary=profissional_servico,
                               backref="profissionais")

    def definir_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def conferir_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)


class Servico(db.Model):
    __tablename__ = "servicos"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(80), nullable=False, unique=True)
    duracao_min = db.Column(db.Integer, nullable=False)
    preco = db.Column(db.Numeric(8, 2), nullable=False)
    intervalo_min = db.Column(db.Integer, nullable=False, default=0)
    ativo = db.Column(db.Boolean, nullable=False, default=True)


class HorarioTrabalho(db.Model):
    __tablename__ = "horarios_trabalho"

    id = db.Column(db.Integer, primary_key=True)
    profissional_id = db.Column(db.Integer, db.ForeignKey("profissionais.id"),
                                nullable=False)
    dia_semana = db.Column(db.SmallInteger, nullable=False)
    hora_inicio = db.Column(db.Time, nullable=False)
    hora_fim = db.Column(db.Time, nullable=False)


class Bloqueio(db.Model):
    __tablename__ = "bloqueios"

    id = db.Column(db.Integer, primary_key=True)
    profissional_id = db.Column(db.Integer, db.ForeignKey("profissionais.id"),
                                nullable=False)
    data = db.Column(db.Date, nullable=False)
    hora_inicio = db.Column(db.Time, nullable=False)
    hora_fim = db.Column(db.Time, nullable=False)
    motivo = db.Column(db.String(100), nullable=True)


class Cliente(db.Model):
    __tablename__ = "clientes"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    whatsapp = db.Column(db.String(15), nullable=False)
    data_nascimento = db.Column(db.Date, nullable=False)
    responsavel_nome = db.Column(db.String(100), nullable=True)
    responsavel_whatsapp = db.Column(db.String(15), nullable=True)


class Agendamento(db.Model):
    __tablename__ = "agendamentos"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id"), nullable=False)
    profissional_id = db.Column(db.Integer, db.ForeignKey("profissionais.id"),
                                nullable=False)
    data = db.Column(db.Date, nullable=False)
    hora_inicio = db.Column(db.Time, nullable=False)
    hora_fim_prevista = db.Column(db.Time, nullable=False)
    hora_fim_real = db.Column(db.Time, nullable=True)
    status = db.Column(
        db.Enum("agendado", "concluido", "falta", "cancelado"),
        nullable=False,
        default="agendado",
    )
    cliente = db.relationship("Cliente")
    profissional = db.relationship("Profissional")
    itens = db.relationship("AgendamentoServico", cascade="all, delete-orphan")


class AgendamentoServico(db.Model):
    __tablename__ = "agendamento_servicos"

    agendamento_id = db.Column(db.Integer, db.ForeignKey("agendamentos.id"),
                               primary_key=True)
    servico_id = db.Column(db.Integer, db.ForeignKey("servicos.id"),
                           primary_key=True)
    duracao_min = db.Column(db.Integer, nullable=False)
    preco = db.Column(db.Numeric(8, 2), nullable=False)
    servico = db.relationship("Servico")