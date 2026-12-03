"""DTOs de entrada, filtro e saída de produtos."""
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProdutoCriacao(BaseModel):
    """Dados obrigatórios para cadastrar um produto."""

    nome: str = Field(min_length=2, max_length=120)
    sku: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9-]+$")
    unidade: str = Field(min_length=1, max_length=20)

    @field_validator("nome", "unidade", mode="before")
    @classmethod
    def remover_espacos_externos(cls, valor: object) -> object:
        return valor.strip() if isinstance(valor, str) else valor


class ProdutoAtualizacao(ProdutoCriacao):
    """Dados completos que substituem o cadastro do produto (PUT)."""


class ProdutoFiltro(BaseModel):
    """Filtros opcionais da listagem de produtos."""

    nome: str | None = None
    sku: str | None = None
    unidade: str | None = None


class ProdutoSaida(BaseModel):
    """Representação pública de um produto."""

    id: int
    nome: str
    sku: str
    unidade: str
    model_config = ConfigDict(from_attributes=True)
