from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app import db
from models import Orcamento, OrcamentoLinha, Recebimento, Despesa, Projeto, Cliente
from datetime import datetime, date

financeiro_bp = Blueprint('financeiro', __name__)

def parse_date(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, '%Y-%m-%d').date()
    except:
        return None

# ─── DASHBOARD FINANCEIRO ─────────────────────────────────────────────────────

@financeiro_bp.route('/')
def dashboard():
    hoje = date.today()
    ano = request.args.get('ano', hoje.year, type=int)

    # Receita: recebimentos + vendas pessoais
    from models import VendaPessoal
    recebimentos = Recebimento.query.filter(
        db.extract('year', Recebimento.data) == ano
    ).all()
    vendas = VendaPessoal.query.filter(
        db.extract('year', VendaPessoal.data) == ano
    ).all()

    receita_total = sum(r.valor for r in recebimentos) + sum(v.valor for v in vendas)
    despesas_total = sum(
        d.valor for d in Despesa.query.filter(
            db.extract('year', Despesa.data) == ano
        ).all()
    )
    margem_total = receita_total - despesas_total

    # Orçamentos pendentes
    orcamentos_pendentes = Orcamento.query.filter(
        Orcamento.estado.in_(['enviado', 'rascunho'])
    ).order_by(Orcamento.data_emissao.desc()).all()
    valor_pendente = sum(o.total for o in orcamentos_pendentes)

    # Recebimentos em falta (projectos aprovados/produção com saldo por receber)
    projetos_activos = Projeto.query.filter(
        Projeto.estado.in_(['aprovado', 'producao', 'concluido'])
    ).all()
    a_receber = []
    for p in projetos_activos:
        saldo = p.total_orcado - p.total_recebido
        if saldo > 0.01:
            a_receber.append({'projeto': p, 'saldo': saldo})

    # Despesas por categoria (ano actual)
    from sqlalchemy import func
    despesas_cat = db.session.query(
        Despesa.categoria,
        func.sum(Despesa.valor).label('total')
    ).filter(
        db.extract('year', Despesa.data) == ano
    ).group_by(Despesa.categoria).all()

    # Receita mensal (para gráfico)
    receita_mensal = []
    for mes in range(1, 13):
        val = sum(
            r.valor for r in recebimentos
            if r.data.month == mes
        ) + sum(
            v.valor for v in vendas
            if v.data.month == mes
        )
        receita_mensal.append({'mes': mes, 'valor': val})

    return render_template('financeiro/dashboard.html',
        receita_total=receita_total,
        despesas_total=despesas_total,
        margem_total=margem_total,
        valor_pendente=valor_pendente,
        orcamentos_pendentes=orcamentos_pendentes,
        a_receber=a_receber,
        despesas_cat=despesas_cat,
        receita_mensal=receita_mensal,
        ano=ano,
        anos=list(range(hoje.year - 2, hoje.year + 2)),
    )

# ─── ORÇAMENTOS ───────────────────────────────────────────────────────────────

@financeiro_bp.route('/orcamentos')
def orcamentos():
    estado = request.args.get('estado', '')
    q = Orcamento.query
    if estado:
        q = q.filter_by(estado=estado)
    orcamentos = q.order_by(Orcamento.data_emissao.desc()).all()
    return render_template('financeiro/orcamentos.html',
        orcamentos=orcamentos,
        estados=Orcamento.ESTADOS,
        filtro_estado=estado,
    )

@financeiro_bp.route('/orcamentos/novo', methods=['GET', 'POST'])
def novo_orcamento():
    projetos = Projeto.query.filter(
        Projeto.estado.in_(['orcamento', 'aprovado', 'producao'])
    ).order_by(Projeto.titulo).all()

    if request.method == 'POST':
        # Gerar número automático
        ultimo = Orcamento.query.order_by(Orcamento.id.desc()).first()
        num = f"ORC-{date.today().year}-{(ultimo.id + 1 if ultimo else 1):03d}"

        o = Orcamento(
            projeto_id=request.form['projeto_id'],
            numero=num,
            data_emissao=parse_date(request.form.get('data_emissao')) or date.today(),
            data_validade=parse_date(request.form.get('data_validade')),
            estado=request.form.get('estado', 'rascunho'),
            notas=request.form.get('notas'),
        )
        db.session.add(o)
        db.session.flush()

        # Linhas
        descricoes = request.form.getlist('linha_desc[]')
        qtds = request.form.getlist('linha_qtd[]')
        precos = request.form.getlist('linha_preco[]')
        for desc, qtd, preco in zip(descricoes, qtds, precos):
            if desc.strip():
                l = OrcamentoLinha(
                    orcamento_id=o.id,
                    descricao=desc,
                    quantidade=float(qtd or 1),
                    preco_unitario=float(preco or 0),
                )
                db.session.add(l)

        db.session.commit()

        # Se aprovado, mudar estado do projecto
        if o.estado == 'aprovado':
            p = Projeto.query.get(o.projeto_id)
            if p and p.estado == 'orcamento':
                p.estado = 'aprovado'
                db.session.commit()

        flash(f'Orçamento {num} criado.', 'success')
        return redirect(url_for('financeiro.ficha_orcamento', id=o.id))

    return render_template('financeiro/orcamento_form.html',
        orcamento=None,
        projetos=projetos,
        estados=Orcamento.ESTADOS,
    )

