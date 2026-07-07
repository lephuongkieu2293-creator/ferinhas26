# 🔧 Configuração de Portas com Variáveis de Ambiente

A aplicação agora suporta configuração de portas através de variáveis de ambiente, permitindo flexibilidade para diferentes ambientes de desenvolvimento e produção.

## 📋 Como Configurar

### 1. Usando Variável de Ambiente PORT
```bash
export PORT=8080
./start.sh
```

### 2. Usando Script de Configuração
```bash
# Configurar porta customizada
./set-port.sh 3000

# Iniciar aplicação
./start.sh
```

### 3. Configuração Permanente
Adicione no seu arquivo `.bashrc` ou `.zshrc`:
```bash
export PORT=8080
```

## 🚀 Scripts Disponíveis

- **`start.sh`** - Inicia a aplicação usando a porta configurada
- **`set-port.sh [PORTA]`** - Configura uma porta específica
- **`.env.example`** - Exemplo de configuração de ambiente

## 🔄 Estrutura de Fallback

1. **Variável PORT** (se definida)
2. **Padrão 5000** (se PORT não estiver definida)

## 📝 Exemplos

```bash
# Desenvolvimento local
export PORT=3000

# Teste de integração  
export PORT=8080

# Produção
export PORT=80
```

## ✅ Benefícios

- ✅ Flexibilidade para diferentes ambientes
- ✅ Compatibilidade com Heroku e outros PaaS
- ✅ Configuração dinâmica sem modificar código
- ✅ Suporte a múltiplas instâncias