USE barbearia;

CREATE TABLE clientes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nome VARCHAR(100) NOT NULL,
  whatsapp VARCHAR(15) NOT NULL,
  data_nascimento DATE NOT NULL,
  responsavel_nome VARCHAR(100) NULL,
  responsavel_whatsapp VARCHAR(15) NULL
) ENGINE=InnoDB;

CREATE TABLE profissionais (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nome VARCHAR(100) NOT NULL,
  email VARCHAR(120) NOT NULL UNIQUE,
  senha_hash VARCHAR(255) NOT NULL,
  perfil ENUM('profissional','administrador') NOT NULL DEFAULT 'profissional',
  ativo BOOLEAN NOT NULL DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE servicos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nome VARCHAR(80) NOT NULL UNIQUE,
  duracao_min INT NOT NULL CHECK (duracao_min > 0),
  preco DECIMAL(8,2) NOT NULL CHECK (preco >= 0),
  intervalo_min INT NOT NULL DEFAULT 0 CHECK (intervalo_min >= 0),
  ativo BOOLEAN NOT NULL DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE profissional_servico (
  profissional_id INT NOT NULL,
  servico_id INT NOT NULL,
  PRIMARY KEY (profissional_id, servico_id),
  FOREIGN KEY (profissional_id) REFERENCES profissionais(id),
  FOREIGN KEY (servico_id) REFERENCES servicos(id)
) ENGINE=InnoDB;

CREATE TABLE agendamentos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  cliente_id INT NOT NULL,
  profissional_id INT NOT NULL,
  data DATE NOT NULL,
  hora_inicio TIME NOT NULL,
  hora_fim_prevista TIME NOT NULL,
  hora_fim_real TIME NULL,
  status ENUM('agendado','concluido','falta','cancelado') NOT NULL DEFAULT 'agendado',
  FOREIGN KEY (cliente_id) REFERENCES clientes(id),
  FOREIGN KEY (profissional_id) REFERENCES profissionais(id),
  INDEX idx_agenda (profissional_id, data, hora_inicio)
) ENGINE=InnoDB;

CREATE TABLE agendamento_servicos (
  agendamento_id INT NOT NULL,
  servico_id INT NOT NULL,
  duracao_min INT NOT NULL,
  preco DECIMAL(8,2) NOT NULL,
  PRIMARY KEY (agendamento_id, servico_id),
  FOREIGN KEY (agendamento_id) REFERENCES agendamentos(id) ON DELETE CASCADE,
  FOREIGN KEY (servico_id) REFERENCES servicos(id)
) ENGINE=InnoDB;

CREATE TABLE horarios_trabalho (
  id INT AUTO_INCREMENT PRIMARY KEY,
  profissional_id INT NOT NULL,
  dia_semana TINYINT NOT NULL CHECK (dia_semana BETWEEN 0 AND 6),
  hora_inicio TIME NOT NULL,
  hora_fim TIME NOT NULL,
  FOREIGN KEY (profissional_id) REFERENCES profissionais(id)
) ENGINE=InnoDB;

CREATE TABLE bloqueios (
  id INT AUTO_INCREMENT PRIMARY KEY,
  profissional_id INT NOT NULL,
  data DATE NOT NULL,
  hora_inicio TIME NOT NULL,
  hora_fim TIME NOT NULL,
  motivo VARCHAR(100) NULL,
  FOREIGN KEY (profissional_id) REFERENCES profissionais(id)
) ENGINE=InnoDB;