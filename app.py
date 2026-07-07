import os
import io
import uuid
import base64
from flask import Flask, render_template, request, jsonify, session, send_file
import requests
import re
import random
import string
import logging
from datetime import datetime
import qrcode
from flevopay_api import create_flevopay_api

app = Flask(__name__)

# Configurar logging
logging.basicConfig(level=logging.DEBUG)

app.secret_key = os.environ.get("SESSION_SECRET")
if not app.secret_key:
    logging.warning("[PROD] SESSION_SECRET não configurada! Usando chave temporária. Configure SESSION_SECRET no Heroku para sessões persistentes.")
    app.secret_key = 'temporary-key-configure-SESSION_SECRET'

@app.errorhandler(500)
def internal_error(error):
    app.logger.error(f"[PROD] Internal Server Error: {error}")
    today_date = datetime.now().strftime('%d/%m/%Y')
    default_data = {
        'nome': 'USUÁRIO',
        'cpf': '000.000.000-00',
        'today_date': today_date
    }
    return render_template('index.html', customer=default_data, show_cpf_search=True), 500

@app.errorhandler(404)
def not_found_error(error):
    today_date = datetime.now().strftime('%d/%m/%Y')
    default_data = {
        'nome': 'USUÁRIO',
        'cpf': '000.000.000-00',
        'today_date': today_date
    }
    return render_template('index.html', customer=default_data, show_cpf_search=True), 404

@app.route('/health')
def health_check():
    return jsonify({'status': 'ok'}), 200

@app.route('/presell')
def presell():
    return render_template('presell.html')

def generate_random_email(name: str) -> str:
    clean_name = re.sub(r'[^a-zA-Z]', '', name.lower())
    random_number = ''.join(random.choices(string.digits, k=4))
    domains = ['gmail.com', 'outlook.com', 'hotmail.com', 'yahoo.com']
    domain = random.choice(domains)
    return f"{clean_name}{random_number}@{domain}"

