# 🔗 CONFIGURAÇÃO DE SLUG/CPF - DOCUMENTAÇÃO

## ✅ SISTEMA IMPLEMENTADO COM SUCESSO!

Agora o sistema aceita CPF de **DUAS FORMAS** diferentes:

---

## 📌 FORMA 1: Slug direto na URL

**URL de exemplo:**
```
https://seusite.com/12345678901
https://seusite.com/123.456.789-01
```

**Como funciona:**
- ✅ CPF vem direto depois da barra `/`
- ✅ Aceita CPF com ou sem formatação
- ✅ Remove automaticamente pontos e traços
- ✅ Valida se tem 11 dígitos

---

## 📌 FORMA 2: Parâmetro com ?cpf=

**URL de exemplo:**
```
https://seusite.com/?cpf=12345678901
https://seusite.com/?cpf=123.456.789-01
```

**Como funciona:**
- ✅ CPF vem como parâmetro query string
- ✅ Usa `?cpf=` na URL
- ✅ Aceita CPF com ou sem formatação
- ✅ Remove automaticamente pontos e traços
- ✅ Valida se tem 11 dígitos

---

## 🔄 PROCESSAMENTO AUTOMÁTICO

Quando o CPF é detectado (de qualquer forma):

1. **Busca dados do cliente** na API
2. **Formata o CPF** para exibição (XXX.XXX.XXX-XX)
3. **Salva no localStorage** do navegador
4. **Exibe dados** na página inicial
5. **Disponibiliza para o chat** (via localStorage)

---

## 📦 DADOS SALVOS NO LOCALSTORAGE

```javascript
{
  "nome": "JOÃO DA SILVA",
  "cpf": "123.456.789-01",
  "data_nascimento": "01/01/1990",
  "nome_mae": "MARIA DA SILVA",
  "sexo": "M",
  "telefone": ""  // será preenchido no chat
}
```

---

## 🎯 CASOS DE USO

### 🔹 Link para WhatsApp:
```
https://seusite.com/?cpf=12345678901
```

### 🔹 Link para SMS:
```
https://seusite.com/?cpf=12345678901
```

### 🔹 Link encurtado:
```
https://seusite.com/12345678901
```

### 🔹 Com outros parâmetros UTM:
```
https://seusite.com/?cpf=12345678901&utm_source=whatsapp&utm_medium=message
```

---

## ⚙️ CÓDIGO IMPLEMENTADO

**Arquivo:** `app.py`

```python
@app.route('/')
def index():
    # Verificar se tem parâmetro CPF na URL (?cpf=12345678901)
    cpf_param = request.args.get('cpf', '')
    if cpf_param:
        clean_cpf = re.sub(r'[^0-9]', '', cpf_param)
        
        if len(clean_cpf) == 11:
            cpf_data = get_cpf_data(clean_cpf)
            
            if cpf_data:
                # Formata e retorna dados do cliente
                customer_data = { ... }
                return render_template('index.html', 
                    customer=customer_data, 
                    save_to_localStorage=True)
```

---

## 🧪 EXEMPLOS DE TESTE

### Teste 1 - Slug direto:
```bash
curl http://localhost:5000/12345678901
```

### Teste 2 - Parâmetro ?cpf=:
```bash
curl "http://localhost:5000/?cpf=12345678901"
```

### Teste 3 - Com formatação:
```bash
curl "http://localhost:5000/?cpf=123.456.789-01"
```

---

## ✅ VALIDAÇÕES IMPLEMENTADAS

- ✅ Remove formatação (pontos, traços)
- ✅ Valida 11 dígitos
- ✅ Busca dados na API
- ✅ Formata para exibição
- ✅ Salva no localStorage
- ✅ Log de sucesso/erro

---

**Data da implementação:** 14/10/2025  
**Status:** 🟢 Funcionando perfeitamente!
