# LogiTrack — Gestão de estoque e rastreamento de entregas

API REST para pequenas transportadoras acompanharem os produtos em estoque, reservarem mercadoria para entregas e rastrearem cada entrega até o destino. Inclui uma simulação de pico de demanda e um servidor MCP que permite a agentes de IA operarem o sistema.

Projeto Final (N3) da disciplina de Backend — Engenharia de Software, SATC 2026.2.

**Integrantes:** Marcos Marcelino Lima, Henrique dos Santos Pereira e Simei de Souza Mondardo.

**Carta-desafio sorteada:** C3 — 🤖 Segundo Cérebro (Aula 14 — MCP e IA). Detalhes na [última seção](#carta-desafio-c3--segundo-cérebro).

---

## Índice

1. [Descrição do problema](#descrição-do-problema)
2. [Tecnologias utilizadas](#tecnologias-utilizadas)
3. [Limitações do projeto](#limitações-do-projeto)
4. [Entidades](#entidades)
5. [Rotas](#rotas)
6. [Erros HTTP](#erros-http)
7. [Como executar localmente](#como-executar-localmente)
8. [Carta-desafio C3 — Segundo Cérebro](#carta-desafio-c3--segundo-cérebro)

---

## Descrição do problema

### Domínio (tema)

Operadores de centros de distribuição precisam saber quanto de cada produto está **realmente livre**, porque parte do saldo físico já está prometida a entregas que ainda não saíram. Despachantes criam entregas, reservam o estoque e avançam cada entrega por estados até a confirmação no destino. O sistema evita prometer unidades que não existem e mantém o histórico de rastreamento.

Regras de negócio:

1. **Reserva atômica:** ao criar uma entrega, a quantidade é reservada na mesma transação. Disponível = `quantidade - reservada`; se não houver saldo, nada é criado (HTTP 400).
2. **Reserva protegida:** o saldo físico não pode ser ajustado para baixo das unidades já reservadas.
3. **Fluxo rastreável:** uma entrega só vai de `CRIADA` para `EM_TRANSITO` e depois para `ENTREGUE`, sem pular nem repetir etapas.
4. **Baixa na confirmação:** ao confirmar a entrega, a reserva é liberada e o saldo físico é baixado uma única vez.
5. **Alteração e cancelamento só antes do despacho:** uma entrega `CRIADA` pode ser alterada (a reserva acompanha a nova quantidade) ou excluída (a reserva volta ao saldo disponível). Entregas despachadas ou concluídas fazem parte do histórico.
6. **Integridade do histórico:** um produto com posições de estoque, ou uma posição com entregas registradas, não pode ser excluído.

### Aplicação prática: 🧬 Simulação de Cenários

A rota `POST /api/simulacoes/demanda` responde à pergunta que todo despachante faz antes de um pico (Black Friday, fim de mês, um cliente grande): **o estoque atual aguenta esses pedidos?**

Ela recebe um lote de pedidos hipotéticos e um **fator de pico** (ex.: `1.5` = demanda 50% maior) e roda, sem gravar nada, as mesmas regras de reserva da API sobre os dados reais:

- os pedidos são processados na ordem em que chegariam, cada um saindo de uma única posição de estoque, como uma entrega real;
- se o pedido não indicar o local, sai da posição com mais saldo disponível naquele momento;
- cada pedido atendido consome saldo, então os seguintes já enxergam o estoque reduzido.

O resultado mostra quais pedidos seriam atendidos ou recusados (e por quê), a taxa de atendimento, as unidades que faltariam por SKU, o saldo de cada posição antes e depois, e alertas de ruptura e de saldo baixo (menos de 20% do físico). Não foi criada nenhuma entidade nova: a simulação usa só Produto e Estoque.

---

## Tecnologias utilizadas

| Tecnologia | Uso | Equivalente no Spring |
|---|---|---|
| Python 3.12 | Linguagem da API | Java |
| FastAPI 0.115 | Rotas, injeção de dependências e OpenAPI | Spring Web (`@RestController`) |
| SQLAlchemy 2.0 | Mapeamento objeto-relacional e consultas | Spring Data JPA (`@Entity`, `Repository`) |
| Pydantic 2 | DTOs e validação de entrada | Bean Validation (`@Valid`, `@NotBlank`, `@Positive`) |
| Alembic | Migrações do banco | Flyway / Liquibase |
| PostgreSQL 16 | Banco de dados | — |
| Docker e Docker Compose | Banco, API e servidor MCP sobem juntos | — |
| Swagger UI / OpenAPI | Documentação automática em `/docs` | springdoc-openapi |
| **MCP Python SDK 2.3** (`mcp`) | **Servidor MCP da carta C3** | Spring AI MCP Server |

### Arquitetura

```
Cliente HTTP (Postman/curl)  ─┐
                              ├─▶ Controller ─▶ Service ─▶ Repository ─▶ PostgreSQL
Agente de IA ─▶ Servidor MCP ─┘   (rotas)      (regras)    (consultas)
```

| Camada | Pasta | Papel |
|---|---|---|
| Entity | `app/entities/` | Modelos persistidos (SQLAlchemy) |
| DTO | `app/dtos/` | Entrada, filtros e saída (Pydantic); nenhuma rota expõe a entidade |
| Mapper | `app/mappers/` | Conversão entre DTO e entidade |
| Repository | `app/repositories/` | Consultas, filtros, paginação e ordenação |
| Service | `app/services/` | Regras de negócio e transações; sempre recebe e devolve DTOs |
| Controller | `app/controllers/` | Rotas HTTP, sem regra de negócio |
| Tratamento de erros | `app/core/exception_handlers.py` | Papel do `@RestControllerAdvice` |
| Paginação | `app/core/paginacao.py`, `app/dtos/pagina.py` | Papel do `Pageable` e do `Page<T>` |
| Servidor MCP | `mcp_server/` | Carta C3 |

Cada entidade tem Service próprio com os métodos de CRUD: `buscar` (getOne), `listar` (getAll), `criar` (create), `atualizar` (update) e `excluir` (delete).

---

## Limitações do projeto

- **Sem autenticação.** A carta C4 (JWT) não foi a sorteada, então todas as rotas e as tools do MCP que alteram dados (criar, despachar e confirmar entrega) ficam abertas. O servidor MCP foi pensado para uso local, em demonstração.
- **Uma entrega leva um único produto, de uma única posição de estoque.** Pedidos com vários itens viram várias entregas.
- **A simulação considera só o saldo atual.** Ela não prevê reposição de estoque, prazos de transporte nem transferência entre centros de distribuição.
- **Sem testes automatizados** (seriam a carta C2) e **sem deploy** em produção.
- **Sem histórico de eventos.** A observação enviada nas transições de entrega é aceita, mas não é gravada, e não há data de despacho nem de entrega.

---

## Entidades

```mermaid
erDiagram
    PRODUTOS ||--o{ ESTOQUES : "armazenado em"
    ESTOQUES ||--o{ ENTREGAS : "atende"
    PRODUTOS {
        int id PK
        string nome
        string sku UK
        string unidade
    }
    ESTOQUES {
        int id PK
        int produto_id FK
        string local
        int quantidade
        int reservada
    }
    ENTREGAS {
        int id PK
        string codigo_rastreamento UK
        string destinatario
        int estoque_id FK
        int quantidade
        string endereco_entrega
        string status
        datetime criada_em
    }
```

- **Produto** (`produtos`): item do catálogo, identificado por um **SKU único** (letras, números e hífen), com nome e unidade de medida (pacote, kg, caixa…). Um produto pode estar em vários locais (`@OneToMany` com Estoque).
- **Estoque** (`estoques`): posição de um produto em um local (centro de distribuição). Guarda o saldo **físico** (`quantidade`) e o **reservado** para entregas em andamento; o **disponível** é calculado (`quantidade - reservada`). Só existe uma posição por produto e local, e o banco garante `0 ≤ reservada ≤ quantidade`. Uma posição atende várias entregas (`@OneToMany` com Entrega).
- **Entrega** (`entregas`): envio de uma quantidade de uma posição de estoque para um destinatário, com **código de rastreamento único**, endereço, data de criação e `status` (`CRIADA`, `EM_TRANSITO` ou `ENTREGUE`).

As tabelas, chaves estrangeiras e restrições estão na migração `alembic/versions/0001_cria_tabelas_logisticas.py`. Mais detalhes em [docs/modelo-de-dominio.md](docs/modelo-de-dominio.md).

---

## Rotas

Base: `http://localhost:8000`. Corpo e respostas em JSON. Documentação interativa: `http://localhost:8000/docs`.

| Método | Rota | Ação |
|---|---|---|
| POST | `/api/produtos` | Cadastrar produto |
| GET | `/api/produtos` | Listar produtos (filtros, paginação, ordenação) |
| GET | `/api/produtos/{id}` | Buscar produto |
| PUT | `/api/produtos/{id}` | Atualizar produto |
| DELETE | `/api/produtos/{id}` | Excluir produto sem estoque |
| POST | `/api/estoques` | Abrir posição de estoque |
| GET | `/api/estoques` | Listar posições (filtros, paginação, ordenação) |
| GET | `/api/estoques/{id}` | Buscar posição |
| PATCH | `/api/estoques/{id}` | Ajustar saldo físico |
| DELETE | `/api/estoques/{id}` | Excluir posição sem entregas |
| POST | `/api/entregas` | Criar entrega e reservar estoque |
| GET | `/api/entregas` | Listar entregas (filtros, paginação, ordenação) |
| GET | `/api/entregas/{id}` | Buscar entrega |
| PUT | `/api/entregas/{id}` | Alterar entrega CRIADA |
| DELETE | `/api/entregas/{id}` | Cancelar entrega CRIADA e liberar a reserva |
| POST | `/api/entregas/{id}/despachar` | CRIADA → EM_TRANSITO |
| POST | `/api/entregas/{id}/confirmar-entrega` | EM_TRANSITO → ENTREGUE e baixa do estoque |
| POST | `/api/simulacoes/demanda` | Simular pico de demanda (não grava nada) |
| GET | `/health` | Verificar se a API está no ar |

### Paginação, ordenação e filtros

Todas as listagens (`GET` sem `{id}`) aceitam os mesmos parâmetros do `Pageable` do Spring:

| Parâmetro | Padrão | Exemplo |
|---|---|---|
| `page` | `0` | `page=1` (segunda página) |
| `size` | `20` (máx. 100) | `size=5` |
| `sort` | `id,asc` | `sort=nome,desc` |

E devolvem sempre o mesmo envelope:

```json
{"conteudo": [ ... ], "pagina": 0, "tamanho": 20, "total_elementos": 1, "total_paginas": 1}
```

| Listagem | Filtros opcionais | Campos de `sort` |
|---|---|---|
| `/api/produtos` | `nome` (parte do nome), `sku` (exato), `unidade` | `id`, `nome`, `sku`, `unidade` |
| `/api/estoques` | `produto_id`, `local` (parte do nome), `somente_disponivel=true` | `id`, `produto_id`, `local`, `quantidade`, `reservada`, `disponivel` |
| `/api/entregas` | `status`, `destinatario` (parte do nome), `codigo_rastreamento`, `estoque_id` | `id`, `codigo_rastreamento`, `destinatario`, `quantidade`, `status`, `criada_em` |

### Produtos

**`POST /api/produtos`** → `201 Created`

```json
// Requisição
{"nome": "Café especial", "sku": "CAF-001", "unidade": "pacote"}
// Resposta
{"id": 1, "nome": "Café especial", "sku": "CAF-001", "unidade": "pacote"}
```

**`GET /api/produtos?nome=café&sort=nome,asc&page=0&size=10`** → `200 OK`

```json
{"conteudo": [{"id": 1, "nome": "Café especial", "sku": "CAF-001", "unidade": "pacote"}],
 "pagina": 0, "tamanho": 10, "total_elementos": 1, "total_paginas": 1}
```

**`GET /api/produtos/1`** → `200 OK`

```json
{"id": 1, "nome": "Café especial", "sku": "CAF-001", "unidade": "pacote"}
```

**`PUT /api/produtos/1`** → `200 OK`

```json
// Requisição
{"nome": "Café especial torrado", "sku": "CAF-001", "unidade": "pacote 500g"}
// Resposta
{"id": 1, "nome": "Café especial torrado", "sku": "CAF-001", "unidade": "pacote 500g"}
```

**`DELETE /api/produtos/1`** → `204 No Content` (sem corpo). Se o produto tiver posições de estoque, a API devolve `400`.

### Estoques

**`POST /api/estoques`** → `201 Created`

```json
// Requisição
{"produto_id": 1, "local": "CD Criciúma", "quantidade": 50}
// Resposta
{"id": 1, "produto_id": 1, "local": "CD Criciúma", "quantidade": 50, "reservada": 0, "disponivel": 50}
```

**`GET /api/estoques?produto_id=1&somente_disponivel=true&sort=disponivel,desc`** → `200 OK`

```json
{"conteudo": [{"id": 1, "produto_id": 1, "local": "CD Criciúma", "quantidade": 50, "reservada": 5, "disponivel": 45}],
 "pagina": 0, "tamanho": 20, "total_elementos": 1, "total_paginas": 1}
```

**`GET /api/estoques/1`** → `200 OK`

```json
{"id": 1, "produto_id": 1, "local": "CD Criciúma", "quantidade": 50, "reservada": 5, "disponivel": 45}
```

**`PATCH /api/estoques/1`** → `200 OK`

```json
// Requisição
{"quantidade": 60}
// Resposta
{"id": 1, "produto_id": 1, "local": "CD Criciúma", "quantidade": 60, "reservada": 5, "disponivel": 55}
```

**`DELETE /api/estoques/2`** → `204 No Content`. Se a posição tiver entregas registradas, a API devolve `400`.

### Entregas

**`POST /api/entregas`** → `201 Created` (reserva 5 unidades do estoque 1)

```json
// Requisição
{"codigo_rastreamento": "LOG-2026-0001", "destinatario": "Mercado Central", "estoque_id": 1,
 "quantidade": 5, "endereco_entrega": "Rua Central, 100 - Criciúma/SC"}
// Resposta
{"id": 1, "codigo_rastreamento": "LOG-2026-0001", "destinatario": "Mercado Central", "estoque_id": 1,
 "quantidade": 5, "endereco_entrega": "Rua Central, 100 - Criciúma/SC", "status": "CRIADA",
 "criada_em": "2026-12-03T12:00:00Z"}
```

**`GET /api/entregas?status=CRIADA&destinatario=mercado&sort=criada_em,desc`** → `200 OK`

```json
{"conteudo": [{"id": 1, "codigo_rastreamento": "LOG-2026-0001", "destinatario": "Mercado Central", "estoque_id": 1,
  "quantidade": 5, "endereco_entrega": "Rua Central, 100 - Criciúma/SC", "status": "CRIADA",
  "criada_em": "2026-12-03T12:00:00Z"}],
 "pagina": 0, "tamanho": 20, "total_elementos": 1, "total_paginas": 1}
```

**`GET /api/entregas/1`** → `200 OK`: mesmo objeto da criação.

**`PUT /api/entregas/1`** → `200 OK` (só com status `CRIADA`; a reserva passa de 5 para 8)

```json
// Requisição
{"destinatario": "Mercado Central Ltda", "quantidade": 8, "endereco_entrega": "Rua Central, 120 - Criciúma/SC"}
// Resposta
{"id": 1, "codigo_rastreamento": "LOG-2026-0001", "destinatario": "Mercado Central Ltda", "estoque_id": 1,
 "quantidade": 8, "endereco_entrega": "Rua Central, 120 - Criciúma/SC", "status": "CRIADA",
 "criada_em": "2026-12-03T12:00:00Z"}
```

**`DELETE /api/entregas/1`** → `204 No Content` (só com status `CRIADA`; as unidades reservadas voltam ao disponível).

**`POST /api/entregas/1/despachar`** → `200 OK`. Corpo opcional: `{"observacao": "Saiu do CD"}`.

```json
{"id": 1, "codigo_rastreamento": "LOG-2026-0001", "...": "...", "status": "EM_TRANSITO"}
```

**`POST /api/entregas/1/confirmar-entrega`** → `200 OK`. A reserva é liberada e o saldo físico baixa 5 unidades.

```json
{"id": 1, "codigo_rastreamento": "LOG-2026-0001", "...": "...", "status": "ENTREGUE"}
```

### Simulação de cenários

**`POST /api/simulacoes/demanda`** → `200 OK`. Exemplo com o Café especial em dois locais (Criciúma com 45 livres, Tubarão com 20) e demanda 50% maior:

```json
// Requisição
{"fator_pico": 1.5, "pedidos": [
  {"sku": "CAF-001", "quantidade": 20},
  {"sku": "CAF-001", "quantidade": 10},
  {"sku": "CAF-001", "quantidade": 8, "local": "CD Tubarão"}
]}
// Resposta
{
  "fator_pico": 1.5,
  "total_pedidos": 3,
  "pedidos_atendidos": 2,
  "pedidos_recusados": 1,
  "taxa_atendimento_percentual": 66.7,
  "unidades_solicitadas": 57,
  "unidades_atendidas": 45,
  "unidades_faltantes_por_sku": {"CAF-001": 12},
  "alertas": ["Faltariam 12 unidades de CAF-001 para atender todos os pedidos."],
  "pedidos": [
    {"ordem": 1, "sku": "CAF-001", "quantidade": 30, "atendido": true, "estoque_id": 1, "local": "CD Criciúma", "motivo": null},
    {"ordem": 2, "sku": "CAF-001", "quantidade": 15, "atendido": true, "estoque_id": 2, "local": "CD Tubarão", "motivo": null},
    {"ordem": 3, "sku": "CAF-001", "quantidade": 12, "atendido": false, "estoque_id": null, "local": null,
     "motivo": "Saldo insuficiente: o maior disponível é 5 em CD Tubarão."}
  ],
  "estoques": [
    {"estoque_id": 1, "sku": "CAF-001", "produto": "Café especial", "local": "CD Criciúma",
     "disponivel_antes": 45, "consumido_na_simulacao": 30, "disponivel_depois": 15, "ruptura": false},
    {"estoque_id": 2, "sku": "CAF-001", "produto": "Café especial", "local": "CD Tubarão",
     "disponivel_antes": 20, "consumido_na_simulacao": 15, "disponivel_depois": 5, "ruptura": false}
  ]
}
```

O pedido 2 saiu de Tubarão porque, depois do pedido 1, Tubarão (20) tinha mais saldo livre que Criciúma (15).

### Health

**`GET /health`** → `200 OK` com `{"status": "ok"}`.

---

## Erros HTTP

Todos os erros seguem o mesmo formato JSON, montado em `app/core/exception_handlers.py`.

| Código | Quando | Exemplo de corpo |
|---|---|---|
| 400 | Campo ausente ou inválido | `{"detail": "Dados inválidos.", "erros": [{"campo": "body -> quantidade", "mensagem": "Input should be greater than 0"}]}` |
| 400 | Regra de negócio violada | `{"detail": "Estoque insuficiente: disponíveis 2, solicitadas 5."}` |
| 400 | Transição de status inválida | `{"detail": "A entrega precisa estar EM_TRANSITO antes da confirmação."}` |
| 400 | Exclusão bloqueada | `{"detail": "O produto possui posições de estoque e não pode ser excluído. Exclua as posições antes."}` |
| 400 | Ordenação inválida | `{"detail": "Não é possível ordenar por 'preco'. Campos aceitos: id, nome, sku, unidade."}` |
| 400 | Filtro inválido (`?status=PERDIDA`) | `{"detail": "Dados inválidos.", "erros": [{"campo": "query -> status", "mensagem": "Input should be 'CRIADA', 'EM_TRANSITO' or 'ENTREGUE'"}]}` |
| 404 | ID inexistente | `{"detail": "Entrega 999 não encontrada."}` |
| 409 | Conflito no banco (duas requisições simultâneas com o mesmo SKU, por exemplo) | `{"detail": "A operação conflita com dados existentes (registro duplicado ou em uso)."}` |

Outras mensagens de regra: `"Já existe um produto cadastrado com este SKU."`, `"Já existe uma posição deste produto neste local."`, `"O código de rastreamento já está em uso."`, `"Saldo não pode ficar abaixo das 5 unidades reservadas."`, `"Só é possível alterar uma entrega no estado CRIADA."`.

---

## Como executar localmente

Requisito: Docker Desktop com Docker Compose. Não é preciso configurar nada: as variáveis do banco já estão no arquivo `.env` do repositório (valores só de desenvolvimento).

```bash
git clone https://github.com/Marcosmarcelinolima/logitrack.git
cd logitrack
docker compose up --build
```

Sobem três serviços:

| Serviço | Endereço |
|---|---|
| API | `http://localhost:8000` (Swagger em `http://localhost:8000/docs`) |
| PostgreSQL | `localhost:5432` (usuário, senha e banco `logitrack`) |
| Servidor MCP | `http://localhost:8001/mcp` |

As migrações rodam sozinhas quando a API sobe. Para encerrar: `docker compose down` (os dados ficam no volume `postgres_data`; use `docker compose down -v` para zerar o banco).

Roteiro rápido para testar (Postman, curl ou Swagger):

1. `POST /api/produtos` com `{"nome": "Café especial", "sku": "CAF-001", "unidade": "pacote"}`
2. `POST /api/estoques` com `{"produto_id": 1, "local": "CD Criciúma", "quantidade": 50}`
3. `POST /api/entregas` com `{"codigo_rastreamento": "LOG-2026-0001", "destinatario": "Mercado Central", "estoque_id": 1, "quantidade": 5, "endereco_entrega": "Rua Central, 100"}`
4. `GET /api/estoques/1`: `reservada` = 5, `disponivel` = 45
5. `POST /api/entregas/1/despachar` e depois `POST /api/entregas/1/confirmar-entrega`
6. `GET /api/estoques/1`: `quantidade` = 45, `reservada` = 0
7. `POST /api/simulacoes/demanda` com `{"fator_pico": 2, "pedidos": [{"sku": "CAF-001", "quantidade": 20}]}`

---

## Carta-desafio C3 — 🤖 Segundo Cérebro

> "Como desenvolvedor, quero expor parte da minha API para um agente de IA operar, para automatizar tarefas do domínio."

### Como foi implementada

O servidor MCP fica em [`mcp_server/server.py`](mcp_server/server.py) e usa o SDK oficial de MCP para Python (`mcp==2.3.0`). Ele roda em um container próprio (serviço `mcp` do `docker-compose.yml`) e cada tool chama a **API REST** do LogiTrack. Assim, todas as regras de negócio continuam nos Services: se um agente tentar criar uma entrega sem saldo, quem recusa é a própria API, e o agente recebe a mensagem de erro para explicar ao usuário.

O SDK de MCP exige uma versão do Pydantic mais nova que a fixada na API. Por isso o servidor MCP tem `requirements.txt` e `Dockerfile` próprios e conversa com a API só por HTTP, sem conflito de dependências.

```
Claude / Copilot ──MCP──▶ mcp_server (porta 8001) ──HTTP──▶ API (porta 8000) ──▶ PostgreSQL
```

### Tools expostas

| Tool | Tipo | Rota da API usada | Para que o agente usa |
|---|---|---|---|
| `buscar_produtos` | leitura | `GET /api/produtos?nome=` | Achar o SKU a partir do nome ("café") |
| `consultar_disponibilidade` | leitura | `GET /api/produtos?sku=` + `GET /api/estoques?produto_id=` | "Tem café em estoque? Onde?" e descobrir o `estoque_id` |
| `rastrear_entrega` | leitura | `GET /api/entregas?codigo_rastreamento=` | Situação e próximo passo de uma entrega |
| `listar_entregas` | leitura | `GET /api/entregas?status=&destinatario=` | "O que está em trânsito?" |
| `criar_entrega` | escrita | `POST /api/entregas` | Criar entrega reservando estoque (gera o código se não for informado) |
| `despachar_entrega` | escrita | `POST /api/entregas/{id}/despachar` | Marcar a saída do CD |
| `confirmar_entrega` | escrita | `POST /api/entregas/{id}/confirmar-entrega` | Confirmar a chegada e baixar o estoque |
| `simular_demanda` | leitura | `POST /api/simulacoes/demanda` | "Aguentamos um pico de 50% amanhã?" |

Cada tool tem descrição e parâmetros documentados (o agente vê, por exemplo, que precisa chamar `consultar_disponibilidade` antes de `criar_entrega`) e anotação de leitura ou escrita (`readOnlyHint`), para o cliente saber quais alteram dados.

### Como conectar um agente de IA

Com o sistema rodando (`docker compose up --build`), escolha um cliente:

- **Claude Code:** abra o terminal na pasta do projeto e rode `claude`. O arquivo [`.mcp.json`](.mcp.json) já registra o servidor; aprove o `logitrack` quando for perguntado e confira com `/mcp`.
- **VS Code com GitHub Copilot (modo Agent):** o arquivo [`.vscode/mcp.json`](.vscode/mcp.json) já registra o servidor. Abra a pasta no VS Code, clique em **Start** sobre o `logitrack` no `mcp.json` e use o chat no modo Agent.
- **Claude Desktop:** em *Settings → Developer → Edit Config*, cole o conteúdo de [`mcp_server/claude_desktop_config.exemplo.json`](mcp_server/claude_desktop_config.exemplo.json) e reinicie o app. Ele usa `docker exec` para conversar com o container `logitrack-mcp` por stdio, então não é preciso instalar Python.
- **Sem Docker:** `pip install -r mcp_server/requirements.txt` (Python 3.10+) e `python mcp_server/server.py` (stdio) ou `python mcp_server/server.py --http`. A variável `LOGITRACK_API_URL` aponta para a API (padrão `http://localhost:8000`).

Para inspecionar as tools sem um agente: `npx @modelcontextprotocol/inspector`, conectando em `http://localhost:8001/mcp` (transporte Streamable HTTP).

### Demonstração

Roteiro usado na apresentação, depois de cadastrar o produto e o estoque do roteiro rápido:

1. *"Quanto café especial temos disponível e em quais centros de distribuição?"* → `consultar_disponibilidade`
2. *"Cria uma entrega de 10 pacotes de café para o Mercado Central, Rua Central 100, saindo de onde tiver mais saldo."* → `consultar_disponibilidade` + `criar_entrega`
3. *"Despacha essa entrega e me diz o status."* → `despachar_entrega` + `rastrear_entrega`
4. *"Se a demanda de café dobrar e chegarem 3 pedidos de 15 pacotes, a gente aguenta?"* → `simular_demanda`
5. *"Cria uma entrega de 1000 pacotes de café."* → a API recusa por falta de saldo e o agente explica o motivo

Evidência das chamadas: `docker compose logs -f mcp` mostra cada tool chamada e a rota da API correspondente, por exemplo:

```
INFO [logitrack-mcp] Tool chamada: criar_entrega(estoque_id=1, quantidade=10, destinatario='Mercado Central', codigo='LOG-20261203143015-7A2F')
INFO [logitrack-mcp] API POST /api/entregas -> 201
INFO [logitrack-mcp] Tool chamada: criar_entrega(estoque_id=1, quantidade=1000, destinatario='Mercado Central', codigo='LOG-20261203143102-B91C')
INFO [logitrack-mcp] API POST /api/entregas -> 400 (Estoque insuficiente: disponíveis 35, solicitadas 1000.)
```

Prints da conversa com o agente: [docs/demo-mcp/](docs/demo-mcp/).

O planejamento da carta (Entrega 01) está em [docs/plano-da-carta.md](docs/plano-da-carta.md).

---

## Extra: C5 — 📦 Arca (segundo tópico avançado)

Além da carta sorteada, o projeto cumpre os 3 critérios de aceite da carta C5 (Aula 16 — Infraestrutura):

| Critério da C5 | Onde está |
|---|---|
| Existe um `Dockerfile` que builda e roda a aplicação | `Dockerfile` da API (instala as dependências, aplica as migrações do Alembic e sobe o servidor) e `mcp_server/Dockerfile` (servidor MCP) |
| Existe um `docker-compose.yml` subindo a aplicação junto do banco | `docker-compose.yml` com três serviços: `db` (PostgreSQL 16 com healthcheck), `api` e `mcp` |
| `docker compose up` sobe o sistema completo, sem passos manuais extras | As variáveis do banco vêm do `.env` versionado, a API espera o banco ficar saudável e aplica as migrações sozinha. Ver [Como executar localmente](#como-executar-localmente) |

Outros detalhes: imagens baseadas em `python:3.12-slim`, `.dockerignore` para não levar arquivos desnecessários para a imagem, e o volume `postgres_data` mantém os dados entre reinicializações.