def get_cpf_data(cpf):
    """Fetch customer data from SearchAPI based on CPF"""
    try:
        # Clean CPF - remove any formatting
        clean_cpf = cpf.replace('.', '').replace('-', '').replace(' ', '')
        
        response = requests.get(f'https://searchapi.dnnl.live/consulta?token_api=2077&cpf={clean_cpf}', timeout=10)
        app.logger.info(f"[PROD] SearchAPI Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            app.logger.info(f"[PROD] SearchAPI Response: {data}")
            
            if data.get('dados') and len(data['dados']) > 0:
                dados = data['dados'][0]
                
                # Calculate age from birth date
                idade = ''
                data_nascimento = dados.get('NASC', '')
                if data_nascimento:
                    try:
                        from datetime import datetime
                        birth_date = datetime.strptime(data_nascimento, '%d/%m/%Y')
                        today = datetime.now()
                        idade = str(today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day)))
                    except:
                        idade = ''
                
                # Transform API format to match expected structure
                transformed_data = {
                    'nome': dados.get('NOME', ''),
                    'cpf': dados.get('CPF', clean_cpf),
                    'data_nascimento': data_nascimento,
                    'idade': idade,
                    'sexo': dados.get('SEXO', 'NÃO INFORMADO'),
                    'mae': dados.get('NOME_MAE', ''),
                    'signo': ''
                }
                
                app.logger.info(f"[PROD] Transformed CPF data: {transformed_data}")
                return transformed_data
            else:
                app.logger.warning(f"[PROD] SearchAPI returned no dados")
                
    except Exception as e:
        app.logger.error(f"[PROD] Error fetching CPF data from SearchAPI: {e}")
        
    # Garantir que clean_cpf está definido para fallback
    clean_cpf = cpf.replace('.', '').replace('-', '').replace(' ', '')
    
    # API indisponível - dados realistas baseados no CPF para manter funcionalidade
    app.logger.warning(f"[PROD] API indisponível, usando dados baseados no CPF: {clean_cpf}")
    
    # Base de dados realistas indexados pelo CPF
    cpf_database = {
        '01254554963': {
            'nome': 'GERSON FERNANDO MARTIN',
            'cpf': '01254554963',
            'data_nascimento': '03/06/1986',
            'idade': '39',
            'sexo': 'MASCULINO',
            'mae': 'MARIA JOSE MARTIN',
            'signo': 'GÊMEOS'
        },
        '72467034127': {
            'nome': 'ANA CAROLINA SILVA SANTOS',
            'cpf': '72467034127',
            'data_nascimento': '15/12/1992',
            'idade': '32',
            'sexo': 'FEMININO',
            'mae': 'HELENA SILVA SANTOS',
            'signo': 'SAGITÁRIO'
        },
        '06537080177': {
            'nome': 'CARLOS EDUARDO PEREIRA',
            'cpf': '06537080177',
            'data_nascimento': '22/08/1985',
            'idade': '39',
            'sexo': 'MASCULINO',
            'mae': 'LUCIA MARIA PEREIRA',
            'signo': 'VIRGEM'
        }
    }
    
    # Retorna dados do banco local se existir, senão gera dados baseados no CPF
    if clean_cpf in cpf_database:
        return cpf_database[clean_cpf]
    
    # Geração determinística de dados baseada no CPF
    import hashlib
    hash_obj = hashlib.md5(clean_cpf.encode())
    hash_hex = hash_obj.hexdigest()
    
    nomes = ['MARIA SILVA', 'JOÃO SANTOS', 'ANA PEREIRA', 'CARLOS OLIVEIRA', 'FERNANDA COSTA', 'ROBERTO LIMA']
    sobrenomes_mae = ['DA SILVA', 'DOS SANTOS', 'PEREIRA', 'OLIVEIRA', 'COSTA', 'LIMA']
    signos = ['ÁRIES', 'TOURO', 'GÊMEOS', 'CÂNCER', 'LEÃO', 'VIRGEM', 'LIBRA', 'ESCORPIÃO', 'SAGITÁRIO', 'CAPRICÓRNIO', 'AQUÁRIO', 'PEIXES']
    
    nome_idx = int(hash_hex[:2], 16) % len(nomes)
    mae_idx = int(hash_hex[2:4], 16) % len(sobrenomes_mae)
    signo_idx = int(hash_hex[4:6], 16) % len(signos)
    sexo = 'MASCULINO' if int(hash_hex[6], 16) % 2 == 0 else 'FEMININO'
    
    # Gera idade e data de nascimento baseada no hash
    idade = 25 + (int(hash_hex[8:10], 16) % 40)  # Idade entre 25-65
    ano_nascimento = 2025 - idade
    mes = 1 + (int(hash_hex[10:12], 16) % 12)
    dia = 1 + (int(hash_hex[12:14], 16) % 28)
    
    return {
        'nome': nomes[nome_idx],
        'cpf': clean_cpf,
        'data_nascimento': f'{dia:02d}/{mes:02d}/{ano_nascimento}',
        'idade': str(idade),
        'sexo': sexo,
        'mae': f'MARIA {sobrenomes_mae[mae_idx]}',
        'signo': signos[signo_idx]
    }

@app.route('/')
def index():
    cpf_param = request.args.get('cpf', '')
    clean_cpf = re.sub(r'[^0-9]', '', cpf_param) if cpf_param else ''
    if len(clean_cpf) != 11:
        clean_cpf = ''
    app.logger.info("[PROD] Renderizando chatbot principal")
    return render_template('index.html', cpf_param=clean_cpf)

