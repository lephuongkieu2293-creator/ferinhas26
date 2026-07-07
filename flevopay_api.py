import os
import uuid
import requests
from flask import current_app


class FlevePayAPI:
    BASE_URL = "https://app.flevopay.com.br/api/v1"

    def __init__(self):
        self.secret_key = os.environ.get("FLEVOPAY_SECRET_KEY")
        if not self.secret_key:
            current_app.logger.error("[FLEVOPAY] FLEVOPAY_SECRET_KEY não configurada")
            raise ValueError("FLEVOPAY_SECRET_KEY é obrigatória")
        self.headers = {
            "X-API-Key": self.secret_key,
            "Content-Type": "application/json",
        }
        current_app.logger.info("[FLEVOPAY] Cliente inicializado")

    def create_transaction(self, customer_data: dict, amount_cents: int,
                           description: str, reference: str, postback_url: str = None):
        """Cria transação PIX. amount_cents em centavos (R$78,47 = 7847)."""
        payload = {
            "amount": amount_cents,
            "description": description,
            "reference": reference,
            "source": "api_externa",
            "customer": {
                "name": customer_data.get("name", ""),
                "email": customer_data.get("email", ""),
                "phone": customer_data.get("phone", ""),
                "document": customer_data.get("document", ""),
            },
        }
        if postback_url:
            payload["postback_url"] = postback_url

        current_app.logger.info(
            f"[FLEVOPAY] Criando transação: ref={reference}, valor={amount_cents}c"
        )
        try:
            resp = requests.post(
                f"{self.BASE_URL}/transaction",
                json=payload,
                headers=self.headers,
                timeout=30,
            )
            current_app.logger.info(f"[FLEVOPAY] Resposta {resp.status_code}: {resp.text[:300]}")
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "success": True,
                    "transaction_id": data.get("transaction_id"),
                    "reference": data.get("id"),
                    "qr_code": data.get("qr_code", ""),
                    "qr_code_base64": data.get("qr_code_base64", ""),
                    "amount": data.get("amount"),
                    "expires_at": data.get("expires_at"),
                }
            else:
                err = resp.json() if resp.content else {}
                msg = err.get("message") or err.get("error") or f"HTTP {resp.status_code}"
                current_app.logger.error(f"[FLEVOPAY] Erro na criação: {msg}")
                return {"success": False, "error": msg}
        except Exception as e:
            current_app.logger.error(f"[FLEVOPAY] Exceção create_transaction: {e}")
            return {"success": False, "error": str(e)}

    def get_transaction(self, transaction_id: int):
        """Busca transação pelo transaction_id interno."""
        try:
            resp = requests.get(
                f"{self.BASE_URL}/query",
                params={"action": "get_transaction", "id": transaction_id},
                headers=self.headers,
                timeout=15,
            )
            if resp.status_code == 200:
                data = resp.json()
                return {"success": True, "status": data.get("status"), "data": data}
            return {"success": False, "error": f"HTTP {resp.status_code}"}
        except Exception as e:
            current_app.logger.error(f"[FLEVOPAY] Exceção get_transaction: {e}")
            return {"success": False, "error": str(e)}

    def get_by_reference(self, reference: str):
        """Busca transação pelo reference enviado na criação (retorna array)."""
        try:
            resp = requests.get(
                f"{self.BASE_URL}/query",
                params={"action": "list_transactions", "external_id": reference},
                headers=self.headers,
                timeout=15,
            )
            if resp.status_code == 200:
                data = resp.json()
                items = data if isinstance(data, list) else [data]
                if items:
                    return {"success": True, "status": items[0].get("status"), "data": items[0]}
                return {"success": False, "error": "Nenhuma transação encontrada"}
            return {"success": False, "error": f"HTTP {resp.status_code}"}
        except Exception as e:
            current_app.logger.error(f"[FLEVOPAY] Exceção get_by_reference: {e}")
            return {"success": False, "error": str(e)}

    def refund_transaction(self, transaction_id: int):
        """Estorna transação approved."""
        try:
            resp = requests.post(
                f"{self.BASE_URL}/refund",
                json={"transaction_id": transaction_id},
                headers=self.headers,
                timeout=15,
            )
            if resp.status_code == 200:
                return {"success": True, **resp.json()}
            return {"success": False, "error": f"HTTP {resp.status_code}"}
        except Exception as e:
            current_app.logger.error(f"[FLEVOPAY] Exceção refund_transaction: {e}")
            return {"success": False, "error": str(e)}


def create_flevopay_api():
    return FlevePayAPI()
