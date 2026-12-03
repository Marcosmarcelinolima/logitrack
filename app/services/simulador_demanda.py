"""Cálculo da simulação de pico de demanda: regra de domínio pura, sem acesso ao banco.

Os pedidos são processados na ordem em que chegariam. Cada pedido sai de uma única
posição de estoque (como uma entrega real) e, se o cliente não indicar o local, sai da
posição com mais saldo disponível. A mesma regra de reserva da API é aplicada: só é
atendido o que cabe em `quantidade - reservada`, já descontando os pedidos anteriores.
"""
from collections import defaultdict
from collections.abc import Iterable
from math import ceil
from typing import Protocol

from app.dtos.simulacao import (
    PedidoSimulado,
    ResultadoPedido,
    ResultadoSimulacao,
    SimulacaoDemanda,
    SituacaoEstoque,
)

LIMITE_SALDO_BAIXO = 0.2
"""Fração do saldo físico abaixo da qual a posição gera alerta de saldo baixo."""


class _Produto(Protocol):
    id: int
    sku: str
    nome: str


class _Estoque(Protocol):
    id: int
    produto_id: int
    local: str
    quantidade: int
    reservada: int


def simular_demanda(
    dados: SimulacaoDemanda,
    produtos: Iterable[_Produto],
    estoques: Iterable[_Estoque],
) -> ResultadoSimulacao:
    produtos = list(produtos)
    estoques = list(estoques)
    produto_por_sku = {p.sku.upper(): p for p in produtos}
    produto_por_id = {p.id: p for p in produtos}
    estoques_por_produto: dict[int, list[_Estoque]] = defaultdict(list)
    for estoque in estoques:
        estoques_por_produto[estoque.produto_id].append(estoque)

    saldo = {e.id: e.quantidade - e.reservada for e in estoques}
    consumo: dict[int, int] = defaultdict(int)
    faltantes: dict[str, int] = defaultdict(int)
    resultados: list[ResultadoPedido] = []

    for ordem, pedido in enumerate(dados.pedidos, start=1):
        # round() evita que erro de ponto flutuante (10 * 1.1 = 11.000000000000002) vire 12 no ceil.
        quantidade = ceil(round(pedido.quantidade * dados.fator_pico, 6))
        produto = produto_por_sku.get(pedido.sku.upper())
        sku = produto.sku if produto else pedido.sku

        escolhido, motivo = _escolher_posicao(pedido, quantidade, produto, estoques_por_produto, saldo)
        if escolhido is None:
            resultados.append(
                ResultadoPedido(ordem=ordem, sku=sku, quantidade=quantidade, atendido=False, motivo=motivo)
            )
            faltantes[sku] += quantidade
            continue

        saldo[escolhido.id] -= quantidade
        consumo[escolhido.id] += quantidade
        resultados.append(
            ResultadoPedido(
                ordem=ordem,
                sku=sku,
                quantidade=quantidade,
                atendido=True,
                estoque_id=escolhido.id,
                local=escolhido.local,
            )
        )

    situacoes = [
        SituacaoEstoque(
            estoque_id=e.id,
            sku=produto_por_id[e.produto_id].sku,
            produto=produto_por_id[e.produto_id].nome,
            local=e.local,
            disponivel_antes=e.quantidade - e.reservada,
            consumido_na_simulacao=consumo[e.id],
            disponivel_depois=saldo[e.id],
            ruptura=saldo[e.id] == 0,
        )
        for e in estoques
    ]

    atendidos = [r for r in resultados if r.atendido]
    total = len(resultados)
    return ResultadoSimulacao(
        fator_pico=dados.fator_pico,
        total_pedidos=total,
        pedidos_atendidos=len(atendidos),
        pedidos_recusados=total - len(atendidos),
        taxa_atendimento_percentual=round(100 * len(atendidos) / total, 1) if total else 0.0,
        unidades_solicitadas=sum(r.quantidade for r in resultados),
        unidades_atendidas=sum(r.quantidade for r in atendidos),
        unidades_faltantes_por_sku=dict(faltantes),
        alertas=_alertas(situacoes, estoques, faltantes),
        pedidos=resultados,
        estoques=situacoes,
    )


def _escolher_posicao(
    pedido: PedidoSimulado,
    quantidade: int,
    produto: _Produto | None,
    estoques_por_produto: dict[int, list[_Estoque]],
    saldo: dict[int, int],
) -> tuple[_Estoque | None, str | None]:
    """Devolve a posição que atende o pedido, ou None e o motivo da recusa."""
    if produto is None:
        return None, "SKU não cadastrado."

    candidatos = estoques_por_produto[produto.id]
    if pedido.local:
        local = pedido.local.strip().casefold()
        candidatos = [e for e in candidatos if e.local.casefold() == local]
    if not candidatos:
        onde = f" em '{pedido.local}'" if pedido.local else ""
        return None, f"Produto sem posição de estoque{onde}."

    # Entre as posições possíveis, sai da que tem mais saldo livre (empate: a mais antiga).
    escolhido = max(candidatos, key=lambda e: (saldo[e.id], -e.id))
    if saldo[escolhido.id] < quantidade:
        return None, f"Saldo insuficiente: o maior disponível é {saldo[escolhido.id]} em {escolhido.local}."
    return escolhido, None


def _alertas(situacoes: list[SituacaoEstoque], estoques: list[_Estoque], faltantes: dict[str, int]) -> list[str]:
    fisico = {e.id: e.quantidade for e in estoques}
    alertas: list[str] = []
    for s in situacoes:
        if s.ruptura and s.consumido_na_simulacao > 0:
            alertas.append(f"Ruptura: {s.sku} em {s.local} ficaria sem saldo disponível.")
        elif s.ruptura:
            alertas.append(f"Ruptura: {s.sku} em {s.local} já está sem saldo disponível.")
        elif s.consumido_na_simulacao > 0 and s.disponivel_depois <= LIMITE_SALDO_BAIXO * fisico[s.estoque_id]:
            percentual = round(100 * s.disponivel_depois / fisico[s.estoque_id])
            alertas.append(
                f"Saldo baixo: {s.sku} em {s.local} ficaria com {s.disponivel_depois} unidades livres "
                f"({percentual}% do saldo físico)."
            )
    for sku, unidades in faltantes.items():
        alertas.append(f"Faltariam {unidades} unidades de {sku} para atender todos os pedidos.")
    return alertas