@financeiro_bp.route('/orcamentos/<int:id>')
def ficha_orcamento(id):
    o = Orcamento.query.get_or_404(id)
    return render_template('financeiro/orcamento_ficha.html',
        o=o,
        estados=Orcamento.ESTADOS,
    )

@financeiro_bp.route('/orcamentos/<int:id>/estado', methods=['POST'])
def orcamento_estado(id):
    o = Orcamento.query.get_or_404(id)
    novo = request.json.get('estado')
    if novo in Orcamento.ESTADOS:
        o.estado = novo
        # Se aprovado, promover projecto
        if novo == 'aprovado':
            p = o.projeto
            if p and p.estado == 'orcamento':
                p.estado = 'aprovado'
                p.atualizado_em = datetime.utcnow()
        db.session.commit()
        label, cor = Orcamento.ESTADOS[novo]
        return jsonify({'ok': True, 'label': label, 'cor': cor})
    return jsonify({'ok': False}), 400

@financeiro_bp.route('/orcamentos/<int:id>/editar', methods=['GET', 'POST'])
def editar_orcamento(id):
    o = Orcamento.query.get_or_404(id)
    projetos = Projeto.query.order_by(Projeto.titulo).all()

    if request.method == 'POST':
        o.projeto_id = request.form['projeto_id']
        o.data_emissao = parse_date(request.form.get('data_emissao')) or date.today()
        o.data_validade = parse_date(request.form.get('data_validade'))
        o.estado = request.form.get('estado', o.estado)
        o.notas = request.form.get('notas')

        # Reescrever linhas
        for l in o.linhas:
            db.session.delete(l)
        db.session.flush()

        descricoes = request.form.getlist('linha_desc[]')
        qtds = request.form.getlist('linha_qtd[]')
        precos = request.form.getlist('linha_preco[]')
        for desc, qtd, preco in zip(descricoes, qtds, precos):
            if desc.strip():
                l = OrcamentoLinha(
                    orcamento_id=o.id,
                    descricao=desc,
                    quantidade=float(qtd or 1),
                    preco_unitario=float(preco or 0),
                )
                db.session.add(l)

        db.session.commit()
        flash('Orçamento actualizado.', 'success')
        return redirect(url_for('financeiro.ficha_orcamento', id=o.id))

    return render_template('financeiro/orcamento_form.html',
        orcamento=o,
        projetos=projetos,
        estados=Orcamento.ESTADOS,
    )

# ─── RECEBIMENTOS ─────────────────────────────────────────────────────────────

@financeiro_bp.route('/recebimentos/novo', methods=['GET', 'POST'])
def novo_recebimento():
    projetos = Projeto.query.filter(
        Projeto.estado.in_(['aprovado', 'producao', 'concluido'])
    ).order_by(Projeto.titulo).all()

    projeto_id = request.args.get('projeto_id', type=int)

    if request.method == 'POST':
        r = Recebimento(
            projeto_id=request.form['projeto_id'],
            orcamento_id=request.form.get('orcamento_id') or None,
            valor=float(request.form['valor']),
            data=parse_date(request.form.get('data')) or date.today(),
            metodo=request.form.get('metodo'),
            notas=request.form.get('notas'),
        )
        db.session.add(r)
        db.session.commit()
        flash('Recebimento registado.', 'success')
        next_url = request.form.get('next') or url_for('financeiro.dashboard')
        return redirect(next_url)

    return render_template('financeiro/recebimento_form.html',
        projetos=projetos,
        projeto_id=projeto_id,
    )

# ─── DESPESAS ─────────────────────────────────────────────────────────────────

@financeiro_bp.route('/despesas')
def despesas():
    ano = request.args.get('ano', date.today().year, type=int)
    cat = request.args.get('cat', '')
    q = Despesa.query.filter(db.extract('year', Despesa.data) == ano)
    if cat:
        q = q.filter_by(categoria=cat)
    despesas = q.order_by(Despesa.data.desc()).all()
    total = sum(d.valor for d in despesas)
    return render_template('financeiro/despesas.html',
        despesas=despesas,
        total=total,
        ano=ano,
        cat=cat,
        categorias=Despesa.CATEGORIAS,
        anos=list(range(date.today().year - 2, date.today().year + 2)),
    )

@financeiro_bp.route('/despesas/nova', methods=['GET', 'POST'])
def nova_despesa():
    projetos = Projeto.query.order_by(Projeto.titulo).all()
    projeto_id = request.args.get('projeto_id', type=int)

    if request.method == 'POST':
        d = Despesa(
            projeto_id=request.form.get('projeto_id') or None,
            categoria=request.form.get('categoria'),
            descricao=request.form['descricao'],
            valor=float(request.form['valor']),
            data=parse_date(request.form.get('data')) or date.today(),
            fornecedor=request.form.get('fornecedor'),
            fatura_ref=request.form.get('fatura_ref'),
        )
        db.session.add(d)
        db.session.commit()
        flash('Despesa registada.', 'success')
        next_url = request.form.get('next') or url_for('financeiro.despesas')
        return redirect(next_url)

    return render_template('financeiro/despesa_form.html',
        projetos=projetos,
        projeto_id=projeto_id,
        categorias=Despesa.CATEGORIAS,
    )

@financeiro_bp.route('/despesas/<int:id>/apagar', methods=['POST'])
def apagar_despesa(id):
    d = Despesa.query.get_or_404(id)
    db.session.delete(d)
    db.session.commit()
    flash('Despesa apagada.', 'info')
    return redirect(url_for('financeiro.despesas'))
