import os
from datetime import datetime, timedelta
from io import BytesIO
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import inspect, text, or_

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'chave-secreta-docas-2026-neon')

DATABASE_URL = os.environ.get('DATABASE_URL') or 'postgresql://neondb_owner:npg_5pCBLb2VHoKa@ep-wandering-night-b5dj5kku-pooler.c-7.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require'

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

if DATABASE_URL.startswith("postgresql://") and not "+psycopg" in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    is_approved = db.Column(db.Boolean, default=False)

class Motorista(db.Model):
    __tablename__ = 'motoristas'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False, index=True)
    placa = db.Column(db.String(20), nullable=False, unique=True, index=True)
    regiao = db.Column(db.String(100), nullable=True, default='')
    atualizado_em = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'nome': self.nome or '',
            'placa': self.placa or '',
            'regiao': self.regiao or ''
        }

class LiberacaoPlg(db.Model):
    __tablename__ = 'liberacoes_plg'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False, index=True)
    cpf = db.Column(db.String(20), nullable=False, unique=True, index=True)
    atualizado_em = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'nome': self.nome or '',
            'cpf': self.cpf or ''
        }

class Doca(db.Model):
    __tablename__ = 'docas'
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.Integer, unique=True, nullable=False)
    tipo = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(20), default='LIVRE')
    
    nome = db.Column(db.String(100), nullable=True, default='')
    regiao = db.Column(db.String(100), nullable=True, default='')
    placa = db.Column(db.String(20), nullable=True, default='')
    chegada = db.Column(db.String(20), nullable=True, default='')
    eta = db.Column(db.String(20), nullable=True, default='')
    cpt = db.Column(db.String(50), nullable=True, default='')
    cpt_datetime = db.Column(db.String(50), nullable=True, default='')
    usuario_atribuicao = db.Column(db.String(50), nullable=True, default='')

    checklist_feito = db.Column(db.Boolean, default=False)
    checklist_usuario = db.Column(db.String(50), nullable=True, default='')
    checklist_data_hora = db.Column(db.String(50), nullable=True, default='')
    checklist_obs = db.Column(db.String(255), nullable=True, default='')
    
    ultima_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'numero': self.numero,
            'tipo': self.tipo,
            'status': self.status,
            'nome': self.nome or '',
            'regiao': self.regiao or '',
            'placa': self.placa or '',
            'chegada': self.chegada or '',
            'eta': self.eta or '',
            'cpt': self.cpt or '',
            'cpt_datetime': self.cpt_datetime or '',
            'usuario_atribuicao': self.usuario_atribuicao or '',
            'checklist_feito': bool(self.checklist_feito),
            'checklist_usuario': self.checklist_usuario or '',
            'checklist_data_hora': self.checklist_data_hora or '',
            'checklist_obs': self.checklist_obs or '',
            'ultima_atualizacao': self.ultima_atualizacao.strftime('%H:%M:%S') if self.ultima_atualizacao else ''
        }

class HistoricoDoca(db.Model):
    __tablename__ = 'historico_docas'
    id = db.Column(db.Integer, primary_key=True)
    doca_numero = db.Column(db.Integer, nullable=False)
    tipo = db.Column(db.String(10), nullable=False)
    nome = db.Column(db.String(100), nullable=True, default='')
    regiao = db.Column(db.String(100), nullable=True, default='')
    placa = db.Column(db.String(20), nullable=True, default='')
    chegada = db.Column(db.String(20), nullable=True, default='')
    eta = db.Column(db.String(20), nullable=True, default='')
    cpt = db.Column(db.String(50), nullable=True, default='')
    cpt_datetime = db.Column(db.String(50), nullable=True, default='')
    horario_saida = db.Column(db.String(20), nullable=True, default='')
    usuario_liberacao = db.Column(db.String(50), nullable=True, default='')
    usuario_atribuicao = db.Column(db.String(50), nullable=True, default='')
    checklist_feito = db.Column(db.Boolean, default=False)
    checklist_usuario = db.Column(db.String(50), nullable=True, default='')
    checklist_data_hora = db.Column(db.String(50), nullable=True, default='')
    checklist_obs = db.Column(db.String(255), nullable=True, default='')
    data_registro = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'doca_numero': self.doca_numero,
            'tipo': self.tipo,
            'nome': self.nome or '',
            'regiao': self.regiao or '',
            'placa': self.placa or '',
            'chegada': self.chegada or '',
            'eta': self.eta or '',
            'cpt': self.cpt or '',
            'cpt_datetime': self.cpt_datetime or '',
            'horario_saida': self.horario_saida or '',
            'usuario_liberacao': self.usuario_liberacao or '',
            'usuario_atribuicao': self.usuario_atribuicao or '',
            'checklist_feito': bool(self.checklist_feito),
            'checklist_usuario': self.checklist_usuario or '',
            'checklist_data_hora': self.checklist_data_hora or '',
            'checklist_obs': self.checklist_obs or '',
            'data_registro': self.data_registro.strftime('%d/%m/%Y %H:%M:%S') if self.data_registro else ''
        }

