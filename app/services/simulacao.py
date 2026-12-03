"""Caso de uso da simulação de cenários: carrega os dados reais e roda o simulador."""
from sqlalchemy.orm import Session

from app.dtos.simulacao import ResultadoSimulacao, SimulacaoDemanda
from app.repositories.estoque import EstoqueRepository
from app.repositories.produto import ProdutoRepository
from app.services.simulador_demanda import simular_demanda


class SimulacaoService:
    """Simula um pico de demanda sobre o estoque atual, sem reservar nem gravar nada."""

    def __init__(self, db: Session):
        self.produtos = ProdutoRepository(db)
        self.estoques = EstoqueRepository(db)

    def simular_demanda(self, dados: SimulacaoDemanda) -> ResultadoSimulacao:
        skus = sorted({pedido.sku for pedido in dados.pedidos})
        produtos = self.produtos.por_skus(skus)
        estoques = self.estoques.por_produtos([p.id for p in produtos]) if produtos else []
        return simular_demanda(dados, produtos, estoques)
