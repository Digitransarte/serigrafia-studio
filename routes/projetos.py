from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app import db
from models import Projeto, Tarefa, Cliente, Orcamento, OrcamentoLinha, Recebimento, Despesa
from datetime import datetime, date

projetos_bp = Blueprint('projetos', __name__)

def parse_date(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, '%Y-%m-%d').date()
    except:
        return None

# ─── LISTA ────────────────────────────────────────────────────────────────────

@projetos_bp.route('/')
def lista():
    tipo = request.args.get('tipo', '')
    estado = request.args.get('estado', '')
    marca = request.args.get('marca', '')

    q = Projeto.query
    if tipo:
        q = q.filter_by(tipo=tipo)
    if estado:
        q = q.filter_by(estado=estado)
    if marca:
        q = q.filter_by(marca=marca)

    projetos = q.order_by(Projeto.atualizado_em.desc()).all()
    clientes = Cliente.query.order_by(Cliente.nome).all()

    return render_template('projetos/lista.html',
        projetos=projetos,
        clientes=clientes,
        estados=Projeto.ESTADOS,
        marcas=Projeto.MARCAS,
        filtro_tipo=tipo,
        filtro_estado=estado,
        filtro_marca=marca,
    )

# ─── NOVO ─────────────────────────────────────────────────────────────────────

@projetos_bp.route('/novo', methods=['GET', 'POST'])
def novo():
    clientes = Cliente.query.order_by(Cliente.nome).all()

    if request.method == 'POST':
        p = Projeto(
            titulo=request.form['titulo'],
            tipo=request.form['tipo'],
            cliente_id=request.form.get('cliente_id') or None,
            marca=request.form.get('marca') or None,
            estado=request.form.get('estado', 'ideia'),
            descricao=request.form.get('descricao'),
            notas=request.form.get('notas'),
            data_inicio=parse_date(request.form.get('data_inicio')),
            data_prazo=parse_date(request.form.get('data_prazo')),
        )
        db.session.add(p)
        db.session.commit()
        flash('Projecto criado.', 'success')
        return redirect(url_for('projetos.ficha', id=p.id))

    return render_template('projetos/form.html',
        projeto=None,
        clientes=clientes,
        estados=Projeto.ESTADOS,
        marcas=Projeto.MARCAS,
    )

# ─── FICHA ────────────────────────────────────────────────────────────────────

@projetos_bp.route('/<int:id>')
def ficha(id):
    p = Projeto.query.get_or_404(id)
    tab = request.args.get('tab', 'geral')

    tarefas_pendentes = [t for t in p.tarefas if t.estado == 'pendente']
    tarefas_em_curso  = [t for t in p.tarefas if t.estado == 'em_curso']
    tarefas_feitas    = [t for t in p.tarefas if t.estado == 'feita']

    return render_template('projetos/ficha.html',
        p=p,
        tab=tab,
        tarefas_pendentes=tarefas_pendentes,
        tarefas_em_curso=tarefas_em_curso,
        tarefas_feitas=tarefas_feitas,
        estados=Projeto.ESTADOS,
    )

# ─── EDITAR ───────────────────────────────────────────────────────────────────

@projetos_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
def editar(id):
    p = Projeto.query.get_or_404(id)
    clientes = Cliente.query.order_by(Cliente.nome).all()

    if request.method == 'POST':
        p.titulo = request.form['titulo']
        p.tipo = request.form['tipo']
        p.cliente_id = request.form.get('cliente_id') or None
        p.marca = request.form.get('marca') or None
        p.estado = request.form.get('estado', p.estado)
        p.descricao = request.form.get('descricao')
        p.notas = request.form.get('notas')
        p.data_inicio = parse_date(request.form.get('data_inicio'))
        p.data_prazo = parse_date(request.form.get('data_prazo'))
        p.data_conclusao = parse_date(request.form.get('data_conclusao'))
        p.atualizado_em = datetime.utcnow()
        db.session.commit()
        flash('Projecto actualizado.', 'success')
        return redirect(url_for('projetos.ficha', id=p.id))

    return render_template('projetos/form.html',
        projeto=p,
        clientes=clientes,
        estados=Projeto.ESTADOS,
        marcas=Projeto.MARCAS,
    )

# ─── ESTADO (AJAX) ────────────────────────────────────────────────────────────

@projetos_bp.route('/<int:id>/estado', methods=['POST'])
def mudar_estado(id):
    p = Projeto.query.get_or_404(id)
    novo_estado = request.json.get('estado')
    if novo_estado in Projeto.ESTADOS:
        p.estado = novo_estado
        p.atualizado_em = datetime.utcnow()
        db.session.commit()
        return jsonify({'ok': True, 'estado': novo_estado, 'label': p.estado_label, 'cor': p.estado_cor})
    return jsonify({'ok': False}), 400

# ─── TAREFAS ──────────────────────────────────────────────────────────────────

@projetos_bp.route('/<int:id>/tarefas/nova', methods=['POST'])
def nova_tarefa(id):
    p = Projeto.query.get_or_404(id)
    t = Tarefa(
        projeto_id=p.id,
        titulo=request.form['titulo'],
        descricao=request.form.get('descricao'),
        estado=request.form.get('estado', 'pendente'),
        data_prazo=parse_date(request.form.get('data_prazo')),
    )
    db.session.add(t)
    db.session.commit()
    flash('Tarefa adicionada.', 'success')
    return redirect(url_for('projetos.ficha', id=id, tab='tarefas'))

@projetos_bp.route('/tarefas/<int:tid>/estado', methods=['POST'])
def tarefa_estado(tid):
    t = Tarefa.query.get_or_404(tid)
    novo = request.json.get('estado')
    if novo in Tarefa.ESTADOS:
        t.estado = novo
        db.session.commit()
        return jsonify({'ok': True})
    return jsonify({'ok': False}), 400

@projetos_bp.route('/tarefas/<int:tid>/apagar', methods=['POST'])
def apagar_tarefa(tid):
    t = Tarefa.query.get_or_404(tid)
    pid = t.projeto_id
    db.session.delete(t)
    db.session.commit()
    return redirect(url_for('projetos.ficha', id=pid, tab='tarefas'))

# ─── APAGAR PROJECTO ──────────────────────────────────────────────────────────

@projetos_bp.route('/<int:id>/apagar', methods=['POST'])
def apagar(id):
    p = Projeto.query.get_or_404(id)
    db.session.delete(p)
    db.session.commit()
    flash('Projecto apagado.', 'info')
    return redirect(url_for('projetos.lista'))