class HistoricoEntrada(db.Model):
    __tablename__ = 'historico_entradas'
    id = db.Column(db.Integer, primary_key=True)
    doca_numero = db.Column(db.Integer, nullable=False)
    tipo = db.Column(db.String(10), nullable=False)
    nome = db.Column(db.String(100), nullable=True, default='')
    regiao = db.Column(db.String(100), nullable=True, default='')
    placa = db.Column(db.String(20), nullable=True, default='')
    chegada = db.Column(db.String(20), nullable=True, default='')
    eta = db.Column(db.String(20), nullable=True, default='')
    cpt = db.Column(db.String(50), nullable=True, default='')
    cpt_datetime = db.Column(db.String(50), nullable=True, default='')
    usuario_atribuicao = db.Column(db.String(50), nullable=True, default='')
    checklist_feito = db.Column(db.Boolean, default=False)
    checklist_usuario = db.Column(db.String(50), nullable=True, default='')
    checklist_data_hora = db.Column(db.String(50), nullable=True, default='')
    checklist_obs = db.Column(db.String(255), nullable=True, default='')
    data_registro = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'doca_numero': self.doca_numero,
            'tipo': self.tipo,
            'nome': self.nome or '',
            'regiao': self.regiao or '',
            'placa': self.placa or '',
            'chegada': self.chegada or '',
            'eta': self.eta or '',
            'cpt': self.cpt or '',
            'cpt_datetime': self.cpt_datetime or '',
            'usuario_atribuicao': self.usuario_atribuicao or '',
            'checklist_feito': bool(self.checklist_feito),
            'checklist_usuario': self.checklist_usuario or '',
            'checklist_data_hora': self.checklist_data_hora or '',
            'checklist_obs': self.checklist_obs or '',
            'data_registro': self.data_registro.strftime('%d/%m/%Y %H:%M:%S') if self.data_registro else ''
        }

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def salvar_motorista_cadastro(nome, placa, regiao):
    nome_limpo = (nome or '').strip().upper()
    placa_limpa = (placa or '').strip().upper()
    regiao_limpa = (regiao or '').strip().upper()

    if not placa_limpa or not nome_limpo:
        return

    motorista = Motorista.query.filter_by(placa=placa_limpa).first()
    if motorista:
        motorista.nome = nome_limpo
        if regiao_limpa:
            motorista.regiao = regiao_limpa
        motorista.atualizado_em = datetime.utcnow()
    else:
        novo_motorista = Motorista(
            nome=nome_limpo,
            placa=placa_limpa,
            regiao=regiao_limpa,
            atualizado_em=datetime.utcnow()
        )
        db.session.add(novo_motorista)

def normalizar_cpf(cpf_str):
    return ''.join(ch for ch in str(cpf_str or '') if ch.isdigit())

def limpar_historicos_antigos():
    limite = datetime.utcnow() - timedelta(days=60)
    HistoricoDoca.query.filter(HistoricoDoca.data_registro < limite).delete()
    HistoricoEntrada.query.filter(HistoricoEntrada.data_registro < limite).delete()
    db.session.commit()

def init_db():
    with app.app_context():
        db.create_all()
        
        inspector = inspect(db.engine)
        if inspector.has_table("docas"):
            columns = [c['name'] for c in inspector.get_columns("docas")]
            with db.engine.begin() as conn:
                if 'nome' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN nome VARCHAR(100) DEFAULT ''"))
                if 'regiao' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN regiao VARCHAR(100) DEFAULT ''"))
                if 'chegada' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN chegada VARCHAR(20) DEFAULT ''"))
                if 'eta' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN eta VARCHAR(20) DEFAULT ''"))
                if 'cpt' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN cpt VARCHAR(50) DEFAULT ''"))
                if 'cpt_datetime' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN cpt_datetime VARCHAR(50) DEFAULT ''"))
                if 'usuario_atribuicao' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN usuario_atribuicao VARCHAR(50) DEFAULT ''"))
                if 'checklist_feito' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN checklist_feito BOOLEAN DEFAULT FALSE"))
                if 'checklist_usuario' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN checklist_usuario VARCHAR(50) DEFAULT ''"))
                if 'checklist_data_hora' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN checklist_data_hora VARCHAR(50) DEFAULT ''"))
                if 'checklist_obs' not in columns:
                    conn.execute(text("ALTER TABLE docas ADD COLUMN checklist_obs VARCHAR(255) DEFAULT ''"))

        if inspector.has_table("historico_docas"):
            h_columns = [c['name'] for c in inspector.get_columns("historico_docas")]
            with db.engine.begin() as conn:
                if 'cpt_datetime' not in h_columns:
                    conn.execute(text("ALTER TABLE historico_docas ADD COLUMN cpt_datetime VARCHAR(50) DEFAULT ''"))
                if 'usuario_liberacao' not in h_columns:
                    conn.execute(text("ALTER TABLE historico_docas ADD COLUMN usuario_liberacao VARCHAR(50) DEFAULT ''"))
                if 'usuario_atribuicao' not in h_columns:
                    conn.execute(text("ALTER TABLE historico_docas ADD COLUMN usuario_atribuicao VARCHAR(50) DEFAULT ''"))
                if 'checklist_feito' not in h_columns:
                    conn.execute(text("ALTER TABLE historico_docas ADD COLUMN checklist_feito BOOLEAN DEFAULT FALSE"))
                if 'checklist_usuario' not in h_columns:
                    conn.execute(text("ALTER TABLE historico_docas ADD COLUMN checklist_usuario VARCHAR(50) DEFAULT ''"))
                if 'checklist_data_hora' not in h_columns:
                    conn.execute(text("ALTER TABLE historico_docas ADD COLUMN checklist_data_hora VARCHAR(50) DEFAULT ''"))
                if 'checklist_obs' not in h_columns:
                    conn.execute(text("ALTER TABLE historico_docas ADD COLUMN checklist_obs VARCHAR(255) DEFAULT ''"))

        if inspector.has_table("historico_entradas"):
            e_columns = [c['name'] for c in inspector.get_columns("historico_entradas")]
            with db.engine.begin() as conn:
                if 'cpt_datetime' not in e_columns:
                    conn.execute(text("ALTER TABLE historico_entradas ADD COLUMN cpt_datetime VARCHAR(50) DEFAULT ''"))
                if 'usuario_atribuicao' not in e_columns:
                    conn.execute(text("ALTER TABLE historico_entradas ADD COLUMN usuario_atribuicao VARCHAR(50) DEFAULT ''"))
                if 'checklist_feito' not in e_columns:
                    conn.execute(text("ALTER TABLE historico_entradas ADD COLUMN checklist_feito BOOLEAN DEFAULT FALSE"))
                if 'checklist_usuario' not in e_columns:
                    conn.execute(text("ALTER TABLE historico_entradas ADD COLUMN checklist_usuario VARCHAR(50) DEFAULT ''"))
                if 'checklist_data_hora' not in e_columns:
                    conn.execute(text("ALTER TABLE historico_entradas ADD COLUMN checklist_data_hora VARCHAR(50) DEFAULT ''"))
                if 'checklist_obs' not in e_columns:
                    conn.execute(text("ALTER TABLE historico_entradas ADD COLUMN checklist_obs VARCHAR(255) DEFAULT ''"))

        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            hashed_pwd = generate_password_hash('admin')
            admin = User(username='admin', password_hash=hashed_pwd, is_admin=True, is_approved=True)
            db.session.add(admin)
            db.session.commit()

        if Doca.query.count() == 0:
            for num in range(1, 41):
                tipo_doca = 'HUB' if 1 <= num <= 16 else 'SOC'
                doca = Doca(numero=num, tipo=tipo_doca, status='LIVRE', placa='', regiao='')
                db.session.add(doca)
            db.session.commit()

