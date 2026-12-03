"""DTOs de entrada, filtro e saída de entregas."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.entities.entrega import StatusEntrega


def _sem_espacos_externos(valor: object) -> object:
    # Remove espaços externos antes de validar o tamanho; mantém os internos.
    return valor.strip() if isinstance(valor, str) else valor


class EntregaCriacao(BaseModel):
    """Dados para criar uma entrega, reservando estoque."""

    codigo_rastreamento: str = Field(min_length=4, max_length=50, pattern=r"^[A-Za-z0-9-]+$")
    destinatario: str = Field(min_length=2, max_length=120)
    estoque_id: int = Field(gt=0)
    quantidade: int = Field(gt=0)
    endereco_entrega: str = Field(min_length=5, max_length=240)

    @field_validator("destinatario", "endereco_entrega", mode="before")
    @classmethod
    def remover_espacos_externos(cls, valor: object) -> object:
        return _sem_espacos_externos(valor)


class EntregaAtualizacao(BaseModel):
    """Dados alteráveis enquanto a entrega está CRIADA (PUT). A reserva acompanha a nova quantidade."""

    destinatario: str = Field(min_length=2, max_length=120)
    quantidade: int = Field(gt=0)
    endereco_entrega: str = Field(min_length=5, max_length=240)

    @field_validator("destinatario", "endereco_entrega", mode="before")
    @classmethod
    def remover_espacos_externos(cls, valor: object) -> object:
        return _sem_espacos_externos(valor)


class EntregaFiltro(BaseModel):
    """Filtros opcionais da listagem de entregas."""

    status: StatusEntrega | None = None
    destinatario: str | None = None
    codigo_rastreamento: str | None = None
    estoque_id: int | None = None


class TransicaoEntrega(BaseModel):
    """Aceita uma observação opcional, sem efeito no status."""

    observacao: str | None = Field(default=None, max_length=240)


class EntregaSaida(BaseModel):
    """Dados das respostas de entrega."""

    id: int
    codigo_rastreamento: str
    destinatario: str
    estoque_id: int
    quantidade: int
    endereco_entrega: str
    status: str
    criada_em: datetime
    model_config = ConfigDict(from_attributes=True)
