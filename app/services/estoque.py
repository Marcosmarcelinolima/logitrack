"""Regras para cadastro, consulta, ajuste protegido e exclusão de estoque."""
from sqlalchemy.orm import Session

from app.core.errors import RecursoNaoEncontrado, RegraDeNegocioViolada
from app.core.paginacao import Paginacao
from app.dtos.estoque import EstoqueAtualizacao, EstoqueCriacao, EstoqueFiltro, EstoqueSaida
from app.dtos.pagina import Pagina
from app.entities.estoque import Estoque
from app.mappers.estoque import EstoqueMapper
from app.repositories.entrega import EntregaRepository
from app.repositories.estoque import EstoqueRepository
from app.repositories.produto import ProdutoRepository


class EstoqueService:
    """Coordena o estoque e impede alterações que invalidem reservas ou o histórico de entregas."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = EstoqueRepository(db)
        self.produtos = ProdutoRepository(db)
        self.entregas = EntregaRepository(db)

    def criar(self, dados: EstoqueCriacao) -> EstoqueSaida:
        if not self.produtos.por_id(dados.produto_id):
            raise RecursoNaoEncontrado(f"Produto {dados.produto_id} não encontrado.")
        if self.repo.por_produto_local(dados.produto_id, dados.local):
            raise RegraDeNegocioViolada("Já existe uma posição deste produto neste local.")
        try:
            estoque = self.repo.salvar(EstoqueMapper.para_entidade(dados))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return EstoqueMapper.para_saida(estoque)

    def listar(self, filtro: EstoqueFiltro, paginacao: Paginacao) -> Pagina[EstoqueSaida]:
        estoques, total = self.repo.buscar_pagina(filtro, paginacao)
        return Pagina[EstoqueSaida].montar([EstoqueMapper.para_saida(e) for e in estoques], paginacao, total)

    def buscar(self, id: int) -> EstoqueSaida:
        return EstoqueMapper.para_saida(self._obter(id))

    def atualizar(self, id: int, dados: EstoqueAtualizacao) -> EstoqueSaida:
        estoque = self._obter(id, bloquear=True)
        if dados.quantidade < estoque.reservada:
            raise RegraDeNegocioViolada(
                f"Saldo não pode ficar abaixo das {estoque.reservada} unidades reservadas."
            )
        try:
            estoque.quantidade = dados.quantidade
            self.db.commit()
            self.db.refresh(estoque)
        except Exception:
            self.db.rollback()
            raise
        return EstoqueMapper.para_saida(estoque)

    def excluir(self, id: int) -> None:
        estoque = self._obter(id, bloquear=True)
        if self.entregas.existe_para_estoque(id):
            raise RegraDeNegocioViolada(
                "A posição possui entregas registradas e não pode ser excluída, para preservar o rastreamento."
            )
        try:
            self.repo.excluir(estoque)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def _obter(self, id: int, bloquear: bool = False) -> Estoque:
        estoque = self.repo.por_id(id, bloquear=bloquear)
        if not estoque:
            raise RecursoNaoEncontrado(f"Estoque {id} não encontrado.")
        return estoque
