from flask import Blueprint, render_template
from app import db
from models import Projeto, Tarefa, Stock, Recebimento, Despesa
from datetime import datetime, timedelta

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
def index():
    hoje = datetime.utcnow().date()
    semana = hoje + timedelta(days=7)

    # Stats
    projetos_ativos = Projeto.query.filter(
        Projeto.estado.in_(['aprovado', 'producao'])
    ).count()

    total_a_receber = 0
    projetos = Projeto.query.filter(Projeto.estado.in_(['aprovado', 'producao', 'orcamento'])).all()
    for p in projetos:
        total_a_receber += (p.total_orcado - p.total_recebido)

    stock_critico = Stock.query.all()
    stock_critico = [s for s in stock_critico if s.em_stock_critico]

    # Tarefas desta semana
    tarefas_semana = Tarefa.query.filter(
        Tarefa.data_prazo <= semana,
        Tarefa.data_prazo >= hoje,
        Tarefa.estado != 'feita'
    ).order_by(Tarefa.data_prazo).limit(10).all()

    # Últimos projetos
    ultimos_projetos = Projeto.query.order_by(
        Projeto.atualizado_em.desc()
    ).limit(5).all()

    return render_template('dashboard.html',
        projetos_ativos=projetos_ativos,
        total_a_receber=total_a_receber,
        stock_critico=len(stock_critico),
        tarefas_semana=tarefas_semana,
        ultimos_projetos=ultimos_projetos,
        hoje=hoje,
    )
