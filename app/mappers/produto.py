"""Converte entre os DTOs e a entidade Produto."""
from app.dtos.produto import ProdutoCriacao, ProdutoSaida
from app.entities.produto import Produto


class ProdutoMapper:
    """Centraliza a conversão da entidade Produto para a API e vice-versa."""

    @staticmethod
    def para_entidade(dados: ProdutoCriacao) -> Produto:
        return Produto(**dados.model_dump())

    @staticmethod
    def para_saida(entidade: Produto) -> ProdutoSaida:
        return ProdutoSaida.model_validate(entidade)
