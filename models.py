from datetime import datetime
from app import db

# ─── CLIENTES ────────────────────────────────────────────────────────────────

class Cliente(db.Model):
    __tablename__ = 'clientes'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200))
    telefone = db.Column(db.String(50))
    nif = db.Column(db.String(20))
    notas = db.Column(db.Text)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    projetos = db.relationship('Projeto', backref='cliente', lazy=True)

    def __repr__(self):
        return f'<Cliente {self.nome}>'


# ─── PROJETOS ────────────────────────────────────────────────────────────────

class Projeto(db.Model):
    __tablename__ = 'projetos'
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(300), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # cliente | pessoal
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id'), nullable=True)
    marca = db.Column(db.String(100))  # Noetic Ink | Pisco | Designeo | Outro
    estado = db.Column(db.String(30), default='ideia')
    # ideia | orcamento | aprovado | producao | concluido | arquivo
    descricao = db.Column(db.Text)
    notas = db.Column(db.Text)
    data_inicio = db.Column(db.Date)
    data_prazo = db.Column(db.Date)
    data_conclusao = db.Column(db.Date)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)
    atualizado_em = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tarefas = db.relationship('Tarefa', backref='projeto', lazy=True, cascade='all, delete-orphan')
    orcamentos = db.relationship('Orcamento', backref='projeto', lazy=True, cascade='all, delete-orphan')
    recebimentos = db.relationship('Recebimento', backref='projeto', lazy=True, cascade='all, delete-orphan')
    despesas = db.relationship('Despesa', backref='projeto', lazy=True, cascade='all, delete-orphan')
    vendas = db.relationship('VendaPessoal', backref='projeto', lazy=True, cascade='all, delete-orphan')
    quadro_historico = db.relationship('QuadroHistorico', backref='projeto', lazy=True)

    ESTADOS = {
        'ideia':      ('Ideia',       '#6b7280'),
        'orcamento':  ('Orçamento',   '#f59e0b'),
        'aprovado':   ('Aprovado',    '#3b82f6'),
        'producao':   ('Produção',    '#8b5cf6'),
        'concluido':  ('Concluído',   '#10b981'),
        'arquivo':    ('Arquivo',     '#374151'),
    }

    MARCAS = ['Noetic Ink', 'Pisco', 'Designeo', 'Outro']

    @property
    def estado_label(self):
        return self.ESTADOS.get(self.estado, ('—', '#000'))[0]

    @property
    def estado_cor(self):
        return self.ESTADOS.get(self.estado, ('—', '#6b7280'))[1]

    @property
    def total_orcado(self):
        return sum(o.total for o in self.orcamentos if o.estado == 'aprovado')

    @property
    def total_recebido(self):
        return sum(r.valor for r in self.recebimentos)

    @property
    def total_despesas(self):
        return sum(d.valor for d in self.despesas)

    @property
    def margem(self):
        return self.total_recebido - self.total_despesas

    def __repr__(self):
        return f'<Projeto {self.titulo}>'


# ─── TAREFAS ─────────────────────────────────────────────────────────────────

class Tarefa(db.Model):
    __tablename__ = 'tarefas'
    id = db.Column(db.Integer, primary_key=True)
    projeto_id = db.Column(db.Integer, db.ForeignKey('projetos.id'), nullable=False)
    titulo = db.Column(db.String(300), nullable=False)
    descricao = db.Column(db.Text)
    estado = db.Column(db.String(20), default='pendente')  # pendente | em_curso | feita
    data_prazo = db.Column(db.Date)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    ESTADOS = {
        'pendente':  'Pendente',
        'em_curso':  'Em curso',
        'feita':     'Feita',
    }


# ─── ORÇAMENTOS ──────────────────────────────────────────────────────────────

class Orcamento(db.Model):
    __tablename__ = 'orcamentos'
    id = db.Column(db.Integer, primary_key=True)
    projeto_id = db.Column(db.Integer, db.ForeignKey('projetos.id'), nullable=False)
    numero = db.Column(db.String(50), unique=True)
    data_emissao = db.Column(db.Date, default=datetime.utcnow)
    data_validade = db.Column(db.Date)
    estado = db.Column(db.String(20), default='rascunho')
    # rascunho | enviado | aprovado | rejeitado
    notas = db.Column(db.Text)
    linhas = db.relationship('OrcamentoLinha', backref='orcamento', lazy=True, cascade='all, delete-orphan')

    @property
    def total(self):
        return sum(l.total for l in self.linhas)

    ESTADOS = {
        'rascunho':  ('Rascunho',  '#6b7280'),
        'enviado':   ('Enviado',   '#f59e0b'),
        'aprovado':  ('Aprovado',  '#10b981'),
        'rejeitado': ('Rejeitado', '#ef4444'),
    }


class OrcamentoLinha(db.Model):
    __tablename__ = 'orcamento_linhas'
    id = db.Column(db.Integer, primary_key=True)
    orcamento_id = db.Column(db.Integer, db.ForeignKey('orcamentos.id'), nullable=False)
    descricao = db.Column(db.String(300), nullable=False)
    quantidade = db.Column(db.Float, default=1)
    preco_unitario = db.Column(db.Float, default=0)

    @property
    def total(self):
        return self.quantidade * self.preco_unitario


# ─── RECEBIMENTOS ────────────────────────────────────────────────────────────

