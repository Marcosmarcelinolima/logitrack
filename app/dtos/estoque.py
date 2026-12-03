"""DTOs para criar, ajustar, filtrar e consultar posições de estoque."""
from pydantic import BaseModel, ConfigDict, Field, field_validator


class EstoqueCriacao(BaseModel):
    """Dados para abrir uma posição de estoque de um produto em um local."""

    produto_id: int = Field(gt=0)
    local: str = Field(min_length=2, max_length=120)
    quantidade: int = Field(ge=0)

    @field_validator("local", mode="before")
    @classmethod
    def remover_espacos_externos(cls, valor: object) -> object:
        return valor.strip() if isinstance(valor, str) else valor


class EstoqueAtualizacao(BaseModel):
    """Novo saldo físico desejado para a posição."""

    quantidade: int = Field(ge=0)


class EstoqueFiltro(BaseModel):
    """Filtros opcionais da listagem de estoques."""

    produto_id: int | None = None
    local: str | None = None
    somente_disponivel: bool = False


class EstoqueSaida(BaseModel):
    """Saldo físico, reservado e disponível de uma posição."""

    id: int
    produto_id: int
    local: str
    quantidade: int
    reservada: int
    disponivel: int
    model_config = ConfigDict(from_attributes=True)
