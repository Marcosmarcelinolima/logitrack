"""Converte erros da aplicação em mensagens JSON consistentes (papel do @RestControllerAdvice)."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core.errors import ParametroInvalido, RecursoNaoEncontrado, RegraDeNegocioViolada


def register_exception_handlers(app: FastAPI) -> None:
    """Registra 400 para entrada/regra inválida, 404 para ausência e 409 para conflito no banco."""

    @app.exception_handler(RequestValidationError)
    async def validacao_handler(request: Request, exc: RequestValidationError):
        erros = [
            {"campo": " -> ".join(str(parte) for parte in erro["loc"]), "mensagem": erro["msg"]}
            for erro in exc.errors()
        ]
        return JSONResponse(status_code=400, content={"detail": "Dados inválidos.", "erros": erros})

    @app.exception_handler(RegraDeNegocioViolada)
    async def regra_handler(request: Request, exc: RegraDeNegocioViolada):
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.exception_handler(ParametroInvalido)
    async def parametro_handler(request: Request, exc: ParametroInvalido):
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.exception_handler(RecursoNaoEncontrado)
    async def nao_encontrado_handler(request: Request, exc: RecursoNaoEncontrado):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(IntegrityError)
    async def integridade_handler(request: Request, exc: IntegrityError):
        # Última barreira: requisições simultâneas que passam pelas validações do Service
        # e esbarram em uma restrição do banco (UNIQUE, FOREIGN KEY ou CHECK).
        return JSONResponse(
            status_code=409,
            content={"detail": "A operação conflita com dados existentes (registro duplicado ou em uso)."},
        )
