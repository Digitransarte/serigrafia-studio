from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import db
from models import Cliente, Projeto
from datetime import datetime

clientes_bp = Blueprint('clientes', __name__)

@clientes_bp.route('/')
def lista():
    clientes = Cliente.query.order_by(Cliente.nome).all()
    return render_template('clientes/lista.html', clientes=clientes)

@clientes_bp.route('/novo', methods=['GET', 'POST'])
def novo():
    if request.method == 'POST':
        c = Cliente(
            nome=request.form['nome'],
            email=request.form.get('email'),
            telefone=request.form.get('telefone'),
            nif=request.form.get('nif'),
            notas=request.form.get('notas'),
        )
        db.session.add(c)
        db.session.commit()
        flash('Cliente criado.', 'success')
        return redirect(url_for('clientes.lista'))
    return render_template('clientes/form.html', cliente=None)

@clientes_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
def editar(id):
    c = Cliente.query.get_or_404(id)
    if request.method == 'POST':
        c.nome = request.form['nome']
        c.email = request.form.get('email')
        c.telefone = request.form.get('telefone')
        c.nif = request.form.get('nif')
        c.notas = request.form.get('notas')
        db.session.commit()
        flash('Cliente actualizado.', 'success')
        return redirect(url_for('clientes.lista'))
    return render_template('clientes/form.html', cliente=c)

@clientes_bp.route('/<int:id>/apagar', methods=['POST'])
def apagar(id):
    c = Cliente.query.get_or_404(id)
    db.session.delete(c)
    db.session.commit()
    flash('Cliente apagado.', 'info')
    return redirect(url_for('clientes.lista'))
