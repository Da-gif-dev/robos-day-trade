"""Veto de entrada no replay de futuros. Limites são fixados pelo operador."""

from dataclasses import dataclass, fields
from math import isfinite


@dataclass(frozen=True, slots=True)
class WinRiskPolicy:
    initial_cash: float = 25_000.0
    equity_floor: float = 5_000.0
    max_notional: float = 100_000.0
    trade_loss: float = 160.0
    daily_loss: float = 250.0
    weekly_loss: float | None = None
    max_trades: int = 4
    max_chase_ticks: int = 20
    virtual_margin: float = 0.0
    kill_switch: bool = False

    def __post_init__(self) -> None:
        amounts = (self.initial_cash, self.equity_floor, self.max_notional, self.trade_loss, self.daily_loss,
                   self.virtual_margin)
        if (not all(type(amount) in (int, float) and isfinite(amount) for amount in amounts)
                or min(self.max_notional, self.trade_loss, self.daily_loss) <= 0
                or min(self.equity_floor, self.virtual_margin) < 0
                or self.initial_cash <= max(self.equity_floor, self.virtual_margin)):
            raise ValueError("limites monetários do WIN inválidos")
        if self.weekly_loss is not None and (type(self.weekly_loss) not in (int, float)
                                             or not isfinite(self.weekly_loss) or self.weekly_loss <= 0):
            raise ValueError("limite semanal inválido")
        if (type(self.max_trades) is not int or self.max_trades < 1
                or type(self.max_chase_ticks) is not int or self.max_chase_ticks < 0
                or type(self.kill_switch) is not bool):
            raise ValueError("controles de execução do WIN inválidos")

    @classmethod
    def configured(cls, values: dict) -> "WinRiskPolicy":
        if set(values) - {field.name for field in fields(cls)}:
            raise ValueError("chave desconhecida na política de risco")
        return cls(**values)

    def halt(self, *, cash: float, day_open: float, week_open: float, trades: int) -> str | None:
        if self.kill_switch:
            return "kill_switch"
        if cash - day_open <= -self.daily_loss:
            return "limite_perda_diaria"
        if self.weekly_loss is not None and cash - week_open <= -self.weekly_loss:
            return "limite_perda_semanal"
        if trades >= self.max_trades:
            return "limite_operacoes_diarias"
        return None

    def veto(
        self, *, loss: float, gain: float, cash: float, day_open: float, week_open: float, notional: float,
    ) -> str | None:
        if self.kill_switch:
            return "kill_switch"
        if not all(isfinite(value) for value in (loss, gain, cash, day_open, week_open, notional)) or min(loss, notional) <= 0:
            return "estado_ou_preco_invalido"
        if self.weekly_loss is not None and loss > self.weekly_loss + cash - week_open:
            return "orcamento_semanal_insuficiente"
        if loss > min(self.trade_loss, self.daily_loss + cash - day_open) or gain < 0.75 * loss:
            return "limite_de_risco_ou_retorno"
        if cash < self.equity_floor + loss or notional > self.max_notional:
            return "piso_de_patrimonio_ou_nocional"
        if cash < self.virtual_margin + loss:
            return "margem_virtual_insuficiente"
        return None


LEGACY_WIN_RISK = WinRiskPolicy()
DESK_WIN_RISK = WinRiskPolicy(weekly_loss=750.0)
