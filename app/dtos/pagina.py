"""Envelope genérico de resposta paginada (equivalente ao Page<T> do Spring Data)."""
from math import ceil
from typing import Generic, TypeVar

from pydantic import BaseModel

from app.core.paginacao import Paginacao

T = TypeVar("T")


class Pagina(BaseModel, Generic[T]):
    """Itens da página atual e metadados para o cliente navegar entre páginas."""

    conteudo: list[T]
    pagina: int
    tamanho: int
    total_elementos: int
    total_paginas: int

    @classmethod
    def montar(cls, conteudo: list[T], paginacao: Paginacao, total: int) -> "Pagina[T]":
        return cls(
            conteudo=conteudo,
            pagina=paginacao.pagina,
            tamanho=paginacao.tamanho,
            total_elementos=total,
            total_paginas=ceil(total / paginacao.tamanho) if total else 0,
        )
