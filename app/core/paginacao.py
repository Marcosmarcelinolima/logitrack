"""Paginação e ordenação no estilo do Pageable do Spring Data (`page`, `size`, `sort`)."""
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from fastapi import Query
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.errors import ParametroInvalido

TAMANHO_PADRAO = 20
TAMANHO_MAXIMO = 100


@dataclass(frozen=True)
class Paginacao:
    """Página pedida pelo cliente: número (a partir de 0), tamanho e ordenação opcional."""

    pagina: int = 0
    tamanho: int = TAMANHO_PADRAO
    ordenar: str | None = None


def parametros_paginacao(
    page: int = Query(0, ge=0, description="Página desejada, começando em 0."),
    size: int = Query(TAMANHO_PADRAO, ge=1, le=TAMANHO_MAXIMO, description="Itens por página (máximo 100)."),
    sort: str | None = Query(None, description="Campo e direção, ex.: `nome,asc` ou `id,desc`."),
) -> Paginacao:
    """Lê os parâmetros de paginação da query string, como o Pageable do Spring."""
    return Paginacao(pagina=page, tamanho=size, ordenar=sort)


def paginar(
    db: Session,
    consulta: Select,
    paginacao: Paginacao,
    campos_ordenaveis: Mapping[str, Any],
    desempate: Any,
) -> tuple[list[Any], int]:
    """Executa a consulta já filtrada, devolvendo os itens da página e o total de registros."""
    total = db.scalar(select(func.count()).select_from(consulta.order_by(None).subquery())) or 0
    ordem = [*_ordenacao(paginacao.ordenar, campos_ordenaveis), desempate]
    pagina = consulta.order_by(*ordem).offset(paginacao.pagina * paginacao.tamanho).limit(paginacao.tamanho)
    return list(db.scalars(pagina)), total


def _ordenacao(texto: str | None, campos: Mapping[str, Any]) -> list[Any]:
    """Converte `campo,direcao` em cláusula ORDER BY, aceitando só campos conhecidos."""
    if not texto:
        return []
    partes = [parte.strip() for parte in texto.split(",")]
    campo = partes[0]
    direcao = partes[1].lower() if len(partes) > 1 and partes[1] else "asc"
    if campo not in campos:
        raise ParametroInvalido(
            f"Não é possível ordenar por '{campo}'. Campos aceitos: {', '.join(campos)}."
        )
    if direcao not in ("asc", "desc"):
        raise ParametroInvalido("A direção da ordenação deve ser 'asc' ou 'desc'.")
    coluna = campos[campo]
    return [coluna.desc() if direcao == "desc" else coluna.asc()]