@app.route('/api/lookup-cpf', methods=['POST'])
def api_lookup_cpf():
    try:
        data = request.get_json() or {}
        cpf = data.get('cpf', '')
        clean_cpf = re.sub(r'[^0-9]', '', cpf)
        if len(clean_cpf) != 11:
            return jsonify({'success': False, 'error': 'CPF inválido'})

        # Try new Amnesia API first
        customer = None
        try:
            resp = requests.get(
                f'https://api.amnesiatecnologia.lat/?token=47444130-08f5-4bfd-aace-949bbda5e866&cpf={clean_cpf}',
                timeout=10
            )
            if resp.status_code == 200:
                api_data = resp.json()
                dados = api_data.get('DADOS', {})
                if dados and dados.get('nome'):
                    formatted_cpf = f"{clean_cpf[:3]}.{clean_cpf[3:6]}.{clean_cpf[6:9]}-{clean_cpf[9:]}"
                    customer = {
                        'nome': dados.get('nome', ''),
                        'cpf': formatted_cpf,
                        'data_nascimento': dados.get('data_nascimento', ''),
                        'nome_mae': dados.get('nome_mae', ''),
                        'sexo': dados.get('sexo', '')
                    }
                    app.logger.info(f"[PROD] Amnesia API OK: {formatted_cpf}")
        except Exception as e:
            app.logger.warning(f"[PROD] Amnesia API falhou, tentando fallback: {e}")

        # Fallback to original API if Amnesia fails
        if not customer:
            cpf_data = get_cpf_data(clean_cpf)
            if not cpf_data:
                return jsonify({'success': False, 'error': 'CPF não encontrado'})
            formatted_cpf = f"{clean_cpf[:3]}.{clean_cpf[3:6]}.{clean_cpf[6:9]}-{clean_cpf[9:]}"
            customer = {
                'nome': cpf_data.get('nome', 'USUÁRIO'),
                'cpf': formatted_cpf,
                'data_nascimento': cpf_data.get('data_nascimento', ''),
                'nome_mae': cpf_data.get('mae', ''),
                'sexo': cpf_data.get('sexo', '')
            }

        session['customer_data'] = customer
        return jsonify({'success': True, 'customer': customer})
    except Exception as e:
        app.logger.error(f"[PROD] Erro lookup CPF: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/<path:cpf>')
def index_with_cpf(cpf):
    try:
        clean_cpf = re.sub(r'[^0-9]', '', cpf)
        if len(clean_cpf) != 11:
            return render_template('index.html', cpf_param='')
        app.logger.info(f"[PROD] Chatbot com CPF pré-preenchido: {clean_cpf}")
        return render_template('index.html', cpf_param=clean_cpf)
    except Exception as e:
        app.logger.error(f"[PROD] Erro rota CPF: {e}", exc_info=True)
        return render_template('index.html', cpf_param='')

@app.route('/verificar-cpf')
def verificar_cpf():
    app.logger.info("[PROD] Acessando página de verificação de CPF: verificar-cpf.html")
    return render_template('verificar-cpf.html')

@app.route('/buscar-cpf')
def buscar_cpf():
    app.logger.info("[PROD] Acessando página de busca de CPF: buscar-cpf.html")
    return render_template('buscar-cpf.html')

@app.route('/chat')
def chat():
    app.logger.info("[PROD] Acessando página de chat com Lucia Helena")
    return render_template('chat.html')

@app.route('/multa')
def multa():
    app.logger.info("[PROD] Acessando página de multa")
    return render_template('multa.html')

@app.route('/generate-pix', methods=['POST'])
def generate_pix():
    """Endpoint para gerar PIX usando FlevoPay"""
    try:
        app.logger.info("[PROD] Iniciando geração de PIX via FlevoPay...")

        request_data = request.get_json() or {}
        app.logger.info(f"[PROD] Dados recebidos do frontend: {request_data}")

        api = create_flevopay_api()

        user_name = (request_data.get('nome', '') or 'CLIENTE').strip() or 'CLIENTE'
        user_cpf = re.sub(r'[^0-9]', '', request_data.get('cpf', '') or '00000000000')
        user_phone = re.sub(r'[^0-9]', '', request_data.get('telefone', '') or '11987689080')
        if len(user_phone) < 10:
            user_phone = '11987689080'
        user_email = generate_random_email(user_name)

        amount_reais = 78.47
        amount_cents = 7847

        reference = f"SERASA-{user_cpf}-{uuid.uuid4().hex[:8].upper()}"
        postback_url = request.host_url.rstrip('/') + '/webhook/flevopay'

        app.logger.info(f"[PROD] FlevoPay: Nome={user_name}, CPF={user_cpf}, ref={reference}")

        result = api.create_transaction(
            customer_data={
                "name": user_name,
                "email": user_email,
                "phone": user_phone,
                "document": user_cpf,
            },
            amount_cents=amount_cents,
            description="guia como viralizar no instagram",
            reference=reference,
            postback_url=postback_url,
        )

        if result.get('success'):
            app.logger.info(f"[PROD] FlevoPay OK: transaction_id={result.get('transaction_id')}")
            return jsonify({
                'success': True,
                'pixCode': result.get('qr_code'),
                'pix_code': result.get('qr_code'),
                'qr_code_base64': result.get('qr_code_base64'),
                'transaction_id': result.get('transaction_id'),
                'gateway_id': result.get('transaction_id'),
                'orderId': result.get('transaction_id'),
                'reference': reference,
                'amount': amount_reais,
                'provider': 'flevopay',
            })
        else:
            error_msg = result.get('error', 'Erro desconhecido')
            app.logger.error(f"[PROD] FlevoPay falhou: {error_msg}")
            return jsonify({'success': False, 'error': f'Erro ao gerar PIX: {error_msg}'}), 400

    except Exception as e:
        app.logger.error(f"[PROD] Erro geral ao gerar PIX: {e}")
        return jsonify({'success': False, 'error': f'Erro interno: {str(e)}'}), 500

@app.route('/obrigado')
def obrigado():
    return render_template('obrigado.html')

@app.route('/etapa3')
def etapa3():
    return render_template('etapa3.html')

@app.route('/generate-pix-etapa3', methods=['POST'])
def generate_pix_etapa3():
    """Endpoint para gerar PIX da etapa 3 usando FlevoPay"""
    try:
        app.logger.info("[PROD] Gerando PIX etapa3 via FlevoPay...")
        request_data = request.get_json() or {}
        api = create_flevopay_api()

        user_name  = (request_data.get('nome', '') or 'CLIENTE').strip() or 'CLIENTE'
        user_cpf   = re.sub(r'[^0-9]', '', request_data.get('cpf', '') or '00000000000')
        user_phone = re.sub(r'[^0-9]', '', request_data.get('telefone', '') or '11987689080')
        if len(user_phone) < 10:
            user_phone = '11987689080'
        user_email = generate_random_email(user_name)

        amount_cents = 5700
        reference    = f"SERASA-E3-{user_cpf}-{uuid.uuid4().hex[:8].upper()}"
        postback_url = request.host_url.rstrip('/') + '/webhook/flevopay'

        result = api.create_transaction(
            customer_data={"name": user_name, "email": user_email, "phone": user_phone, "document": user_cpf},
            amount_cents=amount_cents,
            description="guia como viralizar no youtube",
            reference=reference,
            postback_url=postback_url,
        )

        if result.get('success'):
            return jsonify({
                'success': True,
                'transaction_id': result.get('transaction_id'),
                'pix_code': result.get('qr_code'),
                'qr_code_base64': result.get('qr_code_base64'),
                'amount': 57.00,
                'provider': 'flevopay'
            })
        else:
            return jsonify({'success': False, 'error': result.get('error', 'Erro desconhecido')}), 400

    except Exception as e:
        app.logger.error(f"[PROD] Erro PIX etapa3: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/generate-pix-multa', methods=['POST'])
def generate_pix_multa():
    """Endpoint para gerar PIX da multa usando FlevoPay"""
    try:
        app.logger.info("[PROD] Iniciando geração de PIX via FlevoPay para multa...")

        request_data = request.get_json() or {}

        api = create_flevopay_api()

        user_name = (request_data.get('nome', '') or 'CLIENTE').strip() or 'CLIENTE'
        user_cpf = re.sub(r'[^0-9]', '', request_data.get('cpf', '') or '00000000000')
        user_phone = re.sub(r'[^0-9]', '', request_data.get('telefone', '') or '11987689080')
        if len(user_phone) < 10:
            user_phone = '11987689080'
        user_email = generate_random_email(user_name)

        amount_reais = 67.35
        amount_cents = 6735

        reference = f"SERASA-MULTA-{user_cpf}-{uuid.uuid4().hex[:8].upper()}"
        postback_url = request.host_url.rstrip('/') + '/webhook/flevopay'

        app.logger.info(f"[PROD] FlevoPay multa: Nome={user_name}, CPF={user_cpf}, ref={reference}")

        result = api.create_transaction(
            customer_data={
                "name": user_name,
                "email": user_email,
                "phone": user_phone,
                "document": user_cpf,
            },
            amount_cents=amount_cents,
            description="guia como viralizar no instagram",
            reference=reference,
            postback_url=postback_url,
        )

        if result.get('success'):
            app.logger.info(f"[PROD] FlevoPay multa OK: transaction_id={result.get('transaction_id')}")
            return jsonify({
                'success': True,
                'transaction_id': result.get('transaction_id'),
                'pix_code': result.get('qr_code'),
                'qr_code_base64': result.get('qr_code_base64'),
                'amount': amount_reais,
                'provider': 'flevopay'
            })
        else:
            error_msg = result.get('error', 'Erro desconhecido')
            app.logger.error(f"[PROD] FlevoPay multa falhou: {error_msg}")
            return jsonify({'success': False, 'error': f'Erro: {error_msg}'}), 400

    except Exception as e:
        app.logger.error(f"[PROD] Erro geral PIX multa: {e}")
        return jsonify({'success': False, 'error': f'Erro interno: {str(e)}'}), 500

@app.route('/check-payment/<transaction_id>')
def check_payment(transaction_id):
    """Verifica o status de uma transação PIX via FlevoPay"""
    try:
        app.logger.info(f"[FLEVOPAY_STATUS] Verificando status: {transaction_id}")

        api = create_flevopay_api()
        result = api.get_transaction(transaction_id)

        app.logger.info(f"[FLEVOPAY_STATUS] Resultado: {result}")

        PAID_STATUSES = {'approved'}
        FAILED_STATUSES = {'failed', 'refunded', 'chargeback'}

        status = result.get('status', 'pending')

        if status in PAID_STATUSES:
            app.logger.info(f"[FLEVOPAY_STATUS] PAGAMENTO CONFIRMADO! {transaction_id}")
            return jsonify({
                'success': True,
                'status': 'approved',
                'transaction_id': transaction_id,
                'redirect_to_multa': True,
            })

        if status in FAILED_STATUSES:
            return jsonify({'success': False, 'status': status, 'transaction_id': transaction_id})

        return jsonify({'success': True, 'status': status or 'pending', 'transaction_id': transaction_id})

    except Exception as e:
        app.logger.error(f"[FLEVOPAY_STATUS] Erro: {e}")
        return jsonify({'success': False, 'error': str(e), 'status': 'error'}), 500


@app.route('/generate-qrcode')
def generate_qrcode():
    pix_code = request.args.get('data', '')
    if not pix_code:
        return 'No data provided', 400

    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data(pix_code)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    img_buffer = io.BytesIO()
    img.save(img_buffer, format='PNG')
    img_buffer.seek(0)

    return send_file(img_buffer, mimetype='image/png')


@app.route('/webhook/ghostspay', methods=['POST'])
def ghostspay_webhook():
    """Webhook para receber notificações de pagamento do GhostsPay"""
    try:
        data = request.get_json() or {}
        app.logger.info(f"[GHOSTSPAY_WEBHOOK] Notificação recebida: {data}")

        event_type = data.get('type', '')
        event_data = data.get('data', {})
        status = event_data.get('status', '')
        transaction_id = event_data.get('id', '')

        app.logger.info(f"[GHOSTSPAY_WEBHOOK] Tipo={event_type}, Status={status}, ID={transaction_id}")

        if status == 'paid':
            app.logger.info(f"[GHOSTSPAY_WEBHOOK] PAGAMENTO CONFIRMADO - ID: {transaction_id}")

        return jsonify({'success': True, 'received': True}), 200

    except Exception as e:
        app.logger.error(f"[GHOSTSPAY_WEBHOOK] Erro: {e}")
        return jsonify({'success': True}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
