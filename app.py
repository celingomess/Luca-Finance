from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import extract, func
from datetime import datetime, date
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///luca.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'chave-super-secreta-luca-finance'

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- MODELOS ---

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    senha = db.Column(db.String(200))
    transacoes = db.relationship('Transacao', backref='user', lazy=True)
    categorias = db.relationship('Categoria', backref='user', lazy=True)
    cofrinhos = db.relationship('Cofrinho', backref='user', lazy=True) # NOVO

class Categoria(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(50), nullable=False)
    icone = db.Column(db.String(10), nullable=True)
    cor = db.Column(db.String(7), default='#6366f1')
    limite = db.Column(db.Float, default=1000.0)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    transacoes = db.relationship('Transacao', backref='categoria', lazy=True)

class Transacao(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    descricao = db.Column(db.String(100), nullable=False)
    valor = db.Column(db.Float, nullable=False)
    tipo = db.Column(db.String(20), nullable=False)
    data = db.Column(db.Date, nullable=False)
    categoria_id = db.Column(db.Integer, db.ForeignKey('categoria.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

# --- NOVO MODELO: COFRINHO ---
class Cofrinho(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(50), nullable=False)
    icone = db.Column(db.String(10), default='🐷')
    meta = db.Column(db.Float, nullable=False) # Valor Alvo
    saldo = db.Column(db.Float, default=0.0)   # Valor Guardado
    cor = db.Column(db.String(7), default='#10b981') # Verde por padrão
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

# --- CONFIGURAÇÃO ---

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def criar_categorias_padrao(user):
    padroes = [
        {"nome": "Alimentação", "icone": "🍔", "cor": "#ef4444", "limite": 1500},
        {"nome": "Transporte", "icone": "🚗", "cor": "#f59e0b", "limite": 800},
        {"nome": "Moradia", "icone": "🏠", "cor": "#3b82f6", "limite": 2500},
        {"nome": "Lazer", "icone": "🎉", "cor": "#8b5cf6", "limite": 500},
        {"nome": "Saúde", "icone": "💊", "cor": "#10b981", "limite": 400},
        {"nome": "Educação", "icone": "📚", "cor": "#06b6d4", "limite": 600},
        {"nome": "Salário", "icone": "💰", "cor": "#22c55e", "limite": 0},
        {"nome": "Investimentos", "icone": "📈", "cor": "#6366f1", "limite": 0},
        {"nome": "Outros", "icone": "⚙️", "cor": "#64748b", "limite": 200},
    ]
    for p in padroes:
        nova_cat = Categoria(nome=p['nome'], icone=p['icone'], cor=p['cor'], limite=p['limite'], user=user)
        db.session.add(nova_cat)
    db.session.commit()

MESES_PT = {1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril', 5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto', 9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'}

# --- ROTAS ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.senha, senha):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Email ou senha incorretos.')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        if User.query.filter_by(email=email).first():
            flash('Email já cadastrado.')
        else:
            hashed_pw = generate_password_hash(senha)
            novo_user = User(nome=nome, email=email, senha=hashed_pw)
            db.session.add(novo_user)
            db.session.commit()
            criar_categorias_padrao(novo_user)
            login_user(novo_user)
            return redirect(url_for('dashboard'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    hoje = date.today()
    mes = int(request.args.get('mes', hoje.month))
    ano = int(request.args.get('ano', hoje.year))
    
    transacoes = Transacao.query.filter_by(user_id=current_user.id).filter(
        extract('month', Transacao.data) == mes,
        extract('year', Transacao.data) == ano
    ).all()
    
    total_entradas = sum(t.valor for t in transacoes if t.tipo == 'entrada')
    total_saidas = sum(t.valor for t in transacoes if t.tipo == 'saida')
    saldo = total_entradas - total_saidas

    categorias = Categoria.query.filter_by(user_id=current_user.id).all()
    metas_info = []
    for cat in categorias:
        if cat.nome in ['Salário', 'Investimentos']: continue
        gasto_cat = sum(t.valor for t in transacoes if t.categoria_id == cat.id and t.tipo == 'saida')
        progresso = (gasto_cat / cat.limite * 100) if cat.limite > 0 else 0
        metas_info.append({'nome': cat.nome, 'icone': cat.icone, 'cor': cat.cor, 'gasto': gasto_cat, 'limite': cat.limite, 'progresso': min(progresso, 100), 'estourou': gasto_cat > cat.limite})

    gastos_grafico = db.session.query(Categoria.nome, Categoria.cor, func.sum(Transacao.valor)).join(Transacao).filter(
        Transacao.user_id == current_user.id, extract('month', Transacao.data) == mes, extract('year', Transacao.data) == ano, Transacao.tipo == 'saida'
    ).group_by(Categoria.nome).all()

    gastos_dia = db.session.query(func.strftime('%d', Transacao.data), func.sum(Transacao.valor)).filter(
        Transacao.user_id == current_user.id, extract('month', Transacao.data) == mes, extract('year', Transacao.data) == ano, Transacao.tipo == 'saida'
    ).group_by(func.strftime('%d', Transacao.data)).all()
    gastos_dia.sort(key=lambda x: int(x[0]))
    
    return render_template('dashboard.html', saldo=saldo, entradas=total_entradas, saidas=total_saidas, metas=metas_info, grafico_labels=[g[0] for g in gastos_grafico], grafico_cores=[g[1] for g in gastos_grafico], grafico_valores=[g[2] for g in gastos_grafico], linha_labels=[f"Dia {d[0]}" for d in gastos_dia], linha_valores=[d[1] for d in gastos_dia], mes={'nome': MESES_PT[mes], 'numero': mes, 'ano': ano})

@app.route('/extrato')
@login_required
def extrato():
    hoje = date.today()
    try: mes, ano = int(request.args.get('mes', hoje.month)), int(request.args.get('ano', hoje.year))
    except: mes, ano = hoje.month, hoje.year
    transacoes = Transacao.query.filter_by(user_id=current_user.id).filter(extract('month', Transacao.data) == mes, extract('year', Transacao.data) == ano).order_by(Transacao.data.desc()).all()
    mes_ant, ano_ant = (12, ano - 1) if mes == 1 else (mes - 1, ano)
    mes_prox, ano_prox = (1, ano + 1) if mes == 12 else (mes + 1, ano)
    return render_template('extrato.html', transacoes=transacoes, mes={'nome': MESES_PT[mes], 'ano': ano, 'ant_mes': mes_ant, 'ant_ano': ano_ant, 'prox_mes': mes_prox, 'prox_ano': ano_prox})

@app.route('/adicionar', methods=['GET', 'POST'])
@login_required
def adicionar():
    if request.method == 'GET':
        categorias = Categoria.query.filter_by(user_id=current_user.id).all()
        return render_template('adicionar.html', categorias=categorias, hoje=date.today().strftime('%Y-%m-%d'))
    db.session.add(Transacao(descricao=request.form.get('descricao'), valor=float(request.form.get('valor')), tipo=request.form.get('tipo'), categoria_id=int(request.form.get('categoria_id')), data=datetime.strptime(request.form.get('data'), '%Y-%m-%d').date(), user_id=current_user.id))
    db.session.commit()
    return redirect(url_for('extrato'))

@app.route('/metas', methods=['GET', 'POST'])
@login_required
def metas():
    if request.method == 'POST':
        for key, value in request.form.items():
            if key.startswith('limite_'):
                cat = Categoria.query.filter_by(id=int(key.split('_')[1]), user_id=current_user.id).first()
                if cat: cat.limite = float(value)
        db.session.commit()
        return redirect(url_for('dashboard'))
    categorias = Categoria.query.filter_by(user_id=current_user.id).filter(Categoria.nome.notin_(['Salário', 'Investimentos'])).all()
    return render_template('metas.html', categorias=categorias)

@app.route('/deletar/<int:id>')
@login_required
def deletar(id):
    t = Transacao.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    mes, ano = t.data.month, t.data.year
    db.session.delete(t)
    db.session.commit()
    return redirect(url_for('extrato', mes=mes, ano=ano))

# --- ROTAS NOVAS: COFRINHOS ---

@app.route('/cofrinhos', methods=['GET', 'POST'])
@login_required
def cofrinhos():
    if request.method == 'POST':
        # Criar Novo Cofrinho
        nome = request.form.get('nome')
        meta = float(request.form.get('meta'))
        novo = Cofrinho(nome=nome, meta=meta, user_id=current_user.id)
        db.session.add(novo)
        db.session.commit()
        return redirect(url_for('cofrinhos'))
        
    cofrinhos = Cofrinho.query.filter_by(user_id=current_user.id).all()
    # Calcula progresso para exibir
    for c in cofrinhos:
        c.progresso = (c.saldo / c.meta * 100) if c.meta > 0 else 0
        
    return render_template('cofrinhos.html', cofrinhos=cofrinhos)

# Procure por esta rota no final do arquivo e SUBSTITUA por este código:

@app.route('/cofrinhos/depositar/<int:id>', methods=['POST'])
@login_required
def depositar_cofrinho(id):
    # 1. Identifica o cofrinho e o valor
    cofrinho = Cofrinho.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    valor = float(request.form.get('valor_deposito'))
    
    # 2. Busca a categoria "Investimentos" para categorizar essa saída
    # (Se o usuário tiver deletado 'Investimentos', usa 'Outros')
    categoria = Categoria.query.filter_by(nome='Investimentos', user_id=current_user.id).first()
    if not categoria:
        categoria = Categoria.query.filter_by(nome='Outros', user_id=current_user.id).first()

    # 3. Cria uma TRANSAÇÃO DE SAÍDA no extrato principal
    # Isso é o que faz o saldo diminuir
    nova_transacao = Transacao(
        descricao=f"Guardado em: {cofrinho.nome}", # Ex: "Guardado em: Viagem"
        valor=valor,
        tipo='saida',
        data=date.today(),
        categoria_id=categoria.id,
        user_id=current_user.id
    )

    # 4. Adiciona o dinheiro no Cofrinho
    cofrinho.saldo += valor
    
    # 5. Salva as duas coisas ao mesmo tempo
    db.session.add(nova_transacao)
    db.session.commit()
    
    return redirect(url_for('cofrinhos'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)