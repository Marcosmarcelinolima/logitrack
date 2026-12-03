"""Regras e casos de uso do catálogo de produtos."""
from sqlalchemy.orm import Session

from app.core.errors import RecursoNaoEncontrado, RegraDeNegocioViolada
from app.core.paginacao import Paginacao
from app.dtos.pagina import Pagina
from app.dtos.produto import ProdutoAtualizacao, ProdutoCriacao, ProdutoFiltro, ProdutoSaida
from app.entities.produto import Produto
from app.mappers.produto import ProdutoMapper
from app.repositories.estoque import EstoqueRepository
from app.repositories.produto import ProdutoRepository


class ProdutoService:
    """CRUD de produtos com SKU único e exclusão protegida por estoque existente."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = ProdutoRepository(db)
        self.estoques = EstoqueRepository(db)

    def criar(self, dados: ProdutoCriacao) -> ProdutoSaida:
        if self.repo.por_sku(dados.sku):
            raise RegraDeNegocioViolada("Já existe um produto cadastrado com este SKU.")
        try:
            produto = self.repo.salvar(ProdutoMapper.para_entidade(dados))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return ProdutoMapper.para_saida(produto)

    def listar(self, filtro: ProdutoFiltro, paginacao: Paginacao) -> Pagina[ProdutoSaida]:
        produtos, total = self.repo.buscar_pagina(filtro, paginacao)
        return Pagina[ProdutoSaida].montar([ProdutoMapper.para_saida(p) for p in produtos], paginacao, total)

    def buscar(self, id: int) -> ProdutoSaida:
        return ProdutoMapper.para_saida(self._obter(id))

    def atualizar(self, id: int, dados: ProdutoAtualizacao) -> ProdutoSaida:
        produto = self._obter(id)
        outro = self.repo.por_sku(dados.sku)
        if outro and outro.id != id:
            raise RegraDeNegocioViolada("Já existe outro produto cadastrado com este SKU.")
        try:
            produto.nome = dados.nome
            produto.sku = dados.sku
            produto.unidade = dados.unidade
            self.db.commit()
            self.db.refresh(produto)
        except Exception:
            self.db.rollback()
            raise
        return ProdutoMapper.para_saida(produto)

    def excluir(self, id: int) -> None:
        produto = self._obter(id)
        if self.estoques.existe_para_produto(id):
            raise RegraDeNegocioViolada(
                "O produto possui posições de estoque e não pode ser excluído. Exclua as posições antes."
            )
        try:
            self.repo.excluir(produto)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def _obter(self, id: int) -> Produto:
        produto = self.repo.por_id(id)
        if not produto:
            raise RecursoNaoEncontrado(f"Produto {id} não encontrado.")
        return produto