@app.route('/')
def index():
    q = request.args.get('q', '').strip().upper()
    query = Doca.query
    
    if q:
        query = query.filter(
            or_(
                Doca.placa.ilike(f'%{q}%'),
                Doca.nome.ilike(f'%{q}%'),
                Doca.regiao.ilike(f'%{q}%'),
                Doca.cpt.ilike(f'%{q}%'),
                Doca.numero.cast(db.String).ilike(f'%{q}%')
            )
        )
    
    docas = query.order_by(Doca.numero.asc()).all()
    todas_docas = Doca.query.all()
    hub_count = sum(1 for d in todas_docas if d.tipo == 'HUB')
    soc_count = sum(1 for d in todas_docas if d.tipo == 'SOC')
    ocupadas_count = sum(1 for d in todas_docas if d.status == 'OCUPADA')
    livres_count = sum(1 for d in todas_docas if d.status == 'LIVRE')
    
    return render_template(
        'index.html', 
        docas=docas, 
        total=len(todas_docas),
        hub_count=hub_count,
        soc_count=soc_count,
        ocupadas=ocupadas_count,
        livres=livres_count,
        termo_busca=q
    )

@app.route('/outbound')
@login_required
def outbound_page():
    docas_ocupadas = Doca.query.filter_by(status='OCUPADA').order_by(Doca.numero.asc()).all()
    return render_template('outbound.html', docas=docas_ocupadas)

@app.route('/liberacao-plg')
@login_required
def liberacao_plg_page():
    try:
        db.create_all()
        registros = LiberacaoPlg.query.order_by(LiberacaoPlg.atualizado_em.desc()).limit(30).all()
    except Exception as e:
        db.session.rollback()
        print(f"Erro ao carregar liberacoes_plg: {e}")
        registros = []
    return render_template('liberacao_plg.html', registros=registros)

@app.route('/api/liberacao-plg/salvar', methods=['POST'])
@login_required
def api_salvar_liberacao_plg():
    data = request.get_json() or {}
    nome_limpo = str(data.get('nome', '') or '').strip().upper()
    cpf_limpo = normalizar_cpf(data.get('cpf', ''))

    if not nome_limpo or not cpf_limpo:
        return jsonify({'success': False, 'error': 'Nome e CPF são obrigatórios.'}), 400

    registro = LiberacaoPlg.query.filter_by(cpf=cpf_limpo).first()
    if registro:
        registro.nome = nome_limpo
        registro.atualizado_em = datetime.utcnow()
    else:
        registro = LiberacaoPlg(
            nome=nome_limpo,
            cpf=cpf_limpo,
            atualizado_em=datetime.utcnow()
        )
        db.session.add(registro)

    db.session.commit()
    return jsonify({'success': True, 'registro': registro.to_dict()})

@app.route('/api/liberacao-plg/buscar')
@login_required
def api_buscar_liberacao_plg():
    termo = str(request.args.get('q', '') or '').strip().upper()
    if len(termo) < 2:
        return jsonify([])

    digitos_cpf = normalizar_cpf(termo)
    filtros = [LiberacaoPlg.nome.ilike(f'%{termo}%')]
    if len(digitos_cpf) >= 2:
        filtros.append(LiberacaoPlg.cpf.ilike(f'%{digitos_cpf}%'))

    resultados = (
        LiberacaoPlg.query
        .filter(or_(*filtros))
        .order_by(LiberacaoPlg.atualizado_em.desc())
        .limit(10)
        .all()
    )
    return jsonify([r.to_dict() for r in resultados])

@app.route('/checklist')
@login_required
def checklist_page():
    docas_ocupadas = Doca.query.filter_by(status='OCUPADA').order_by(Doca.numero.asc()).all()
    historico_recente = HistoricoDoca.query.order_by(HistoricoDoca.data_registro.desc()).limit(100).all()

    itens = []
    for d in docas_ocupadas:
        itens.append({
            'origem': 'NO PÁTIO (OCUPADA)',
            'doca_numero': d.numero,
            'tipo': d.tipo,
            'placa': d.placa or '',
            'nome': d.nome or '',
            'regiao': d.regiao or '',
            'chegada': d.chegada or '',
            'eta': d.eta or '',
            'cpt': d.cpt or '',
            'usuario_atribuicao': d.usuario_atribuicao or '',
            'checklist_feito': bool(d.checklist_feito),
            'checklist_usuario': d.checklist_usuario or '',
            'checklist_data_hora': d.checklist_data_hora or '',
            'checklist_obs': d.checklist_obs or ''
        })

    for h in historico_recente:
        itens.append({
            'origem': 'HISTÓRICO / SAÍDA',
            'doca_numero': h.doca_numero,
            'tipo': h.tipo,
            'placa': h.placa or '',
            'nome': h.nome or '',
            'regiao': h.regiao or '',
            'chegada': h.chegada or '',
            'eta': h.eta or '',
            'cpt': h.cpt or '',
            'usuario_atribuicao': h.usuario_atribuicao or '',
            'checklist_feito': bool(h.checklist_feito),
            'checklist_usuario': h.checklist_usuario or '',
            'checklist_data_hora': h.checklist_data_hora or '',
            'checklist_obs': h.checklist_obs or ''
        })

    return render_template('checklist.html', itens=itens)

