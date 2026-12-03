"""Servidor MCP do LogiTrack (carta C3 — Segundo Cérebro).

Expõe funcionalidades reais da API REST para agentes de IA (Claude, Copilot, etc.).
Cada tool chama a API pelo HTTP, então todas as regras de negócio (reserva atômica,
fluxo de status, baixa de estoque) continuam sendo aplicadas pelos Services da API.

Execução:
    python server.py           -> transporte stdio (Claude Desktop e afins)
    python server.py --http    -> transporte Streamable HTTP em http://MCP_HOST:MCP_PORT/mcp

Variáveis de ambiente:
    LOGITRACK_API_URL  endereço da API (padrão http://localhost:8000)
    MCP_HOST, MCP_PORT endereço do modo HTTP (padrão 127.0.0.1:8001)
"""
import json
import logging
import os
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

API_URL = os.getenv("LOGITRACK_API_URL", "http://localhost:8000").rstrip("/")
TIMEOUT_SEGUNDOS = float(os.getenv("LOGITRACK_API_TIMEOUT", "10"))

# No modo stdio o canal stdout é do protocolo MCP: todo log vai para stderr.
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [logitrack-mcp] %(message)s",
)
log = logging.getLogger("logitrack.mcp")

LEITURA = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
ESCRITA = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)

mcp = MCPServer(
    name="logitrack",
    title="LogiTrack — estoque e entregas",
    version="1.0.0",
    instructions=(
        "Ferramentas do LogiTrack, sistema de estoque e rastreamento de entregas de uma transportadora. "
        "Estoque disponível = saldo físico - unidades reservadas para entregas ainda não concluídas. "
        "Uma entrega segue obrigatoriamente CRIADA -> EM_TRANSITO -> ENTREGUE. "
        "Para criar uma entrega, descubra antes o estoque_id com consultar_disponibilidade. "
        "Se o usuário citar um produto pelo nome, use buscar_produtos para achar o SKU."
    ),
)

PROXIMO_PASSO = {
    "CRIADA": "Aguardando despacho (despachar_entrega). As unidades já estão reservadas no estoque.",
    "EM_TRANSITO": "A caminho do destinatário. Confirme com confirmar_entrega quando chegar.",
    "ENTREGUE": "Concluída. O estoque já foi baixado.",
}


# --------------------------------------------------------------------------- acesso à API


