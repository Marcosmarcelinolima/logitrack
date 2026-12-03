"""Ponto de entrada da API FastAPI LogiTrack."""
from fastapi import FastAPI

from app.controllers import entrega, estoque, produto, simulacao
from app.core.exception_handlers import register_exception_handlers

app = FastAPI(
    title="LogiTrack API",
    version="2.0.0",
    description=(
        "API de controle de estoque e rastreamento de entregas, com simulação de pico de demanda. "
        "Também exposta para agentes de IA pelo servidor MCP em `mcp_server/`."
    ),
)
register_exception_handlers(app)
app.include_router(produto.router)
app.include_router(estoque.router)
app.include_router(entrega.router)
app.include_router(simulacao.router)


@app.get("/health", tags=["Infraestrutura"])
def health():
    """Confirma que o processo da API está respondendo."""
    return {"status": "ok"}