@app.route('/api/doca/<int:numero>/update', methods=['POST'])
@login_required
def api_update_doca(numero):
    doca = Doca.query.filter_by(numero=numero).first_or_404()
    data = request.get_json() or {}
    
    novo_status = data.get('status')
    acao = data.get('acao', 'status')

    if acao == 'trocar_doca':
        destino_num = int(data.get('doca_destino', 0) or 0)
        if destino_num == doca.numero or destino_num <= 0:
            return jsonify({'success': False, 'error': 'Selecione uma doca destino diferente.'}), 400

        doca_destino = Doca.query.filter_by(numero=destino_num).first()
        if not doca_destino:
            return jsonify({'success': False, 'error': 'Doca destino não encontrada.'}), 404

        if doca_destino.status == 'INOPERANTE':
            return jsonify({'success': False, 'error': 'A doca destino está inoperante.'}), 400

        if doca_destino.status == 'OCUPADA' and not data.get('forcar_troca', False):
            return jsonify({'success': False, 'error': f'A Doca {destino_num} já está ocupada.'}), 409

        doca_destino.status = 'OCUPADA'
        doca_destino.nome = doca.nome or ''
        doca_destino.regiao = doca.regiao or ''
        doca_destino.placa = doca.placa or ''
        doca_destino.chegada = doca.chegada or ''
        doca_destino.eta = doca.eta or ''
        doca_destino.cpt = doca.cpt or ''
        doca_destino.cpt_datetime = doca.cpt_datetime or ''
        doca_destino.usuario_atribuicao = doca.usuario_atribuicao or current_user.username
        doca_destino.checklist_feito = bool(doca.checklist_feito)
        doca_destino.checklist_usuario = doca.checklist_usuario or ''
        doca_destino.checklist_data_hora = doca.checklist_data_hora or ''
        doca_destino.checklist_obs = doca.checklist_obs or ''

        doca.status = 'LIVRE'
        doca.nome = ''
        doca.regiao = ''
        doca.placa = ''
        doca.chegada = ''
        doca.eta = ''
        doca.cpt = ''
        doca.cpt_datetime = ''
        doca.usuario_atribuicao = ''
        doca.checklist_feito = False
        doca.checklist_usuario = ''
        doca.checklist_data_hora = ''
        doca.checklist_obs = ''

        db.session.commit()
        return jsonify({
            'success': True,
            'doca': doca.to_dict(),
            'doca_destino': doca_destino.to_dict()
        })

    if acao == 'editar' and doca.status == 'OCUPADA':
        val_nome = data.get('nome', '')
        val_regiao = data.get('regiao', '')
        val_placa = data.get('placa', '')
        val_chegada = data.get('chegada', '')
        val_eta = data.get('eta', '')
        val_cpt = data.get('cpt', '')
        val_cpt_datetime = data.get('cpt_datetime', '')

        doca.nome = val_nome.strip().upper() if isinstance(val_nome, str) else str(val_nome).strip().upper()
        doca.regiao = val_regiao.strip().upper() if isinstance(val_regiao, str) else str(val_regiao).strip().upper()
        doca.placa = val_placa.strip().upper() if isinstance(val_placa, str) else str(val_placa).strip().upper()
        doca.chegada = val_chegada.strip() if isinstance(val_chegada, str) else str(val_chegada).strip()
        doca.eta = val_eta.strip() if isinstance(val_eta, str) else str(val_eta).strip()
        doca.cpt = val_cpt.strip().upper() if isinstance(val_cpt, str) else str(val_cpt).strip().upper()
        doca.cpt_datetime = val_cpt_datetime.strip() if isinstance(val_cpt_datetime, str) else str(val_cpt_datetime).strip()

        salvar_motorista_cadastro(doca.nome, doca.placa, doca.regiao)

    elif novo_status in ['LIVRE', 'OCUPADA', 'INOPERANTE']:
        if novo_status == 'LIVRE' and doca.status == 'OCUPADA':
            horario_saida_agora = (datetime.utcnow() - timedelta(hours=3)).strftime('%H:%M:%S')
            hist = HistoricoDoca(
                doca_numero=doca.numero,
                tipo=doca.tipo,
                nome=doca.nome,
                regiao=doca.regiao,
                placa=doca.placa,
                chegada=doca.chegada,
                eta=doca.eta,
                cpt=doca.cpt,
                cpt_datetime=doca.cpt_datetime,
                horario_saida=horario_saida_agora,
                usuario_liberacao=current_user.username,
                usuario_atribuicao=doca.usuario_atribuicao,
                checklist_feito=bool(doca.checklist_feito),
                checklist_usuario=doca.checklist_usuario or '',
                checklist_data_hora=doca.checklist_data_hora or '',
                checklist_obs=doca.checklist_obs or '',
                data_registro=datetime.utcnow()
            )
            db.session.add(hist)

            doca.nome = ''
            doca.regiao = ''
            doca.placa = ''
            doca.chegada = ''
            doca.eta = ''
            doca.cpt = ''
            doca.cpt_datetime = ''
            doca.usuario_atribuicao = ''
            doca.checklist_feito = False
            doca.checklist_usuario = ''
            doca.checklist_data_hora = ''
            doca.checklist_obs = ''

        elif novo_status == 'INOPERANTE':
            if doca.status == 'OCUPADA':
                horario_saida_agora = (datetime.utcnow() - timedelta(hours=3)).strftime('%H:%M:%S')
                hist = HistoricoDoca(
                    doca_numero=doca.numero,
                    tipo=doca.tipo,
                    nome=doca.nome,
                    regiao=doca.regiao,
                    placa=doca.placa,
                    chegada=doca.chegada,
                    eta=doca.eta,
                    cpt=doca.cpt,
                    cpt_datetime=doca.cpt_datetime,
                    horario_saida=horario_saida_agora,
                    usuario_liberacao=current_user.username,
                    usuario_atribuicao=doca.usuario_atribuicao,
                    checklist_feito=bool(doca.checklist_feito),
                    checklist_usuario=doca.checklist_usuario or '',
                    checklist_data_hora=doca.checklist_data_hora or '',
                    checklist_obs=doca.checklist_obs or '',
                    data_registro=datetime.utcnow()
                )
                db.session.add(hist)

            doca.nome = ''
            doca.regiao = ''
            doca.placa = ''
            doca.chegada = ''
            doca.eta = ''
            doca.cpt = ''
            doca.cpt_datetime = ''
            doca.usuario_atribuicao = ''
            doca.checklist_feito = False
            doca.checklist_usuario = ''
            doca.checklist_data_hora = ''
            doca.checklist_obs = ''

        elif novo_status == 'OCUPADA':
            val_nome = data.get('nome', '')
            val_regiao = data.get('regiao', '')
            val_placa = data.get('placa', '')
            val_chegada = data.get('chegada', '')
            val_eta = data.get('eta', '')
            val_cpt = data.get('cpt', '')
            val_cpt_datetime = data.get('cpt_datetime', '')

            doca.nome = val_nome.strip().upper() if isinstance(val_nome, str) else str(val_nome).strip().upper()
            doca.regiao = val_regiao.strip().upper() if isinstance(val_regiao, str) else str(val_regiao).strip().upper()
            doca.placa = val_placa.strip().upper() if isinstance(val_placa, str) else str(val_placa).strip().upper()
            doca.chegada = val_chegada.strip() if isinstance(val_chegada, str) else str(val_chegada).strip()
            doca.eta = val_eta.strip() if isinstance(val_eta, str) else str(val_eta).strip()
            doca.cpt = val_cpt.strip().upper() if isinstance(val_cpt, str) else str(val_cpt).strip().upper()
            doca.cpt_datetime = val_cpt_datetime.strip() if isinstance(val_cpt_datetime, str) else str(val_cpt_datetime).strip()
            
            usuario_atual = current_user.username
            doca.usuario_atribuicao = usuario_atual
            doca.checklist_feito = False
            doca.checklist_usuario = ''
            doca.checklist_data_hora = ''
            doca.checklist_obs = ''

            salvar_motorista_cadastro(doca.nome, doca.placa, doca.regiao)

            hist_entrada = HistoricoEntrada(
                doca_numero=doca.numero,
                tipo=doca.tipo,
                nome=doca.nome,
                regiao=doca.regiao,
                placa=doca.placa,
                chegada=doca.chegada,
                eta=doca.eta,
                cpt=doca.cpt,
                cpt_datetime=doca.cpt_datetime,
                usuario_atribuicao=usuario_atual,
                checklist_feito=False,
                checklist_usuario='',
                checklist_data_hora='',
                checklist_obs='',
                data_registro=datetime.utcnow()
            )
            db.session.add(hist_entrada)

        doca.status = novo_status

    db.session.commit()
    return jsonify({'success': True, 'doca': doca.to_dict()})

