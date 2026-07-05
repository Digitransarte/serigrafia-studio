from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app import db
from models import Quadro, QuadroHistorico, Stock, MovimentoStock, Agenda, Projeto
from datetime import datetime, date

atelier_bp = Blueprint('atelier', __name__)

def parse_date(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, '%Y-%m-%d').date()
    except:
        return None

def parse_datetime(s):
    if not s:
        return None
    for fmt in ('%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
        try:
            return datetime.strptime(s, fmt)
        except:
            pass
    return None

# ─── QUADROS ──────────────────────────────────────────────────────────────────

@atelier_bp.route('/')
def index():
    tab = request.args.get('tab', 'quadros')
    return redirect(url_for('atelier.' + tab))

@atelier_bp.route('/quadros')
def quadros():
    estado = request.args.get('estado', '')
    q = Quadro.query
    if estado:
        q = q.filter_by(estado=estado)
    quadros = q.order_by(Quadro.numero).all()
    return render_template('atelier/quadros.html',
        quadros=quadros,
        estados=Quadro.ESTADOS,
        filtro_estado=estado,
    )

@atelier_bp.route('/quadros/novo', methods=['GET', 'POST'])
def novo_quadro():
    if request.method == 'POST':
        q = Quadro(
            numero=request.form['numero'],
            dimensoes=request.form.get('dimensoes'),
            mesh=request.form.get('mesh'),
            estado=request.form.get('estado', 'livre'),
            notas=request.form.get('notas'),
        )
        db.session.add(q)
        db.session.commit()
        flash(f'Quadro {q.numero} criado.', 'success')
        return redirect(url_for('atelier.quadros'))
    return render_template('atelier/quadro_form.html',
        quadro=None,
        estados=Quadro.ESTADOS,
        mesh_opcoes=['43T', '55T', '77T', '90T', '110T', '120T', '140T', '160T', '200T'],
    )

@atelier_bp.route('/quadros/<int:id>')
def ficha_quadro(id):
    q = Quadro.query.get_or_404(id)
    historico = QuadroHistorico.query.filter_by(quadro_id=id).order_by(
        QuadroHistorico.data_queima.desc()
    ).all()
    projetos = Projeto.query.order_by(Projeto.titulo).all()
    return render_template('atelier/quadro_ficha.html',
        q=q,
        historico=historico,
        projetos=projetos,
        estados=Quadro.ESTADOS,
    )

@atelier_bp.route('/quadros/<int:id>/editar', methods=['GET', 'POST'])
def editar_quadro(id):
    q = Quadro.query.get_or_404(id)
    if request.method == 'POST':
        q.numero = request.form['numero']
        q.dimensoes = request.form.get('dimensoes')
        q.mesh = request.form.get('mesh')
        q.estado = request.form.get('estado', q.estado)
        q.notas = request.form.get('notas')
        db.session.commit()
        flash('Quadro actualizado.', 'success')
        return redirect(url_for('atelier.ficha_quadro', id=q.id))
    return render_template('atelier/quadro_form.html',
        quadro=q,
        estados=Quadro.ESTADOS,
        mesh_opcoes=['43T', '55T', '77T', '90T', '110T', '120T', '140T', '160T', '200T'],
    )

@atelier_bp.route('/quadros/<int:id>/estado', methods=['POST'])
def quadro_estado(id):
    q = Quadro.query.get_or_404(id)
    novo = request.json.get('estado')
    if novo in Quadro.ESTADOS:
        q.estado = novo
        db.session.commit()
        label, cor = Quadro.ESTADOS[novo]
        return jsonify({'ok': True, 'label': label, 'cor': cor})
    return jsonify({'ok': False}), 400

@atelier_bp.route('/quadros/<int:id>/historico', methods=['POST'])
def novo_historico(id):
    q = Quadro.query.get_or_404(id)
    h = QuadroHistorico(
        quadro_id=q.id,
        projeto_id=request.form.get('projeto_id') or None,
        imagem_ref=request.form.get('imagem_ref'),
        data_queima=parse_date(request.form.get('data_queima')),
        data_limpeza=parse_date(request.form.get('data_limpeza')),
        notas=request.form.get('notas'),
    )
    # Se queima registada → quadro fica ocupado
    if h.data_queima and not h.data_limpeza:
        q.estado = 'ocupado'
    # Se limpeza registada → quadro fica livre
    if h.data_limpeza:
        q.estado = 'livre'
    db.session.add(h)
    db.session.commit()
    flash('Entrada de histórico adicionada.', 'success')
    return redirect(url_for('atelier.ficha_quadro', id=id))

@atelier_bp.route('/quadros/<int:id>/apagar', methods=['POST'])
def apagar_quadro(id):
    q = Quadro.query.get_or_404(id)
    db.session.delete(q)
    db.session.commit()
    flash('Quadro apagado.', 'info')
    return redirect(url_for('atelier.quadros'))

# ─── STOCKS ───────────────────────────────────────────────────────────────────

@atelier_bp.route('/stocks')
def stocks():
    tipo = request.args.get('tipo', '')
    q = Stock.query
    if tipo:
        q = q.filter_by(tipo=tipo)
    stocks = q.order_by(Stock.tipo, Stock.nome).all()
    criticos = [s for s in stocks if s.em_stock_critico]
    return render_template('atelier/stocks.html',
        stocks=stocks,
        criticos=criticos,
        tipos=['tinta', 'emulsao', 'consumivel', 'outro'],
        filtro_tipo=tipo,
    )

@atelier_bp.route('/stocks/novo', methods=['GET', 'POST'])
def novo_stock():
    if request.method == 'POST':
        s = Stock(
            tipo=request.form['tipo'],
            nome=request.form['nome'],
            cor=request.form.get('cor'),
            marca=request.form.get('marca'),
            quantidade=float(request.form.get('quantidade', 0)),
            unidade=request.form.get('unidade', 'un'),
            stock_minimo=float(request.form.get('stock_minimo', 0)),
            fornecedor=request.form.get('fornecedor'),
            notas=request.form.get('notas'),
        )
        db.session.add(s)
        db.session.commit()
        flash(f'Stock "{s.nome}" criado.', 'success')
        return redirect(url_for('atelier.stocks'))
    return render_template('atelier/stock_form.html',
        stock=None,
        tipos=['tinta', 'emulsao', 'consumivel', 'outro'],
        unidades=['ml', 'g', 'l', 'kg', 'un'],
    )

@atelier_bp.route('/stocks/<int:id>/editar', methods=['GET', 'POST'])
def editar_stock(id):
    s = Stock.query.get_or_404(id)
    if request.method == 'POST':
        s.tipo = request.form['tipo']
        s.nome = request.form['nome']
        s.cor = request.form.get('cor')
        s.marca = request.form.get('marca')
        s.quantidade = float(request.form.get('quantidade', 0))
        s.unidade = request.form.get('unidade', s.unidade)
        s.stock_minimo = float(request.form.get('stock_minimo', 0))
        s.fornecedor = request.form.get('fornecedor')
        s.notas = request.form.get('notas')
        db.session.commit()
        flash('Stock actualizado.', 'success')
        return redirect(url_for('atelier.stocks'))
    return render_template('atelier/stock_form.html',
        stock=s,
        tipos=['tinta', 'emulsao', 'consumivel', 'outro'],
        unidades=['ml', 'g', 'l', 'kg', 'un'],
    )

@atelier_bp.route('/stocks/<int:id>/movimento', methods=['POST'])
def movimento_stock(id):
    s = Stock.query.get_or_404(id)
    tipo = request.form.get('tipo')  # entrada | saida
    quantidade = float(request.form.get('quantidade', 0))
    if quantidade <= 0:
        flash('Quantidade inválida.', 'error')
        return redirect(url_for('atelier.stocks'))

    m = MovimentoStock(
        stock_id=s.id,
        projeto_id=request.form.get('projeto_id') or None,
        tipo=tipo,
        quantidade=quantidade,
        data=parse_date(request.form.get('data')) or date.today(),
        notas=request.form.get('notas'),
    )
    if tipo == 'entrada':
        s.quantidade += quantidade
    elif tipo == 'saida':
        s.quantidade = max(0, s.quantidade - quantidade)

    db.session.add(m)
    db.session.commit()
    flash(f'Movimento registado. Stock actual: {s.quantidade} {s.unidade}', 'success')
    return redirect(url_for('atelier.stocks'))

@atelier_bp.route('/stocks/<int:id>/apagar', methods=['POST'])
def apagar_stock(id):
    s = Stock.query.get_or_404(id)
    db.session.delete(s)
    db.session.commit()
    flash('Item de stock apagado.', 'info')
    return redirect(url_for('atelier.stocks'))

# ─── AGENDA ───────────────────────────────────────────────────────────────────

@atelier_bp.route('/agenda')
def agenda():
    hoje = date.today()
    eventos = Agenda.query.filter(
        Agenda.data_inicio >= datetime(hoje.year, hoje.month, 1)
    ).order_by(Agenda.data_inicio).all()
    proximos = Agenda.query.filter(
        Agenda.data_inicio >= datetime.utcnow()
    ).order_by(Agenda.data_inicio).limit(10).all()
    projetos = Projeto.query.filter(
        Projeto.estado.in_(['aprovado', 'producao'])
    ).order_by(Projeto.titulo).all()
    return render_template('atelier/agenda.html',
        eventos=eventos,
        proximos=proximos,
        projetos=projetos,
        tipos=['sessao_atelier', 'prazo', 'reuniao', 'outro'],
        hoje=hoje,
    )

@atelier_bp.route('/agenda/novo', methods=['GET', 'POST'])
def novo_evento():
    projetos = Projeto.query.order_by(Projeto.titulo).all()
    if request.method == 'POST':
        e = Agenda(
            projeto_id=request.form.get('projeto_id') or None,
            titulo=request.form['titulo'],
            tipo=request.form.get('tipo', 'outro'),
            data_inicio=parse_datetime(request.form.get('data_inicio')),
            data_fim=parse_datetime(request.form.get('data_fim')),
            notas=request.form.get('notas'),
        )
        db.session.add(e)
        db.session.commit()
        flash('Evento criado.', 'success')
        return redirect(url_for('atelier.agenda'))
    return render_template('atelier/evento_form.html',
        evento=None,
        projetos=projetos,
        tipos={'sessao_atelier': 'Sessão Atelier', 'prazo': 'Prazo', 'reuniao': 'Reunião', 'outro': 'Outro'},
    )

@atelier_bp.route('/agenda/<int:id>/apagar', methods=['POST'])
def apagar_evento(id):
    e = Agenda.query.get_or_404(id)
    db.session.delete(e)
    db.session.commit()
    flash('Evento apagado.', 'info')
    return redirect(url_for('atelier.agenda'))