def _chamar_api(metodo: str, caminho: str, corpo: dict | None = None, params: dict | None = None) -> Any:
    """Faz a requisição HTTP para a API e devolve o JSON, convertendo falhas em ToolError legível."""
    url = f"{API_URL}{caminho}"
    if params:
        filtrados = {chave: valor for chave, valor in params.items() if valor is not None}
        if filtrados:
            url += "?" + urllib.parse.urlencode(filtrados)
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    requisicao = urllib.request.Request(
        url,
        data=dados,
        method=metodo,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(requisicao, timeout=TIMEOUT_SEGUNDOS) as resposta:
            texto = resposta.read().decode("utf-8")
            log.info("API %s %s -> %s", metodo, caminho, resposta.status)
            return json.loads(texto) if texto else None
    except urllib.error.HTTPError as erro:
        detalhe = _detalhe_do_erro(erro)
        log.info("API %s %s -> %s (%s)", metodo, caminho, erro.code, detalhe)
        raise ToolError(f"A API do LogiTrack recusou a operação (HTTP {erro.code}): {detalhe}") from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as erro:
        motivo = getattr(erro, "reason", erro)
        log.warning("API %s %s indisponível: %s", metodo, caminho, motivo)
        raise ToolError(
            f"Não foi possível falar com a API do LogiTrack em {API_URL} ({motivo}). Ela está rodando?"
        ) from None


def _detalhe_do_erro(erro: urllib.error.HTTPError) -> str:
    try:
        corpo = json.loads(erro.read().decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return erro.reason or "erro desconhecido"
    detalhe = corpo.get("detail", "erro desconhecido")
    erros = corpo.get("erros")
    if erros:
        campos = "; ".join(f"{e['campo']}: {e['mensagem']}" for e in erros)
        detalhe = f"{detalhe} {campos}"
    return detalhe


def _entrega_por_codigo(codigo_rastreamento: str) -> dict:
    pagina = _chamar_api("GET", "/api/entregas", params={"codigo_rastreamento": codigo_rastreamento, "size": 1})
    if not pagina["conteudo"]:
        raise ToolError(f"Nenhuma entrega com o código de rastreamento '{codigo_rastreamento}'.")
    return pagina["conteudo"][0]


def _com_proximo_passo(entrega: dict) -> dict:
    return {**entrega, "proximo_passo": PROXIMO_PASSO.get(entrega["status"], "")}


def _registrar(ferramenta: str, **argumentos: Any) -> None:
    log.info("Tool chamada: %s(%s)", ferramenta, ", ".join(f"{k}={v!r}" for k, v in argumentos.items()))


# --------------------------------------------------------------------------- tools de consulta


@mcp.tool(annotations=LEITURA)
def buscar_produtos(
    termo: Annotated[str | None, Field(description="Nome ou parte do nome do produto. Vazio lista todos.")] = None,
) -> dict:
    """Procura produtos do catálogo pelo nome e devolve id, nome, SKU e unidade.

    Use quando o usuário citar um produto pelo nome (ex.: "café") e você precisar do SKU
    para consultar disponibilidade ou simular demanda.
    """
    _registrar("buscar_produtos", termo=termo)
    pagina = _chamar_api("GET", "/api/produtos", params={"nome": termo, "size": 50, "sort": "nome,asc"})
    return {"total": pagina["total_elementos"], "produtos": pagina["conteudo"]}


@mcp.tool(annotations=LEITURA)
def consultar_disponibilidade(
    sku: Annotated[str, Field(description="SKU do produto, ex.: CAF-001.")],
) -> dict:
    """Mostra quanto há de um produto em cada local de estoque: saldo físico, reservado e disponível.

    Use para perguntas como "tem café em estoque?", "quantas unidades livres temos em Criciúma?"
    ou para descobrir o estoque_id antes de criar uma entrega. "disponivel" é o que ainda pode
    ser prometido em novas entregas.
    """
    _registrar("consultar_disponibilidade", sku=sku)
    produtos = _chamar_api("GET", "/api/produtos", params={"sku": sku, "size": 1})["conteudo"]
    if not produtos:
        raise ToolError(f"Nenhum produto com SKU '{sku}'. Use buscar_produtos para encontrar o SKU certo.")
    produto = produtos[0]
    posicoes = _chamar_api(
        "GET", "/api/estoques", params={"produto_id": produto["id"], "size": 100, "sort": "disponivel,desc"}
    )["conteudo"]
    return {
        "produto": produto,
        "total_fisico": sum(p["quantidade"] for p in posicoes),
        "total_reservado": sum(p["reservada"] for p in posicoes),
        "total_disponivel": sum(p["disponivel"] for p in posicoes),
        "posicoes": posicoes,
    }


@mcp.tool(annotations=LEITURA)
def rastrear_entrega(
    codigo_rastreamento: Annotated[str, Field(description="Código de rastreamento, ex.: LOG-2026-0001.")],
) -> dict:
    """Informa a situação de uma entrega pelo código de rastreamento e qual é o próximo passo."""
    _registrar("rastrear_entrega", codigo_rastreamento=codigo_rastreamento)
    return _com_proximo_passo(_entrega_por_codigo(codigo_rastreamento))


@mcp.tool(annotations=LEITURA)
def listar_entregas(
    status: Annotated[
        Literal["CRIADA", "EM_TRANSITO", "ENTREGUE"] | None,
        Field(description="Filtra pelo estado. Vazio traz todos."),
    ] = None,
    destinatario: Annotated[str | None, Field(description="Nome ou parte do nome do destinatário.")] = None,
    limite: Annotated[int, Field(ge=1, le=100, description="Máximo de entregas devolvidas.")] = 20,
) -> dict:
    """Lista entregas, das mais recentes para as mais antigas, com filtros opcionais.

    Use para perguntas como "o que está em trânsito?" ou "quais entregas do Mercado Central ainda não saíram?".
    """
    _registrar("listar_entregas", status=status, destinatario=destinatario, limite=limite)
    pagina = _chamar_api(
        "GET",
        "/api/entregas",
        params={"status": status, "destinatario": destinatario, "size": limite, "sort": "criada_em,desc"},
    )
    return {"total": pagina["total_elementos"], "entregas": [_com_proximo_passo(e) for e in pagina["conteudo"]]}


# --------------------------------------------------------------------------- tools de operação


@mcp.tool(annotations=ESCRITA)
def criar_entrega(
    estoque_id: Annotated[int, Field(gt=0, description="Posição de estoque de onde sai a mercadoria.")],
    quantidade: Annotated[int, Field(gt=0, description="Unidades a enviar.")],
    destinatario: Annotated[str, Field(description="Quem recebe a entrega.")],
    endereco_entrega: Annotated[str, Field(description="Endereço completo de entrega.")],
    codigo_rastreamento: Annotated[
        str | None,
        Field(description="Código desejado (letras, números e hífen). Se omitido, é gerado automaticamente."),
    ] = None,
) -> dict:
    """Cria uma entrega e reserva as unidades no estoque na mesma operação.

    Antes, use consultar_disponibilidade para escolher o estoque_id com saldo disponível
    suficiente. Se faltar estoque, a API recusa e nada é criado. A entrega nasce CRIADA.
    """
    codigo = codigo_rastreamento or f"LOG-{datetime.now():%Y%m%d%H%M%S}-{secrets.token_hex(2).upper()}"
    _registrar("criar_entrega", estoque_id=estoque_id, quantidade=quantidade, destinatario=destinatario, codigo=codigo)
    entrega = _chamar_api(
        "POST",
        "/api/entregas",
        corpo={
            "codigo_rastreamento": codigo,
            "destinatario": destinatario,
            "estoque_id": estoque_id,
            "quantidade": quantidade,
            "endereco_entrega": endereco_entrega,
        },
    )
    return _com_proximo_passo(entrega)


@mcp.tool(annotations=ESCRITA)
def despachar_entrega(
    codigo_rastreamento: Annotated[str, Field(description="Código da entrega que saiu para transporte.")],
) -> dict:
    """Marca uma entrega CRIADA como EM_TRANSITO (saiu do centro de distribuição)."""
    _registrar("despachar_entrega", codigo_rastreamento=codigo_rastreamento)
    entrega = _entrega_por_codigo(codigo_rastreamento)
    return _com_proximo_passo(_chamar_api("POST", f"/api/entregas/{entrega['id']}/despachar"))


@mcp.tool(annotations=ESCRITA)
def confirmar_entrega(
    codigo_rastreamento: Annotated[str, Field(description="Código da entrega recebida pelo destinatário.")],
) -> dict:
    """Confirma que uma entrega EM_TRANSITO chegou: status vira ENTREGUE e o estoque físico é baixado."""
    _registrar("confirmar_entrega", codigo_rastreamento=codigo_rastreamento)
    entrega = _entrega_por_codigo(codigo_rastreamento)
    return _com_proximo_passo(_chamar_api("POST", f"/api/entregas/{entrega['id']}/confirmar-entrega"))


# --------------------------------------------------------------------------- simulação de cenários


class PedidoHipotetico(BaseModel):
    sku: str = Field(description="SKU do produto pedido.")
    quantidade: int = Field(gt=0, description="Unidades pedidas.")
    local: str | None = Field(default=None, description="Local de saída. Vazio = local com mais saldo livre.")


@mcp.tool(annotations=LEITURA)
def simular_demanda(
    pedidos: Annotated[list[PedidoHipotetico], Field(min_length=1, description="Pedidos na ordem em que chegariam.")],
    fator_pico: Annotated[
        float, Field(gt=0, le=10, description="Multiplicador da demanda. 1.5 = 50% a mais.")
    ] = 1.0,
) -> dict:
    """Simula, sem gravar nada, se o estoque atual aguenta um lote de pedidos hipotéticos.

    Use para perguntas como "aguentamos 200 pacotes de café amanhã?" ou "e se a demanda
    subir 50%?". Devolve quais pedidos seriam atendidos ou recusados, quais posições
    entrariam em ruptura e alertas de saldo baixo.
    """
    _registrar("simular_demanda", pedidos=len(pedidos), fator_pico=fator_pico)
    return _chamar_api(
        "POST",
        "/api/simulacoes/demanda",
        corpo={"pedidos": [p.model_dump() for p in pedidos], "fator_pico": fator_pico},
    )


# --------------------------------------------------------------------------- inicialização


def main() -> None:
    usar_http = "--http" in sys.argv or os.getenv("MCP_TRANSPORT", "").lower() == "http"
    if usar_http:
        host = os.getenv("MCP_HOST", "127.0.0.1")
        porta = int(os.getenv("MCP_PORT", "8001"))
        log.info("Servidor MCP em http://%s:%s/mcp usando a API %s", host, porta, API_URL)
        mcp.run(transport="streamable-http", host=host, port=porta)
    else:
        log.info("Servidor MCP em stdio usando a API %s", API_URL)
        mcp.run()


if __name__ == "__main__":
    main()
