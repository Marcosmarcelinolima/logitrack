# Entrega 01 — Plano da Carta

**Equipe:** Marcos Marcelino Lima, Henrique dos Santos Pereira e Simei de Souza Mondardo
**Projeto:** LogiTrack — gestão de estoque e rastreamento de entregas
**Carta sorteada:** C3 — 🤖 Segundo Cérebro (Aula 14 — MCP e IA)

## Objetivo

Expor funcionalidades reais da API para que um agente de IA consiga consultar o estoque, rastrear e operar entregas e simular picos de demanda conversando em linguagem natural, sem que nenhuma regra de negócio saia dos Services.

## Critérios de aceite e como serão atendidos

| Critério | Plano |
|---|---|
| Servidor MCP com pelo menos uma tool ligada a uma funcionalidade real da API | Servidor em `mcp_server/` com 8 tools que chamam as rotas de produtos, estoques, entregas e simulação |
| Descrição clara para o agente saber quando usar | Docstring de cada tool com exemplos de perguntas, parâmetros descritos e anotação de leitura/escrita |
| Demonstração de um agente chamando a tool | Claude Code, Claude Desktop ou VS Code Copilot conectado ao servidor; prints da conversa e log do container `mcp` |

## Entidades e rotas afetadas

Nenhuma entidade nova. As tools usam:

- **Produto:** `GET /api/produtos` (filtros `nome` e `sku`)
- **Estoque:** `GET /api/estoques` (filtro `produto_id`, ordenação por `disponivel`)
- **Entrega:** `GET /api/entregas` (filtros `codigo_rastreamento`, `status`, `destinatario`), `POST /api/entregas`, `POST /api/entregas/{id}/despachar`, `POST /api/entregas/{id}/confirmar-entrega`
- **Simulação (aplicação prática):** `POST /api/simulacoes/demanda`

Para isso a API ganha filtros, paginação e ordenação nas listagens, que também são requisito obrigatório do N3.

## Dependências novas

O projeto é em Python, então o equivalente ao `pom.xml` é o `requirements.txt`:

- `mcp==2.3.0` (SDK oficial de MCP para Python), em `mcp_server/requirements.txt`
- Nenhuma dependência nova na API

## Maior dúvida ou risco

1. **Conflito de versões:** o SDK de MCP 2.x exige Pydantic 2.12 ou mais novo, e a API está fixada no 2.10. *Mitigação:* o servidor MCP roda em processo e container separados e conversa com a API só por HTTP.
2. **Demonstração ao vivo depende de um cliente de IA configurado** na máquina da apresentação. *Mitigação:* deixar `.mcp.json` (Claude Code), `.vscode/mcp.json` (Copilot) e um exemplo de configuração do Claude Desktop no repositório, testar antes e guardar prints e logs como plano B.
3. **Tools de escrita sem autenticação:** qualquer cliente conectado pode criar e despachar entregas. Aceitável para uso local na disciplina e registrado nas limitações do README.
