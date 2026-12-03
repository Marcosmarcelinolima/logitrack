"""Consultas e persistência de entregas."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.paginacao import Paginacao, paginar
from app.dtos.entrega import EntregaFiltro
from app.entities.entrega import Entrega

CAMPOS_ORDENAVEIS = {
    "id": Entrega.id,
    "codigo_rastreamento": Entrega.codigo_rastreamento,
    "destinatario": Entrega.destinatario,
    "quantidade": Entrega.quantidade,
    "status": Entrega.status,
    "criada_em": Entrega.criada_em,
}


class EntregaRepository:
    """Consulta e salva entregas no banco de dados."""

    def __init__(self, db: Session):
        self.db = db

    def buscar_pagina(self, filtro: EntregaFiltro, paginacao: Paginacao) -> tuple[list[Entrega], int]:
        consulta = select(Entrega)
        if filtro.status:
            consulta = consulta.where(Entrega.status == filtro.status.value)
        if filtro.destinatario:
            consulta = consulta.where(Entrega.destinatario.ilike(f"%{filtro.destinatario}%"))
        if filtro.codigo_rastreamento:
            consulta = consulta.where(Entrega.codigo_rastreamento == filtro.codigo_rastreamento)
        if filtro.estoque_id is not None:
            consulta = consulta.where(Entrega.estoque_id == filtro.estoque_id)
        return paginar(self.db, consulta, paginacao, CAMPOS_ORDENAVEIS, Entrega.id)

    def por_id(self, id: int) -> Entrega | None:
        return self.db.get(Entrega, id)

    def por_id_bloqueando(self, id: int) -> Entrega | None:
        # O bloqueio dura até o fim da transação.
        consulta = select(Entrega).where(Entrega.id == id).with_for_update()
        return self.db.scalar(consulta)

    def por_codigo(self, codigo: str) -> Entrega | None:
        consulta = select(Entrega).where(Entrega.codigo_rastreamento == codigo)
        return self.db.scalar(consulta)

    def existe_para_estoque(self, estoque_id: int) -> bool:
        consulta = select(Entrega.id).where(Entrega.estoque_id == estoque_id).limit(1)
        return self.db.scalar(consulta) is not None

    def salvar(self, entidade: Entrega) -> Entrega:
        self.db.add(entidade)
        self.db.flush()
        self.db.refresh(entidade)
        return entidade

    def excluir(self, entidade: Entrega) -> None:
        self.db.delete(entidade)
        self.db.flush()
