from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash, generate_password_hash
from models import Usuario, Cliente
from db import db
import hashlib
import secrets
import os

app =  Flask(__name__)
app.config['SECRET_KEY'] = 'sua-chave-secreta-muito-longa-para-desenvolvimento-123456'
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///database.db"
db.init_app(app)


def hash(txt):
    hash_obj = hashlib.sha256(txt.encode('utf-8'))
    return hash_obj.hexdigest()

@app.route('/', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        nome = request.form['nomeForm']
        senha = request.form['senhaForm']

        usuario = Usuario.query.filter_by(nome=nome).first()

        if usuario and check_password_hash(usuario.senha, senha):
            session['user_id'] = usuario.id
            session['nome'] = usuario.nome
            flash('Login realizado com sucesso!', 'sucess')
            return redirect(url_for('home'))
        else:
            flash('Usuario ou senha incorretos', 'error')

    return render_template('login.html')

@app.route('/registrar', methods=['GET','POST'])
def registrar():
    if 'user_id' == session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        senha = request.form['senha']
        confir_senha = request.form['confirmar_senha']

        if senha != confir_senha:
            flash("As senha nao coincidem", "error")
            return redirect(url_for('registrar'))

        hashed_password = generate_password_hash(senha)
        novo_usuario = Usuario(nome=nome, email=email, senha=hashed_password)

        try:
            db.session.add(novo_usuario)
            db.session.commit()
            flash("Cadastro realizado com sucesso!")
            return redirect(url_for('login'))
        except:
            flash('Erro ao cadastrar usuário', 'error')

    return render_template('registrar.html')


@app.route('/home')
def home():
    if 'user_id' not in session:
        flash('Por favor, faça login primeiro', 'error')
        return redirect(url_for('login'))

    usuario_atual = Usuario.query.get(session['user_id'])

    if not usuario_atual:
        session.clear()
        flash('Sessão expirada, faça login novamente', 'error')
        return redirect(url_for('login'))

    total_usuarios = Usuario.query.count()
    total_clientes = Cliente.query.filter_by(usuario_id=session['user_id']).count()

    return render_template('home.html',
                           nome=usuario_atual.nome,
                           total_usuarios=total_usuarios,
                           total_clientes=total_clientes)

@app.route('/clientes/cadastrar', methods=['GET', 'POST'])
def cadastrar_cliente():
    if 'user_id' not in session:
        flash('Por favor, faça login primeiro', 'error')
        return redirect(url_for('login'))

    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        telefone = request.form['telefone']
        endereco = request.form['endereco']

        novo_cliente = Cliente(
            nome=nome,
            email=email,
            telefone=telefone,
            endereco=endereco,
            usuario_id=session['user_id']
        )

        try:
            db.session.add(novo_cliente)
            db.session.commit()
            flash('Cliente cadastrado com sucesso!', 'success')
            return redirect(url_for('listar_clientes'))
        except Exception as e:
            print(f"Erro: {e}")
            flash('Erro ao cadastrar cliente', 'error')
            return render_template('cadastrar_cliente.html')

    return render_template('cadastrar_cliente.html')


@app.route('/clientes/listar')
def listar_clientes():
    if 'user_id' not in session:
        flash('Por favor, faça login primeiro', 'error')
        return redirect(url_for('login'))

    clientes = Cliente.query.filter_by(usuario_id=session['user_id']).all()

    usuario_atual = Usuario.query.get(session['user_id'])

    return render_template('listar_clientes.html',
                           clientes=clientes,
                           nome=usuario_atual.nome if usuario_atual else 'Usuário')


@app.route('/clientes/adicionar', methods=['GET', 'POST'])
def adicionar_cliente():
    if 'user_id' not in session:
        flash('Por favor, faça login primeiro', 'error')
        return redirect(url_for('login'))

    if request.method == 'POST':
        try:
            # Converter data de nascimento
            data_nasc_str = request.form.get('data_nascimento')
            data_nascimento = None
            if data_nasc_str:
                data_nascimento = datetime.strptime(data_nasc_str, '%Y-%m-%d').date()

            novo_cliente = Cliente(
                nome=request.form.get('nome'),
                email=request.form.get('email'),
                telefone=request.form.get('telefone'),
                endereco=request.form.get('endereco'),
                data_nascimento=data_nascimento,
                cpf=request.form.get('cpf'),
                usuario_id=session['user_id']
            )

            db.session.add(novo_cliente)
            db.session.commit()
            flash('Cliente adicionado com sucesso!', 'success')
            return redirect(url_for('listar_clientes'))

        except Exception as e:
            db.session.rollback()
            if 'UNIQUE constraint failed' in str(e):
                flash('Email ou CPF já cadastrado', 'error')
            else:
                flash(f'Erro ao adicionar cliente: {str(e)}', 'error')

    return render_template('adicionar_cliente.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('bye bye', 'success')
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)