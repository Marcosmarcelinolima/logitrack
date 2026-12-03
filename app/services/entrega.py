"""Regras de reserva, alteração, cancelamento, despacho e confirmação de entregas."""
from sqlalchemy.orm import Session

from app.core.errors import RecursoNaoEncontrado, RegraDeNegocioViolada
from app.core.paginacao import Paginacao
from app.dtos.entrega import EntregaAtualizacao, EntregaCriacao, EntregaFiltro, EntregaSaida
from app.dtos.pagina import Pagina
from app.entities.entrega import Entrega, StatusEntrega
from app.entities.estoque import Estoque
from app.mappers.entrega import EntregaMapper
from app.repositories.entrega import EntregaRepository
from app.repositories.estoque import EstoqueRepository


class EntregaService:
    """Aplica as regras de reserva atômica e do fluxo CRIADA → EM_TRANSITO → ENTREGUE."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = EntregaRepository(db)
        self.estoques = EstoqueRepository(db)

    def criar(self, dados: EntregaCriacao) -> EntregaSaida:
        if self.repo.por_codigo(dados.codigo_rastreamento):
            raise RegraDeNegocioViolada("O código de rastreamento já está em uso.")

        estoque = self.estoques.por_id(dados.estoque_id, bloquear=True)
        if not estoque:
            raise RecursoNaoEncontrado(f"Estoque {dados.estoque_id} não encontrado.")

        disponivel = estoque.quantidade - estoque.reservada
        if dados.quantidade > disponivel:
            raise RegraDeNegocioViolada(
                f"Estoque insuficiente: disponíveis {disponivel}, solicitadas {dados.quantidade}."
            )

        try:
            # Reserva e criação são confirmadas na mesma transação.
            estoque.reservada += dados.quantidade
            entrega = self.repo.salvar(EntregaMapper.para_entidade(dados))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return EntregaMapper.para_saida(entrega)

    def listar(self, filtro: EntregaFiltro, paginacao: Paginacao) -> Pagina[EntregaSaida]:
        entregas, total = self.repo.buscar_pagina(filtro, paginacao)
        return Pagina[EntregaSaida].montar([EntregaMapper.para_saida(e) for e in entregas], paginacao, total)

    def buscar(self, id: int) -> EntregaSaida:
        entrega = self.repo.por_id(id)
        if not entrega:
            raise RecursoNaoEncontrado(f"Entrega {id} não encontrada.")
        return EntregaMapper.para_saida(entrega)

    def atualizar(self, id: int, dados: EntregaAtualizacao) -> EntregaSaida:
        entrega = self._bloquear_entrega(id)
        if entrega.status != StatusEntrega.CRIADA:
            raise RegraDeNegocioViolada("Só é possível alterar uma entrega no estado CRIADA.")

        estoque = self._bloquear_estoque(entrega.estoque_id)
        diferenca = dados.quantidade - entrega.quantidade
        disponivel = estoque.quantidade - estoque.reservada
        if diferenca > disponivel:
            raise RegraDeNegocioViolada(
                f"Estoque insuficiente para aumentar a entrega: disponíveis {disponivel}, "
                f"adicionais solicitadas {diferenca}."
            )

        try:
            # A reserva acompanha a nova quantidade (aumenta ou devolve unidades ao estoque).
            estoque.reservada += diferenca
            entrega.destinatario = dados.destinatario
            entrega.endereco_entrega = dados.endereco_entrega
            entrega.quantidade = dados.quantidade
            self.db.commit()
            self.db.refresh(entrega)
        except Exception:
            self.db.rollback()
            raise
        return EntregaMapper.para_saida(entrega)

    def excluir(self, id: int) -> None:
        entrega = self._bloquear_entrega(id)
        if entrega.status != StatusEntrega.CRIADA:
            raise RegraDeNegocioViolada(
                "Só entregas no estado CRIADA podem ser excluídas; despachadas e entregues fazem parte do histórico."
            )

        estoque = self._bloquear_estoque(entrega.estoque_id)
        try:
            # Cancelar a entrega devolve a reserva para o saldo disponível.
            estoque.reservada -= entrega.quantidade
            self.repo.excluir(entrega)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def despachar(self, id: int) -> EntregaSaida:
        entrega = self._bloquear_entrega(id)
        if entrega.status != StatusEntrega.CRIADA:
            raise RegraDeNegocioViolada("Só é possível despachar uma entrega no estado CRIADA.")

        try:
            entrega.status = StatusEntrega.EM_TRANSITO.value
            self.db.commit()
            self.db.refresh(entrega)
        except Exception:
            self.db.rollback()
            raise
        return EntregaMapper.para_saida(entrega)

    def confirmar_entrega(self, id: int) -> EntregaSaida:
        entrega = self._bloquear_entrega(id)
        if entrega.status != StatusEntrega.EM_TRANSITO:
            raise RegraDeNegocioViolada("A entrega precisa estar EM_TRANSITO antes da confirmação.")

        estoque = self._bloquear_estoque(entrega.estoque_id)
        try:
            # O estado verificado sob bloqueio impede uma segunda baixa.
            estoque.quantidade -= entrega.quantidade
            estoque.reservada -= entrega.quantidade
            entrega.status = StatusEntrega.ENTREGUE.value
            self.db.commit()
            self.db.refresh(entrega)
        except Exception:
            self.db.rollback()
            raise
        return EntregaMapper.para_saida(entrega)

    def _bloquear_entrega(self, id: int) -> Entrega:
        entrega = self.repo.por_id_bloqueando(id)
        if not entrega:
            raise RecursoNaoEncontrado(f"Entrega {id} não encontrada.")
        return entrega

    def _bloquear_estoque(self, id: int) -> Estoque:
        estoque = self.estoques.por_id(id, bloquear=True)
        if not estoque:
            raise RecursoNaoEncontrado(f"Estoque {id} não encontrado.")
        return estoque
