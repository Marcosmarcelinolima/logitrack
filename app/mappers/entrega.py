"""Converte entre os DTOs e a entidade Entrega."""
from app.dtos.entrega import EntregaCriacao, EntregaSaida
from app.entities.entrega import Entrega, StatusEntrega


class EntregaMapper:
    """Converte entre os DTOs e a entidade de entrega."""

    @staticmethod
    def para_entidade(dados: EntregaCriacao) -> Entrega:
        return Entrega(**dados.model_dump(), status=StatusEntrega.CRIADA.value)

    @staticmethod
    def para_saida(entidade: Entrega) -> EntregaSaida:
        return EntregaSaida.model_validate(entidade)
