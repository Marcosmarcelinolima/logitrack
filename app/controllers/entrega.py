"""Rotas HTTP de entregas: CRUD e transições de rastreamento."""
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.paginacao import Paginacao, parametros_paginacao
from app.dtos.entrega import EntregaAtualizacao, EntregaCriacao, EntregaFiltro, EntregaSaida, TransicaoEntrega
from app.dtos.pagina import Pagina
from app.entities.entrega import StatusEntrega
from app.services.entrega import EntregaService

router = APIRouter(prefix="/api/entregas", tags=["Entregas"])


@router.post("", response_model=EntregaSaida, status_code=status.HTTP_201_CREATED, summary="Criar entrega (reserva estoque)")
def criar(dados: EntregaCriacao, db: Session = Depends(get_db)):
    return EntregaService(db).criar(dados)


@router.get("", response_model=Pagina[EntregaSaida], summary="Listar entregas (filtros, paginação e ordenação)")
def listar(
    status_entrega: StatusEntrega | None = Query(None, alias="status", description="CRIADA, EM_TRANSITO ou ENTREGUE."),
    destinatario: str | None = Query(None, description="Parte do nome do destinatário."),
    codigo_rastreamento: str | None = Query(None, description="Código de rastreamento exato."),
    estoque_id: int | None = Query(None, gt=0, description="Somente entregas desta posição de estoque."),
    paginacao: Paginacao = Depends(parametros_paginacao),
    db: Session = Depends(get_db),
):
    filtro = EntregaFiltro(
        status=status_entrega,
        destinatario=destinatario,
        codigo_rastreamento=codigo_rastreamento,
        estoque_id=estoque_id,
    )
    return EntregaService(db).listar(filtro, paginacao)


@router.get("/{id}", response_model=EntregaSaida, summary="Buscar entrega por ID")
def buscar(id: int, db: Session = Depends(get_db)):
    return EntregaService(db).buscar(id)


@router.put("/{id}", response_model=EntregaSaida, summary="Alterar entrega CRIADA (ajusta a reserva)")
def atualizar(id: int, dados: EntregaAtualizacao, db: Session = Depends(get_db)):
    return EntregaService(db).atualizar(id, dados)


@router.delete(
    "/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Excluir (cancelar) entrega CRIADA e liberar a reserva",
)
def excluir(id: int, db: Session = Depends(get_db)):
    EntregaService(db).excluir(id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{id}/despachar", response_model=EntregaSaida, summary="Despachar entrega (CRIADA → EM_TRANSITO)")
def despachar(id: int, dados: TransicaoEntrega | None = None, db: Session = Depends(get_db)):
    return EntregaService(db).despachar(id)


@router.post(
    "/{id}/confirmar-entrega",
    response_model=EntregaSaida,
    summary="Confirmar entrega (EM_TRANSITO → ENTREGUE) e baixar estoque",
)
def confirmar_entrega(id: int, dados: TransicaoEntrega | None = None, db: Session = Depends(get_db)):
    return EntregaService(db).confirmar_entrega(id)