@app.route('/api/motoristas/buscar')
@login_required
def buscar_motoristas():
    termo = (request.args.get('q') or '').strip().upper()
    if len(termo) < 2:
        return jsonify([])

    resultados = (
        Motorista.query
        .filter(
            or_(
                Motorista.nome.ilike(f'%{termo}%'),
                Motorista.placa.ilike(f'%{termo}%')
            )
        )
        .order_by(Motorista.atualizado_em.desc())
        .limit(10)
        .all()
    )
    return jsonify([m.to_dict() for m in resultados])

@app.route('/graficos')
@login_required
def graficos_page():
    return render_template('graficos.html')

@app.route('/api/graficos/dados')
@login_required
def api_graficos_dados():
    periodo = request.args.get('periodo', 'dia')
    turno = request.args.get('turno', 'geral')
    agora = datetime.utcnow() - timedelta(hours=3)

    if periodo == 'semana':
        inicio = agora - timedelta(days=7)
    elif periodo == 'mes':
        inicio = agora - timedelta(days=30)
    else:
        inicio = datetime(agora.year, agora.month, agora.day, 0, 0, 0)

    registros = HistoricoDoca.query.filter(
        HistoricoDoca.data_registro >= inicio
    ).all()

    docas_atuais_ocupadas = Doca.query.filter_by(status='OCUPADA').all()

    hub_count = sum(1 for r in registros if r.tipo == 'HUB')
    soc_count = sum(1 for r in registros if r.tipo == 'SOC')

    cpt_no_prazo = 0
    cpt_fora_prazo = 0
    tempos_hub = []
    tempos_soc = []
    
    pico_horas = {i: 0 for i in range(24)}
    operadores_atribuicao = {}
    operadores_liberacao = {}
    regioes = {}

    checklist_feitos = 0
    checklist_pendentes = 0
    checklist_por_usuario = {}
    veiculos_checklist_feitos = []

    for r in registros:
        if r.checklist_feito:
            checklist_feitos += 1
            op_chk = r.checklist_usuario if r.checklist_usuario else (r.usuario_atribuicao or 'SISTEMA')
            checklist_por_usuario[op_chk] = checklist_por_usuario.get(op_chk, 0) + 1
            veiculos_checklist_feitos.append(
                f"{r.placa or 'S/P'} - {r.nome or 'S/N'} (Doca {r.doca_numero} | {op_chk})"
            )
        else:
            checklist_pendentes += 1

        if r.cpt_datetime and r.horario_saida:
            try:
                alvo_cpt = datetime.fromisoformat(r.cpt_datetime)
                data_reg = r.data_registro - timedelta(hours=3)
                partes_saida = r.horario_saida.split(':')
                dt_saida = datetime(data_reg.year, data_reg.month, data_reg.day, int(partes_saida[0]), int(partes_saida[1]), int(partes_saida[2]))
                if dt_saida > alvo_cpt:
                    cpt_fora_prazo += 1
                else:
                    cpt_no_prazo += 1
            except Exception:
                cpt_no_prazo += 1
        else:
            cpt_no_prazo += 1

        if r.chegada and r.horario_saida:
            try:
                p_ent = [int(x) for x in r.chegada.split(':')]
                p_sai = [int(x) for x in r.horario_saida.split(':')]
                min_ent = p_ent[0] * 60 + p_ent[1]
                min_sai = p_sai[0] * 60 + p_sai[1]
                if min_sai < min_ent:
                    min_sai += 24 * 60
                duracao = min_sai - min_ent
                if duracao >= 0:
                    if r.tipo == 'HUB':
                        tempos_hub.append(duracao)
                    else:
                        tempos_soc.append(duracao)
                    
                    hora_chegada = p_ent[0]
                    minuto_chegada = p_ent[1]
                    total_min_chegada = hora_chegada * 60 + minuto_chegada
                    
                    incluir_no_turno = False
                    if turno == 'geral':
                        incluir_no_turno = True
                    elif turno == 't1':
                        if 325 <= total_min_chegada < 840:
                            incluir_no_turno = True
                    elif turno == 't2':
                        if 840 <= total_min_chegada < 1260:
                            incluir_no_turno = True
                    elif turno == 't3':
                        if total_min_chegada >= 1260 or total_min_chegada < 355:
                            incluir_no_turno = True

                    if incluir_no_turno:
                        pico_horas[hora_chegada] += 1
            except Exception:
                pass

        op_atrib = r.usuario_atribuicao if r.usuario_atribuicao else 'SISTEMA'
        operadores_atribuicao[op_atrib] = operadores_atribuicao.get(op_atrib, 0) + 1

        op_lib = r.usuario_liberacao if r.usuario_liberacao else 'SISTEMA'
        operadores_liberacao[op_lib] = operadores_liberacao.get(op_lib, 0) + 1

        reg = r.regiao if r.regiao else 'NÃO INFORMADA'
        regioes[reg] = regioes.get(reg, 0) + 1

    for d in docas_atuais_ocupadas:
        if d.checklist_feito:
            checklist_feitos += 1
            op_chk = d.checklist_usuario if d.checklist_usuario else (d.usuario_atribuicao or 'SISTEMA')
            checklist_por_usuario[op_chk] = checklist_por_usuario.get(op_chk, 0) + 1
            veiculos_checklist_feitos.append(
                f"{d.placa or 'S/P'} - {d.nome or 'S/N'} (Doca {d.numero} | {op_chk})"
            )
        else:
            checklist_pendentes += 1

    todos_tempos = tempos_hub + tempos_soc
    avg_tempo = sum(todos_tempos) / len(todos_tempos) if todos_tempos else 0
    avg_hub = sum(tempos_hub) / len(tempos_hub) if tempos_hub else 0
    avg_soc = sum(tempos_soc) / len(tempos_soc) if tempos_soc else 0

    rapido = sum(1 for t in todos_tempos if t <= 60)
    medio = sum(1 for t in todos_tempos if 60 < t <= 120)
    lento = sum(1 for t in todos_tempos if t > 120)

    top_regioes = sorted(regioes.items(), key=lambda x: x[1], reverse=True)
    top_chk_usuarios = sorted(checklist_por_usuario.items(), key=lambda x: x[1], reverse=True)

    return jsonify({
        'total_operacoes': len(registros),
        'tempo_medio_minutos': round(avg_tempo, 1),
        'setores': {'HUB': hub_count, 'SOC': soc_count},
        'cpt': {'no_prazo': cpt_no_prazo, 'fora_prazo': cpt_fora_prazo},
        'velocidade': {'ate_1h': rapido, 'de_1h_2h': medio, 'acima_2h': lento},
        'tempo_setor': {'HUB': round(avg_hub, 1), 'SOC': round(avg_soc, 1)},
        'pico_horas': {
            'labels': [f"{h:02d}:00" for h in range(24)],
            'data': [pico_horas[h] for h in range(24)]
        },
        'atribuicoes': {
            'labels': list(operadores_atribuicao.keys()),
            'data': list(operadores_atribuicao.values())
        },
        'operadores': {
            'labels': list(operadores_liberacao.keys()),
            'data': list(operadores_liberacao.values())
        },
        'regioes': {
            'labels': [item[0] for item in top_regioes],
            'data': [item[1] for item in top_regioes]
        },
        'checklist': {
            'feitos': checklist_feitos,
            'pendentes': checklist_pendentes,
            'usuarios_labels': [item[0] for item in top_chk_usuarios],
            'usuarios_data': [item[1] for item in top_chk_usuarios],
            'veiculos_feitos': veiculos_checklist_feitos
        }
    })

