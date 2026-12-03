"""Consultas e persistência das posições de estoque."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.paginacao import Paginacao, paginar
from app.dtos.estoque import EstoqueFiltro
from app.entities.estoque import Estoque

DISPONIVEL = Estoque.quantidade - Estoque.reservada

CAMPOS_ORDENAVEIS = {
    "id": Estoque.id,
    "produto_id": Estoque.produto_id,
    "local": Estoque.local,
    "quantidade": Estoque.quantidade,
    "reservada": Estoque.reservada,
    "disponivel": DISPONIVEL,
}
  

class EstoqueRepository:
    """Executa operações de leitura e escrita de estoque."""

    def __init__(self, db: Session):
        self.db = db

    def buscar_pagina(self, filtro: EstoqueFiltro, paginacao: Paginacao) -> tuple[list[Estoque], int]:
        consulta = select(Estoque)
        if filtro.produto_id is not None:
            consulta = consulta.where(Estoque.produto_id == filtro.produto_id)
        if filtro.local:
            consulta = consulta.where(Estoque.local.ilike(f"%{filtro.local}%"))
        if filtro.somente_disponivel:
            consulta = consulta.where(DISPONIVEL > 0)
        return paginar(self.db, consulta, paginacao, CAMPOS_ORDENAVEIS, Estoque.id)

    
    def por_id(self, id: int, bloquear: bool = False) -> Estoque | None:
        consulta = select(Estoque).where(Estoque.id == id)
        if bloquear:
            # O bloqueio (SELECT ... FOR UPDATE) dura até o fim da transação.
            consulta = consulta.with_for_update()
        return self.db.scalar(consulta)

    
    def por_produto_local(self, produto_id: int, local: str) -> Estoque | None:
        consulta = select(Estoque).where(Estoque.produto_id == produto_id, Estoque.local == local)
        return self.db.scalar(consulta)

    
    def por_produtos(self, produto_ids: list[int]) -> list[Estoque]:
        consulta = select(Estoque).where(Estoque.produto_id.in_(produto_ids)).order_by(Estoque.id)
        return list(self.db.scalars(consulta))

    
    def existe_para_produto(self, produto_id: int) -> bool:
        consulta = select(Estoque.id).where(Estoque.produto_id == produto_id).limit(1)
        return self.db.scalar(consulta) is not None

    
    def salvar(self, entidade: Estoque) -> Estoque:
        self.db.add(entidade)
        self.db.flush()
        self.db.refresh(entidade)
        return entidade

    def excluir(self, entidade: Estoque) -> None:
        self.db.delete(entidade)
        self.db.flush()
