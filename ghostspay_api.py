import os
import requests
from flask import current_app


class GhostsPayAPI:
    def __init__(self):
        self.base_url = "https://api.ghostspaysv2.com/functions/v1"
        self.secret_key = os.environ.get('GHOSTSPAY_SECRET_KEY')
        self.company_id = os.environ.get('GHOSTSPAY_COMPANY_ID')

        if not self.secret_key:
            current_app.logger.error("[GHOSTSPAY] Secret key não encontrada")
            raise ValueError("GHOSTSPAY_SECRET_KEY é obrigatória")

        self.headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }

        current_app.logger.info("[GHOSTSPAY] API client inicializada com sucesso (Basic Auth)")

    def create_pix_transaction(self, customer_data, amount, phone=None, description=None, postback_url=None):
        try:
            customer_name = customer_data.get('nome', 'Cliente')
            customer_cpf = customer_data.get('cpf', '').replace('.', '').replace('-', '').replace(' ', '')
            customer_email = customer_data.get('email', 'cliente@email.com')
            customer_phone = phone or customer_data.get('phone', '11999999999')
            customer_phone = ''.join(filter(str.isdigit, customer_phone))

            amount_cents = int(round(float(amount) * 100))

            current_app.logger.info(f"[GHOSTSPAY] Criando transação PIX - Nome={customer_name}, CPF={customer_cpf}, Valor=R${amount} ({amount_cents} centavos)")

            payload = {
                "customer": {
                    "name": customer_name,
                    "email": customer_email,
                    "phone": customer_phone,
                    "document": {
                        "number": customer_cpf,
                        "type": "CPF"
                    }
                },
                "paymentMethod": "PIX",
                "items": [
                    {
                        "title": description or "GRU Eleitoral - Regularização",
                        "unitPrice": amount_cents,
                        "quantity": 1
                    }
                ],
                "amount": amount_cents,
                "description": description or "GRU Eleitoral - Regularização Situação Eleitoral"
            }

            if postback_url:
                payload["postbackUrl"] = postback_url

            current_app.logger.info(f"[GHOSTSPAY] Enviando para: {self.base_url}/transactions")

            response = requests.post(
                f"{self.base_url}/transactions",
                headers=self.headers,
                json=payload,
                auth=(self.secret_key, ''),
                timeout=30
            )

            current_app.logger.info(f"[GHOSTSPAY] Resposta - Status: {response.status_code}")

            if response.status_code in [200, 201]:
                data = response.json()
                current_app.logger.info(f"[GHOSTSPAY] Transação criada - ID: {data.get('id')}, Status: {data.get('status')}")

                pix_info = data.get('pix', {}) or {}
                pix_qrcode = pix_info.get('qrcode', '')

                if pix_qrcode:
                    current_app.logger.info(f"[GHOSTSPAY] PIX QR Code gerado: {pix_qrcode[:80]}...")
                else:
                    current_app.logger.warning("[GHOSTSPAY] PIX QR Code não gerado")

                return {
                    'success': True,
                    'transaction_id': data.get('id'),
                    'pixCode': pix_qrcode,
                    'pixQrCode': pix_qrcode,
                    'qr_code_image': None,
                    'gateway_id': data.get('id'),
                    'order_id': data.get('id'),
                    'amount': amount,
                    'status': data.get('status', 'waiting_payment'),
                    'expires_at': pix_info.get('expirationDate'),
                    'raw_response': data
                }
            else:
                error_msg = f"Erro na API - Status: {response.status_code}"
                try:
                    error_data = response.json()
                    error_msg = error_data.get('message', error_data.get('error', error_msg))
                    current_app.logger.error(f"[GHOSTSPAY] Erro: {error_data}")
                except Exception:
                    current_app.logger.error(f"[GHOSTSPAY] Erro: {response.text}")

                return {
                    'success': False,
                    'error': error_msg,
                    'status_code': response.status_code
                }

        except requests.RequestException as e:
            current_app.logger.error(f"[GHOSTSPAY] Erro de requisição: {e}")
            return {
                'success': False,
                'error': f'Erro de conexão: {str(e)}'
            }
        except Exception as e:
            current_app.logger.error(f"[GHOSTSPAY] Erro inesperado: {e}")
            return {
                'success': False,
                'error': f'Erro interno: {str(e)}'
            }

    def check_transaction_status(self, transaction_id):
        try:
            url = f"{self.base_url}/transactions/{transaction_id}"
            current_app.logger.info(f"[GHOSTSPAY] Verificando status: {transaction_id}")

            response = requests.get(
                url,
                headers=self.headers,
                auth=(self.secret_key, ''),
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                status = data.get('status', 'unknown')
                current_app.logger.info(f"[GHOSTSPAY] Status: {status}")

                return {
                    'success': True,
                    'status': status,
                    'transaction_id': data.get('id'),
                    'amount': data.get('amount'),
                    'paid_at': data.get('paidAt'),
                    'data': data
                }
            else:
                error_body = response.text
                current_app.logger.warning(f"[GHOSTSPAY] Erro status check - Code: {response.status_code}, Body: {error_body}")
                return {
                    'success': False,
                    'error': f'Status code: {response.status_code}'
                }

        except Exception as e:
            current_app.logger.error(f"[GHOSTSPAY] Erro ao verificar status: {e}")
            return {
                'success': False,
                'error': str(e)
            }


def create_ghostspay_api():
    return GhostsPayAPI()