@app.route('/historico-entradas')
@login_required
def historico_entradas_page():
    limpar_historicos_antigos()
    data_sel = request.args.get('data', (datetime.utcnow() - timedelta(hours=3)).strftime('%Y-%m-%d'))
    
    try:
        data_obj = datetime.strptime(data_sel, '%Y-%m-%d')
    except ValueError:
        data_obj = datetime.utcnow() - timedelta(hours=3)

    inicio_dia = datetime(data_obj.year, data_obj.month, data_obj.day, 0, 0, 0) + timedelta(hours=3)
    fim_dia = datetime(data_obj.year, data_obj.month, data_obj.day, 23, 59, 59) + timedelta(hours=3)

    registros = HistoricoEntrada.query.filter(
        HistoricoEntrada.data_registro >= inicio_dia,
        HistoricoEntrada.data_registro <= fim_dia
    ).order_by(HistoricoEntrada.data_registro.desc()).all()

    return render_template('historico_entradas.html', registros=registros, data_selecionada=data_sel)

@app.route('/historico-entradas/exportar/<formato>')
@login_required
def exportar_historico_entradas(formato):
    limpar_historicos_antigos()
    data_sel = request.args.get('data', (datetime.utcnow() - timedelta(hours=3)).strftime('%Y-%m-%d'))
    try:
        data_obj = datetime.strptime(data_sel, '%Y-%m-%d')
    except ValueError:
        data_obj = datetime.utcnow() - timedelta(hours=3)

    inicio_dia = datetime(data_obj.year, data_obj.month, data_obj.day, 0, 0, 0) + timedelta(hours=3)
    fim_dia = datetime(data_obj.year, data_obj.month, data_obj.day, 23, 59, 59) + timedelta(hours=3)

    registros = HistoricoEntrada.query.filter(
        HistoricoEntrada.data_registro >= inicio_dia,
        HistoricoEntrada.data_registro <= fim_dia
    ).order_by(HistoricoEntrada.data_registro.asc()).all()

    filename = f"historico_entradas_{data_sel}.{formato}"

    if formato == 'txt':
        conteudo = f"=== HISTÓRICO DE ENTRADAS DE DOCAS - {data_sel} ===\n\n"
        for r in registros:
            conteudo += (
                f"DOCA: {r.doca_numero} ({r.tipo})\n"
                f"PLACA: {r.placa or 'NÃO INFORMADA'} | NOME: {r.nome or 'NÃO INFORMADO'}\n"
                f"REGIÃO: {r.regiao or 'NÃO INFORMADA'} | CPT: {r.cpt or 'NÃO INFORMADO'}\n"
                f"CHEGADA: {r.chegada or 'NÃO INFORMADA'} | ETA: {r.eta or 'NÃO INFORMADO'}\n"
                f"ATRIBUÍDO POR: {r.usuario_atribuicao or 'N/A'}\n"
                f"CHECKLIST: {'FEITO' if r.checklist_feito else 'PENDENTE'}\n"
                f"REGISTRADO EM: {r.data_registro.strftime('%d/%m/%Y %H:%M:%S')}\n"
                f"--------------------------------------------------\n"
            )
        buffer = BytesIO()
        buffer.write(conteudo.encode('utf-8'))
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name=filename, mimetype='text/plain')

    elif formato == 'pdf':
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas

        buffer = BytesIO()
        p = canvas.Canvas(buffer, pagesize=letter)
        y = 750
        p.setFont("Helvetica-Bold", 14)
        p.drawString(50, y, f"Relatorio de Historico de Entradas - {data_sel}")
        y -= 30
        p.setFont("Helvetica", 10)

        for r in registros:
            if y < 80:
                p.showPage()
                y = 750
                p.setFont("Helvetica", 10)

            texto = f"Doca {r.doca_numero} ({r.tipo}) - Placa: {r.placa or 'N/A'} | Atrib por: {r.usuario_atribuicao or 'N/A'}"
            detalhe = f"Regiao: {r.regiao or 'N/A'} | Chegada: {r.chegada or 'N/A'} | CPT: {r.cpt or 'N/A'}"
            
            p.drawString(50, y, texto)
            y -= 15
            p.drawString(50, y, detalhe)
            y -= 20

        p.showPage()
        p.save()
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')

    return redirect(url_for('historico_entradas_page'))

