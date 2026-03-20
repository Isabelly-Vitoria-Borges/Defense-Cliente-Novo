# Defense Client — Entrega da Task

## Missão
> Elaborar um Client/aplicação que Adicione, remova e altera pessoas dentro do Defense.
> Fotos em Base64, 500x500, até 100kb.
> Bônus: Token Service sem login a cada requisição.

---

## Estrutura

```
defense-client/
├── main.py            # Servidor FastAPI — rotas do CRUD
├── service.py         # HTTP client pro Defense (X-Subject-Token, retry 401)
├── token_service.py   # Token Service com cache — Desafio Bônus ✅
├── image.py           # Resize 500x500 + compressão ≤100KB + Base64
├── defense.html       # Interface visual (bônus da nota)
└── requirements.txt   # Dependências
```

---

## Como rodar

### 1. Instalar dependências
```bash
pip install -r requirements.txt
```

### 2. Iniciar o servidor
```bash
python main.py
```

### 3. Acessar a interface
```
http://localhost:8000
```

---

## Endpoints reais do Defense usados

| Ação      | Método | Endpoint Defense                              |
|-----------|--------|-----------------------------------------------|
| Listar    | GET    | `/obms/api/v1.1/acs/person-group`             |
| Adicionar | POST   | `/obms/api/v1.1/acs/person-group`             |
| Atualizar | PUT    | `/obms/api/v1.1/acs/person-group/{orgCode}`   |
| Deletar   | DELETE | `/obms/api/v1.1/acs/person-group/{orgCode}?mode=1` |

**Header de autenticação:** `X-Subject-Token: <token>`

---

## Fluxo do Token Service (Desafio Bônus ✅)

```
1. Primeira requisição:
   → First Login  → POST /brms/api/v1.0/accounts/authorize
                    { userName, clientType }
                    ← randomKey, publicKey

   → Gera signature: MD5( MD5(senha) + randomKey )

   → Second Login → POST /brms/api/v1.0/accounts/authorize
                    { mac, signature, randomKey, publicKey, encryptType: MD5 }
                    ← token

   → Token salvo em memória por 1 hora

2. Requisições seguintes:
   → Usa token em cache (sem novo login)

3. Se receber 401:
   → Invalida cache → repete o fluxo automaticamente
```

---

## Processamento de imagem

```
Arquivo recebido
      ↓
Abre com Pillow
      ↓
Crop centralizado → 500×500px exatos
      ↓
Compressão JPEG progressiva (92% → 10%) até ≤ 100 KB
      ↓
Base64 string → enviada no campo "image" do body
```