class Recebimento(db.Model):
    __tablename__ = 'recebimentos'
    id = db.Column(db.Integer, primary_key=True)
    projeto_id = db.Column(db.Integer, db.ForeignKey('projetos.id'), nullable=False)
    orcamento_id = db.Column(db.Integer, db.ForeignKey('orcamentos.id'), nullable=True)
    valor = db.Column(db.Float, nullable=False)
    data = db.Column(db.Date, default=datetime.utcnow)
    metodo = db.Column(db.String(50))  # transferencia | mbway | numerario | outro
    notas = db.Column(db.Text)


# ─── DESPESAS ────────────────────────────────────────────────────────────────

class Despesa(db.Model):
    __tablename__ = 'despesas'
    id = db.Column(db.Integer, primary_key=True)
    projeto_id = db.Column(db.Integer, db.ForeignKey('projetos.id'), nullable=True)
    categoria = db.Column(db.String(50))  # materiais | espaco | equipamento | marketing | outro
    descricao = db.Column(db.String(300), nullable=False)
    valor = db.Column(db.Float, nullable=False)
    data = db.Column(db.Date, default=datetime.utcnow)
    fornecedor = db.Column(db.String(200))
    fatura_ref = db.Column(db.String(100))

    CATEGORIAS = ['materiais', 'espaco', 'equipamento', 'marketing', 'outro']


# ─── VENDAS PESSOAIS ─────────────────────────────────────────────────────────

class VendaPessoal(db.Model):
    __tablename__ = 'vendas_pessoais'
    id = db.Column(db.Integer, primary_key=True)
    projeto_id = db.Column(db.Integer, db.ForeignKey('projetos.id'), nullable=False)
    descricao = db.Column(db.String(300), nullable=False)
    canal = db.Column(db.String(50))  # instagram | etsy | direto | outro
    valor = db.Column(db.Float, nullable=False)
    custo_producao = db.Column(db.Float, default=0)
    data = db.Column(db.Date, default=datetime.utcnow)

    @property
    def margem(self):
        return self.valor - self.custo_producao


# ─── QUADROS ─────────────────────────────────────────────────────────────────

class Quadro(db.Model):
    __tablename__ = 'quadros'
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(20), unique=True, nullable=False)
    dimensoes = db.Column(db.String(50))
    mesh = db.Column(db.String(20))  # ex: 55T, 200T
    estado = db.Column(db.String(20), default='livre')  # livre | ocupado | danificado | arquivo
    notas = db.Column(db.Text)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    historico = db.relationship('QuadroHistorico', backref='quadro', lazy=True)

    ESTADOS = {
        'livre':     ('Livre',     '#10b981'),
        'ocupado':   ('Ocupado',   '#f59e0b'),
        'danificado':('Danificado','#ef4444'),
        'arquivo':   ('Arquivo',   '#6b7280'),
    }


class QuadroHistorico(db.Model):
    __tablename__ = 'quadro_historico'
    id = db.Column(db.Integer, primary_key=True)
    quadro_id = db.Column(db.Integer, db.ForeignKey('quadros.id'), nullable=False)
    projeto_id = db.Column(db.Integer, db.ForeignKey('projetos.id'), nullable=True)
    imagem_ref = db.Column(db.String(300))
    data_queima = db.Column(db.Date)
    data_limpeza = db.Column(db.Date)
    notas = db.Column(db.Text)


# ─── STOCKS ──────────────────────────────────────────────────────────────────

class Stock(db.Model):
    __tablename__ = 'stocks'
    id = db.Column(db.Integer, primary_key=True)
    tipo = db.Column(db.String(30))  # tinta | emulsao | consumivel | outro
    nome = db.Column(db.String(200), nullable=False)
    cor = db.Column(db.String(100))
    marca = db.Column(db.String(100))
    quantidade = db.Column(db.Float, default=0)
    unidade = db.Column(db.String(10))  # ml | g | un
    stock_minimo = db.Column(db.Float, default=0)
    fornecedor = db.Column(db.String(200))
    notas = db.Column(db.Text)

    movimentos = db.relationship('MovimentoStock', backref='stock', lazy=True)

    @property
    def em_stock_critico(self):
        return self.quantidade <= self.stock_minimo


class MovimentoStock(db.Model):
    __tablename__ = 'movimentos_stock'
    id = db.Column(db.Integer, primary_key=True)
    stock_id = db.Column(db.Integer, db.ForeignKey('stocks.id'), nullable=False)
    projeto_id = db.Column(db.Integer, db.ForeignKey('projetos.id'), nullable=True)
    tipo = db.Column(db.String(10))  # entrada | saida
    quantidade = db.Column(db.Float, nullable=False)
    data = db.Column(db.Date, default=datetime.utcnow)
    notas = db.Column(db.Text)


# ─── AGENDA ──────────────────────────────────────────────────────────────────

class Agenda(db.Model):
    __tablename__ = 'agenda'
    id = db.Column(db.Integer, primary_key=True)
    projeto_id = db.Column(db.Integer, db.ForeignKey('projetos.id'), nullable=True)
    titulo = db.Column(db.String(300), nullable=False)
    tipo = db.Column(db.String(30))  # sessao_atelier | prazo | reuniao | outro
    data_inicio = db.Column(db.DateTime)
    data_fim = db.Column(db.DateTime)
    notas = db.Column(db.Text)
