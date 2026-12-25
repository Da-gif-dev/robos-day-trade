"""Especificações de mercado e recortes de pesquisa por instrumento."""

from dataclasses import dataclass
from datetime import time

from .market_data import SessionSpec


@dataclass(frozen=True, slots=True)
class Costs:
    slip_ticks: int
    fee_per_side: float
    delay: int
    spread_ticks_per_side: int = 0
    exchange_fee_per_side: float = 0.0

    @property
    def price_ticks(self) -> int:
        return self.slip_ticks + self.spread_ticks_per_side

    @property
    def fee(self) -> float:
        return self.fee_per_side + self.exchange_fee_per_side


@dataclass(frozen=True, slots=True)
class InstrumentSpec:
    symbol: str
    venue: str
    currency: str
    tick_size: int
    point_value: float
    research_session: SessionSpec
    base_costs: Costs
    stress_costs: Costs
    margin_rule: str
    calendar: str
    expiry: str
    roll: str
    execution: str
    restrictions: str

    @property
    def tick_value(self) -> float:
        return self.tick_size * self.point_value


WIN = InstrumentSpec(
    symbol="WIN", venue="B3", currency="BRL", tick_size=5, point_value=0.20,
    research_session=SessionSpec(start=time(9), end=time(17)),
    base_costs=Costs(0, 0.35, 0, 1, 0.15), stress_costs=Costs(1, 0.70, 1, 1, 0.30),
    margin_rule="margem virtual configurável; margem exigida e liquidação da corretora são externas",
    calendar="B3, America/Sao_Paulo; o recorte local exige 480 minutos completos (UTC−03:00)",
    expiry="quarta-feira mais próxima do dia 15 nos meses pares, conforme calendário da B3",
    roll="um vencimento individual por sessão, sem ajuste de preço; mapa pertence ao dataset",
    execution="um contrato virtual, pesquisa em M1 e custos por perfil",
    restrictions="mercado com alavancagem; requisitos de margem e liquidação variam pela corretora",
)
