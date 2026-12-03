"""Consultas e persistência da entidade Produto."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.paginacao import Paginacao, paginar
from app.dtos.produto import ProdutoFiltro
from app.entities.produto import Produto

CAMPOS_ORDENAVEIS = {
    "id": Produto.id,
    "nome": Produto.nome,
    "sku": Produto.sku,
    "unidade": Produto.unidade,
}


class ProdutoRepository:
    """Executa operações de leitura e escrita de produtos."""

    def __init__(self, db: Session):
        self.db = db

    def buscar_pagina(self, filtro: ProdutoFiltro, paginacao: Paginacao) -> tuple[list[Produto], int]:
        consulta = select(Produto)
        if filtro.nome:
            consulta = consulta.where(Produto.nome.ilike(f"%{filtro.nome}%"))
        if filtro.sku:
            consulta = consulta.where(func.upper(Produto.sku) == filtro.sku.upper())
        if filtro.unidade:
            consulta = consulta.where(Produto.unidade.ilike(filtro.unidade))
        return paginar(self.db, consulta, paginacao, CAMPOS_ORDENAVEIS, Produto.id)

    def por_id(self, id: int) -> Produto | None:
        return self.db.get(Produto, id)

    def por_sku(self, sku: str) -> Produto | None:
        return self.db.scalar(select(Produto).where(Produto.sku == sku))

    def por_skus(self, skus: list[str]) -> list[Produto]:
        """Busca vários produtos de uma vez, sem diferenciar maiúsculas no SKU."""
        maiusculos = [sku.upper() for sku in skus]
        return list(self.db.scalars(select(Produto).where(func.upper(Produto.sku).in_(maiusculos))))

    def salvar(self, entidade: Produto) -> Produto:
        self.db.add(entidade)
        self.db.flush()
        self.db.refresh(entidade)
        return entidade

    def excluir(self, entidade: Produto) -> None:
        self.db.delete(entidade)
        self.db.flush()
