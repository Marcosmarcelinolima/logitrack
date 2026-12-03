"""DTOs da simulação de pico de demanda (aplicação prática: Simulação de Cenários)."""
from pydantic import BaseModel, Field


class PedidoSimulado(BaseModel):
    """Um pedido hipotético: quanto de um produto um cliente pediria."""

    sku: str = Field(min_length=2, max_length=40, description="SKU do produto pedido.")
    quantidade: int = Field(gt=0, description="Unidades pedidas, antes de aplicar o fator de pico.")
    local: str | None = Field(
        default=None,
        max_length=120,
        description="Local de onde o pedido deve sair. Se omitido, usa o local com mais saldo disponível.",
    )


class SimulacaoDemanda(BaseModel):
    """Lote de pedidos hipotéticos, processados na ordem em que chegam."""

    pedidos: list[PedidoSimulado] = Field(min_length=1, max_length=500)
    fator_pico: float = Field(
        default=1.0,
        gt=0,
        le=10,
        description="Multiplica todas as quantidades. Ex.: 1.5 simula uma demanda 50% maior.",
    )


class ResultadoPedido(BaseModel):
    """O que aconteceria com cada pedido."""

    ordem: int
    sku: str
    quantidade: int
    atendido: bool
    estoque_id: int | None = None
    local: str | None = None
    motivo: str | None = None


class SituacaoEstoque(BaseModel):
    """Saldo de uma posição antes e depois da simulação."""

    estoque_id: int
    sku: str
    produto: str
    local: str
    disponivel_antes: int
    consumido_na_simulacao: int
    disponivel_depois: int
    ruptura: bool


class ResultadoSimulacao(BaseModel):
    """Resumo do cenário: atendimento, rupturas e alertas. Nada é gravado no banco."""

    fator_pico: float
    total_pedidos: int
    pedidos_atendidos: int
    pedidos_recusados: int
    taxa_atendimento_percentual: float
    unidades_solicitadas: int
    unidades_atendidas: int
    unidades_faltantes_por_sku: dict[str, int]
    alertas: list[str]
    pedidos: list[ResultadoPedido]
    estoques: list[SituacaoEstoque]
