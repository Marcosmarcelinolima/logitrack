"""Rotas HTTP do CRUD de posições de estoque."""
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.paginacao import Paginacao, parametros_paginacao
from app.dtos.estoque import EstoqueAtualizacao, EstoqueCriacao, EstoqueFiltro, EstoqueSaida
from app.dtos.pagina import Pagina
from app.services.estoque import EstoqueService

router = APIRouter(prefix="/api/estoques", tags=["Estoques"])


@router.post("", response_model=EstoqueSaida, status_code=status.HTTP_201_CREATED, summary="Abrir posição de estoque")
def criar(dados: EstoqueCriacao, db: Session = Depends(get_db)):
    return EstoqueService(db).criar(dados)


@router.get("", response_model=Pagina[EstoqueSaida], summary="Listar estoques (filtros, paginação e ordenação)")
def listar(
    produto_id: int | None = Query(None, gt=0, description="Somente posições deste produto."),
    local: str | None = Query(None, description="Parte do nome do local, sem diferenciar maiúsculas."),
    somente_disponivel: bool = Query(False, description="Se true, só posições com saldo disponível > 0."),
    paginacao: Paginacao = Depends(parametros_paginacao),
    db: Session = Depends(get_db),
):
    filtro = EstoqueFiltro(produto_id=produto_id, local=local, somente_disponivel=somente_disponivel)
    return EstoqueService(db).listar(filtro, paginacao)


@router.get("/{id}", response_model=EstoqueSaida, summary="Buscar posição por ID")
def buscar(id: int, db: Session = Depends(get_db)):
    return EstoqueService(db).buscar(id)


@router.patch("/{id}", response_model=EstoqueSaida, summary="Ajustar saldo físico")
def atualizar(id: int, dados: EstoqueAtualizacao, db: Session = Depends(get_db)):
    return EstoqueService(db).atualizar(id, dados)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response, summary="Excluir posição")
def excluir(id: int, db: Session = Depends(get_db)):
    EstoqueService(db).excluir(id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
