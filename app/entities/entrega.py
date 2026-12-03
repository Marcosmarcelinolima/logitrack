"""Entidade que representa uma entrega e seu estado de rastreamento."""
from datetime import datetime, timezone
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class StatusEntrega(StrEnum):
    """Estados possíveis, na ordem obrigatória: CRIADA → EM_TRANSITO → ENTREGUE."""

    CRIADA = "CRIADA"
    EM_TRANSITO = "EM_TRANSITO"
    ENTREGUE = "ENTREGUE"


def _agora_utc() -> datetime:
    return datetime.now(timezone.utc)


class Entrega(Base):
    """Entrega que reserva unidades de uma posição de estoque até ser confirmada."""

    __tablename__ = "entregas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    codigo_rastreamento: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    destinatario: Mapped[str] = mapped_column(String(120), nullable=False)
    estoque_id: Mapped[int] = mapped_column(ForeignKey("estoques.id", ondelete="RESTRICT"), nullable=False, index=True)
    quantidade: Mapped[int] = mapped_column(Integer, nullable=False)
    endereco_entrega: Mapped[str] = mapped_column(String(240), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=StatusEntrega.CRIADA.value)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_agora_utc)
    estoque: Mapped["Estoque"] = relationship(back_populates="entregas")