@app.route('/historico')
@login_required
def historico_page():
    limpar_historicos_antigos()
    data_sel = request.args.get('data', (datetime.utcnow() - timedelta(hours=3)).strftime('%Y-%m-%d'))
    
    try:
        data_obj = datetime.strptime(data_sel, '%Y-%m-%d')
    except ValueError:
        data_obj = datetime.utcnow() - timedelta(hours=3)

    inicio_dia = datetime(data_obj.year, data_obj.month, data_obj.day, 0, 0, 0) + timedelta(hours=3)
    fim_dia = datetime(data_obj.year, data_obj.month, data_obj.day, 23, 59, 59) + timedelta(hours=3)

    registros = HistoricoDoca.query.filter(
        HistoricoDoca.data_registro >= inicio_dia,
        HistoricoDoca.data_registro <= fim_dia
    ).order_by(HistoricoDoca.data_registro.desc()).all()

    return render_template('historico.html', registros=registros, data_selecionada=data_sel)

@app.route('/historico/exportar/<formato>')
@login_required
def exportar_historico(formato):
    limpar_historicos_antigos()
    data_sel = request.args.get('data', (datetime.utcnow() - timedelta(hours=3)).strftime('%Y-%m-%d'))
    try:
        data_obj = datetime.strptime(data_sel, '%Y-%m-%d')
    except ValueError:
        data_obj = datetime.utcnow() - timedelta(hours=3)

    inicio_dia = datetime(data_obj.year, data_obj.month, data_obj.day, 0, 0, 0) + timedelta(hours=3)
    fim_dia = datetime(data_obj.year, data_obj.month, data_obj.day, 23, 59, 59) + timedelta(hours=3)

    registros = HistoricoDoca.query.filter(
        HistoricoDoca.data_registro >= inicio_dia,
        HistoricoDoca.data_registro <= fim_dia
    ).order_by(HistoricoDoca.data_registro.asc()).all()

    filename = f"historico_saidas_{data_sel}.{formato}"

    if formato == 'txt':
        conteudo = f"=== HISTÓRICO DE SAÍDAS DE DOCAS - {data_sel} ===\n\n"
        for r in registros:
            conteudo += (
                f"DOCA: {r.doca_numero} ({r.tipo})\n"
                f"PLACA: {r.placa or 'NÃO INFORMADA'} | NOME: {r.nome or 'NÃO INFORMADO'}\n"
                f"REGIÃO: {r.regiao or 'NÃO INFORMADA'} | CPT: {r.cpt or 'NÃO INFORMADO'}\n"
                f"CHEGADA: {r.chegada or 'NÃO INFORMADA'} | ETA: {r.eta or 'NÃO INFORMADO'}\n"
                f"SAÍDA: {r.horario_saida or 'NÃO INFORMADO'} | LIBERADO POR: {r.usuario_liberacao or 'N/A'}\n"
                f"CHECKLIST: {'FEITO POR ' + (r.checklist_usuario or 'N/A') if r.checklist_feito else 'NÃO FEITO'}\n"
                f"REGISTRADO EM: {r.data_registro.strftime('%d/%m/%Y %H:%M:%S')}\n"
                f"--------------------------------------------------\n"
            )
        buffer = BytesIO()
        buffer.write(conteudo.encode('utf-8'))
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name=filename, mimetype='text/plain')

    elif formato == 'pdf':
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas

        buffer = BytesIO()
        p = canvas.Canvas(buffer, pagesize=letter)
        y = 750
        p.setFont("Helvetica-Bold", 14)
        p.drawString(50, y, f"Relatorio de Historico de Saidas - {data_sel}")
        y -= 30
        p.setFont("Helvetica", 10)

        for r in registros:
            if y < 80:
                p.showPage()
                y = 750
                p.setFont("Helvetica", 10)

            texto = f"Doca {r.doca_numero} ({r.tipo}) - Placa: {r.placa or 'N/A'} | Saida: {r.horario_saida or 'N/A'}"
            detalhe = f"Regiao: {r.regiao or 'N/A'} | Lib por: {r.usuario_liberacao or 'N/A'} | CPT: {r.cpt or 'N/A'}"
            
            p.drawString(50, y, texto)
            y -= 15
            p.drawString(50, y, detalhe)
            y -= 20

        p.showPage()
        p.save()
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')

    return redirect(url_for('historico_page'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            if not user.is_approved:
                flash('Sua conta está aguardando aprovação do administrador.', 'warning')
                return render_template('login.html')
                
            login_user(user)
            flash('Autenticado com sucesso!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Usuário ou senha inválidos.', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username').strip()
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Este nome de usuário já está cadastrado.', 'danger')
            return render_template('register.html')
            
        hashed_pwd = generate_password_hash(password)
        novo_usuario = User(username=username, password_hash=hashed_pwd, is_admin=False, is_approved=False)
        db.session.add(novo_usuario)
        db.session.commit()
        
        flash('Cadastro realizado com sucesso! Aguarde a aprovação do Administrador para acessar.', 'info')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sessão encerrada.', 'info')
    return redirect(url_for('index'))

@app.route('/admin/users')
@login_required
def admin_users():
    if not current_user.is_admin:
        flash('Acesso negado. Apenas administradores podem acessar esta página.', 'danger')
        return redirect(url_for('index'))
        
    users = User.query.order_by(User.id.asc()).all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/user/<int:user_id>/toggle-approval', methods=['POST'])
@login_required
def toggle_user_approval(user_id):
    if not current_user.is_admin:
        return jsonify({'error': 'Não autorizado'}), 403
        
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('Você não pode alterar seu próprio status.', 'warning')
        return redirect(url_for('admin_users'))
        
    user.is_approved = not user.is_approved
    db.session.commit()
    flash(f'Status de aprovação de {user.username} alterado.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/user/<int:user_id>/toggle-admin', methods=['POST'])
@login_required
def toggle_user_admin(user_id):
    if not current_user.is_admin:
        return jsonify({'error': 'Não autorizado'}), 403
        
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('Você não pode alterar seus próprios privilégios de admin.', 'warning')
        return redirect(url_for('admin_users'))
        
    user.is_admin = not user.is_admin
    db.session.commit()
    flash(f'Permissões de Admin de {user.username} alteradas.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/api/docas', methods=['GET'])
def api_get_docas():
    docas = Doca.query.order_by(Doca.numero.asc()).all()
    return jsonify([d.to_dict() for d in docas])

@app.route('/api/doca/<int:numero>/update', methods=['POST'])
@login_required
def api_update_doca(numero):
    doca = Doca.query.filter_by(numero=numero).first_or_404()
    data = request.get_json() or {}
    
    novo_status = data.get('status')
    Acao = data.get('acao', 'status')

    if Acao == 'editar' and doca.status == 'OCUPADA':
        val_nome = data.get('nome', '')
        val_regiao = data.get('regiao', '')
        val_placa = data.get('placa', '')
        val_chegada = data.get('chegada', '')
        val_eta = data.get('eta', '')
        val_cpt = data.get('cpt', '')
        val_cpt_datetime = data.get('cpt_datetime', '')

        doca.nome = val_nome.strip().upper() if isinstance(val_nome, str) else str(val_nome).strip().upper()
        doca.regiao = val_regiao.strip().upper() if isinstance(val_regiao, str) else str(val_regiao).strip().upper()
        doca.placa = val_placa.strip().upper() if isinstance(val_placa, str) else str(val_placa).strip().upper()
        doca.chegada = val_chegada.strip() if isinstance(val_chegada, str) else str(val_chegada).strip()
        doca.eta = val_eta.strip() if isinstance(val_eta, str) else str(val_eta).strip()
        doca.cpt = val_cpt.strip().upper() if isinstance(val_cpt, str) else str(val_cpt).strip().upper()
        doca.cpt_datetime = val_cpt_datetime.strip() if isinstance(val_cpt_datetime, str) else str(val_cpt_datetime).strip()

        salvar_motorista_cadastro(doca.nome, doca.placa, doca.regiao)

    elif novo_status in ['LIVRE', 'OCUPADA']:
        if novo_status == 'LIVRE' and doca.status == 'OCUPADA':
            horario_saida_agora = (datetime.utcnow() - timedelta(hours=3)).strftime('%H:%M:%S')
            hist = HistoricoDoca(
                doca_numero=doca.numero,
                tipo=doca.tipo,
                nome=doca.nome,
                regiao=doca.regiao,
                placa=doca.placa,
                chegada=doca.chegada,
                eta=doca.eta,
                cpt=doca.cpt,
                cpt_datetime=doca.cpt_datetime,
                horario_saida=horario_saida_agora,
                usuario_liberacao=current_user.username,
                usuario_atribuicao=doca.usuario_atribuicao,
                checklist_feito=bool(doca.checklist_feito),
                checklist_usuario=doca.checklist_usuario or '',
                checklist_data_hora=doca.checklist_data_hora or '',
                checklist_obs=doca.checklist_obs or '',
                data_registro=datetime.utcnow()
            )
            db.session.add(hist)

            doca.nome = ''
            doca.regiao = ''
            doca.placa = ''
            doca.chegada = ''
            doca.eta = ''
            doca.cpt = ''
            doca.cpt_datetime = ''
            doca.usuario_atribuicao = ''
            doca.checklist_feito = False
            doca.checklist_usuario = ''
            doca.checklist_data_hora = ''
            doca.checklist_obs = ''

        elif novo_status == 'OCUPADA':
            val_nome = data.get('nome', '')
            val_regiao = data.get('regiao', '')
            val_placa = data.get('placa', '')
            val_chegada = data.get('chegada', '')
            val_eta = data.get('eta', '')
            val_cpt = data.get('cpt', '')
            val_cpt_datetime = data.get('cpt_datetime', '')

            doca.nome = val_nome.strip().upper() if isinstance(val_nome, str) else str(val_nome).strip().upper()
            doca.regiao = val_regiao.strip().upper() if isinstance(val_regiao, str) else str(val_regiao).strip().upper()
            doca.placa = val_placa.strip().upper() if isinstance(val_placa, str) else str(val_placa).strip().upper()
            doca.chegada = val_chegada.strip() if isinstance(val_chegada, str) else str(val_chegada).strip()
            doca.eta = val_eta.strip() if isinstance(val_eta, str) else str(val_eta).strip()
            doca.cpt = val_cpt.strip().upper() if isinstance(val_cpt, str) else str(val_cpt).strip().upper()
            doca.cpt_datetime = val_cpt_datetime.strip() if isinstance(val_cpt_datetime, str) else str(val_cpt_datetime).strip()
            
            usuario_atual = current_user.username
            doca.usuario_atribuicao = usuario_atual
            doca.checklist_feito = False
            doca.checklist_usuario = ''
            doca.checklist_data_hora = ''
            doca.checklist_obs = ''

            salvar_motorista_cadastro(doca.nome, doca.placa, doca.regiao)

            hist_entrada = HistoricoEntrada(
                doca_numero=doca.numero,
                tipo=doca.tipo,
                nome=doca.nome,
                regiao=doca.regiao,
                placa=doca.placa,
                chegada=doca.chegada,
                eta=doca.eta,
                cpt=doca.cpt,
                cpt_datetime=doca.cpt_datetime,
                usuario_atribuicao=usuario_atual,
                checklist_feito=False,
                checklist_usuario='',
                checklist_data_hora='',
                checklist_obs='',
                data_registro=datetime.utcnow()
            )
            db.session.add(hist_entrada)

        doca.status = novo_status

    db.session.commit()
    return jsonify({'success': True, 'doca': doca.to_dict()})

init_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
