"""Rotas da aplicação prática: Simulação de Cenários."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.dtos.simulacao import ResultadoSimulacao, SimulacaoDemanda
from app.services.simulacao import SimulacaoService

router = APIRouter(prefix="/api/simulacoes", tags=["Simulação de cenários"])


@router.post(
    "/demanda",
    response_model=ResultadoSimulacao,
    summary="Simular pico de demanda sobre o estoque atual (não grava nada)",
)
def simular_demanda(dados: SimulacaoDemanda, db: Session = Depends(get_db)):
    return SimulacaoService(db).simular_demanda(dados)
