from flask import Flask, request, jsonify, render_template_string
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'estacionamento.db')


def criar_banco():
    """Kreye bank done estacionamento.db"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Tab pou machin ki nan parking la kounye a
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS veiculos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            placa TEXT NOT NULL,
            modelo TEXT,
            cor TEXT,
            entrada TEXT NOT NULL,
            saida TEXT,
            valor REAL DEFAULT 0,
            status TEXT DEFAULT 'estacionado'
        )
    ''')

    # Tab pou istwa (tout antre/sòti)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historico (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            placa TEXT NOT NULL,
            modelo TEXT,
            cor TEXT,
            entrada TEXT NOT NULL,
            saida TEXT,
            valor REAL,
            data_registro TEXT
        )
    ''')

    conn.commit()
    conn.close()
    print("✅ Bank done 'estacionamento.db' kreye avèk siksè!")
    print(f"📂 Chemen: {DB_FILE}")


def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


@app.route('/')
def index():
    return '''
    <h1>Sistema de Estacionamento</h1>
    <p>API prête. Use os endpoints abaixo:</p>
    <ul>
        <li>POST /entrada - Registrar entrada de veículo</li>
        <li>POST /saida - Registrar saída de veículo</li>
        <li>GET /veiculos - Listar veículos estacionados</li>
        <li>GET /historico - Ver histórico</li>
    </ul>
    '''


@app.route('/entrada', methods=['POST'])
def entrada():
    data = request.get_json()

    if not data or 'placa' not in data:
        return jsonify({'erro': 'Placa é obrigatória'}), 400

    placa = data['placa'].upper().strip()
    modelo = data.get('modelo', '')
    cor = data.get('cor', '')
    entrada = datetime.now().strftime('%d/%m/%Y %H:%M:%S')

    conn = get_db()
    cursor = conn.cursor()

    # Verifye si machin nan deja nan parking la
    cursor.execute("SELECT id FROM veiculos WHERE placa = ? AND status = 'estacionado'", (placa,))
    if cursor.fetchone():
        conn.close()
        return jsonify({'erro': 'Veículo já está estacionado'}), 400

    cursor.execute('''
        INSERT INTO veiculos (placa, modelo, cor, entrada, status)
        VALUES (?, ?, ?, ?, 'estacionado')
    ''', (placa, modelo, cor, entrada))

    conn.commit()
    conn.close()

    return jsonify({
        'mensagem': 'Entrada registrada com sucesso',
        'placa': placa,
        'entrada': entrada
    })


@app.route('/saida', methods=['POST'])
def saida():
    data = request.get_json()

    if not data or 'placa' not in data:
        return jsonify({'erro': 'Placa é obrigatória'}), 400

    placa = data['placa'].upper().strip()
    saida_hora = datetime.now().strftime('%d/%m/%Y %H:%M:%S')

    # Pri senp: R$ 5,00 pa lè (ou ka chanje)
    VALOR_POR_HORA = 5.0

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM veiculos WHERE placa = ? AND status = 'estacionado'", (placa,))
    veiculo = cursor.fetchone()

    if not veiculo:
        conn.close()
        return jsonify({'erro': 'Veículo não encontrado ou já saiu'}), 404

    # Kalkile tan ak pri
    entrada_dt = datetime.strptime(veiculo['entrada'], '%d/%m/%Y %H:%M:%S')
    saida_dt = datetime.strptime(saida_hora, '%d/%m/%Y %H:%M:%S')
    horas = max(1, (saida_dt - entrada_dt).total_seconds() / 3600)
    valor = round(horas * VALOR_POR_HORA, 2)

    # Mete nan istwa
    cursor.execute('''
        INSERT INTO historico (placa, modelo, cor, entrada, saida, valor, data_registro)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (veiculo['placa'], veiculo['modelo'], veiculo['cor'], 
          veiculo['entrada'], saida_hora, valor, saida_hora))

    # Update estati
    cursor.execute('''
        UPDATE veiculos 
        SET saida = ?, valor = ?, status = 'saiu'
        WHERE id = ?
    ''', (saida_hora, valor, veiculo['id']))

    conn.commit()
    conn.close()

    return jsonify({
        'mensagem': 'Saída registrada com sucesso',
        'placa': placa,
        'entrada': veiculo['entrada'],
        'saida': saida_hora,
        'valor': valor
    })


@app.route('/veiculos', methods=['GET'])
def listar_veiculos():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM veiculos WHERE status = 'estacionado' ORDER BY entrada DESC")
    veiculos = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(veiculos)


@app.route('/historico', methods=['GET'])
def historico():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM historico ORDER BY id DESC LIMIT 50")
    historico = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(historico)


if __name__ == '__main__':
    criar_banco()
    print("\n🚀 Servidor rodando em: http://127.0.0.1:5000")
    print("📂 Abra o arquivo estacionamento.db no DB Browser")
    app.run(debug=True, port=5000)
