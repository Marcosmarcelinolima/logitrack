"""Rotas HTTP do CRUD de produtos."""
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.paginacao import Paginacao, parametros_paginacao
from app.dtos.pagina import Pagina
from app.dtos.produto import ProdutoAtualizacao, ProdutoCriacao, ProdutoFiltro, ProdutoSaida
from app.services.produto import ProdutoService

router = APIRouter(prefix="/api/produtos", tags=["Produtos"])


@router.post("", response_model=ProdutoSaida, status_code=status.HTTP_201_CREATED, summary="Cadastrar produto")
def criar(dados: ProdutoCriacao, db: Session = Depends(get_db)):
    return ProdutoService(db).criar(dados)


@router.get("", response_model=Pagina[ProdutoSaida], summary="Listar produtos (filtros, paginação e ordenação)")
def listar(
    nome: str | None = Query(None, description="Parte do nome, sem diferenciar maiúsculas."),
    sku: str | None = Query(None, description="SKU exato, sem diferenciar maiúsculas."),
    unidade: str | None = Query(None, description="Unidade exata, ex.: pacote."),
    paginacao: Paginacao = Depends(parametros_paginacao),
    db: Session = Depends(get_db),
):
    filtro = ProdutoFiltro(nome=nome, sku=sku, unidade=unidade)
    return ProdutoService(db).listar(filtro, paginacao)


@router.get("/{id}", response_model=ProdutoSaida, summary="Buscar produto por ID")
def buscar(id: int, db: Session = Depends(get_db)):
    return ProdutoService(db).buscar(id)


@router.put("/{id}", response_model=ProdutoSaida, summary="Atualizar produto")
def atualizar(id: int, dados: ProdutoAtualizacao, db: Session = Depends(get_db)):
    return ProdutoService(db).atualizar(id, dados)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response, summary="Excluir produto")
def excluir(id: int, db: Session = Depends(get_db)):
    ProdutoService(db).excluir(id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
