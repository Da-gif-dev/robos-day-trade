"""Renko por negócios ordenados e sinal de pullback nas MME 21/72."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

MID_TREND_PERIOD = 42
WAVE_PERIODS = (9, 21, 42, 66)


@dataclass(frozen=True, slots=True)
class Brick:
    opening: int
    close: int
    side: int


class RenkoBuilder:
    """Preços em ticks inteiros. O fechamento só muda ao observar o negócio."""

    def __init__(self, size: int = 6) -> None:
        if not 2 <= size <= 250:
            raise ValueError("tamanho Renko deve estar entre 2R e 250R")
        self.size = size
        self.close: int | None = None
        self.side = 0

    def update(self, price: int) -> tuple[Brick, ...]:
        if not isinstance(price, int) or price <= 0:
            raise ValueError("Renko exige preço positivo em ticks inteiros")
        if self.close is None:
            self.close = price
            return ()
        if abs(price - self.close) > self.size * 2048:
            raise ValueError("variação de preço anormal para a sequência Renko")
        bricks = []
        while price != self.close:
            side = 1 if price > self.close else -1
            distance = self.size if self.side in (0, side) else 2 * self.size - 1
            if abs(price - self.close) < distance:
                break
            self.close += side * distance
            self.side = side
            bricks.append(Brick(self.close - side * (self.size - 1), self.close, side))
        return tuple(bricks)


class PullbackRenko:
    """Média 21 como preço limite, média 72 e MACD como filtros de direção."""

    def __init__(self) -> None:
        self.means: dict[int, float] = {}
        self.count = 0
        self.side = 0
        self.trend_started: datetime | None = None
        self.last_close: int | None = None
        self.atr: float | None = None
        self.macd_signal = 0.0

    def update(self, bricks: tuple[Brick, ...], stamp: datetime, price: int) -> tuple[int, int] | None:
        for brick in bricks:
            self.count += 1
            for length in (9, 12, 20, 21, 26, MID_TREND_PERIOD, 55, 66, 72):
                previous = self.means.get(length, brick.close)
                self.means[length] = previous + 2 * (brick.close - previous) / (length + 1)
            line = self.means[26] - self.means[55]
            self.macd_signal += (line - self.macd_signal) / 5  # MME 9 da linha 26/55.
            if self.last_close is None:
                self.last_close = brick.opening
            span = max(brick.close, brick.opening, self.last_close) - min(brick.close, brick.opening, self.last_close)
            self.atr = span if self.atr is None else self.atr + (span - self.atr) / 20
            self.last_close = brick.close
            gap = self.means[21] - self.means[72]
            trend = (gap > 0) - (gap < 0)
            if self.count < 72:
                continue
            if trend != self.side:
                self.side, self.trend_started = trend, stamp
        return self.limit_candidate(stamp, price)

    def limit_candidate(self, stamp: datetime, price: int, *, period: int = 21,
                        histogram: bool = False, aligned_mid: bool = False,
                        wave_alignment: bool = False) -> tuple[int, int] | None:
        if not self.side or self.trend_started is None or stamp - self.trend_started < timedelta(hours=1):
            return None
        momentum = self.means[12] - self.means[26]
        if histogram:
            momentum = self.means[26] - self.means[55] - self.macd_signal
        if aligned_mid:
            middle = self.means[MID_TREND_PERIOD]
            if min(self.side * (self.means[21] - middle), self.side * (middle - self.means[72])) <= 0:
                return None
        if wave_alignment:
            aligned = all(self.side * (self.means[fast] - self.means[slow]) > 0
                          for fast, slow in zip(WAVE_PERIODS, WAVE_PERIODS[1:]))
            if not aligned:
                return None
        mean = self.means[period]
        limit = math.floor(mean) if self.side == 1 else math.ceil(mean)
        if min(self.side * momentum, self.side * (price - limit)) <= 0:
            return None
        return self.side, limit

    def keltner_target(self, side: int) -> int:
        if self.atr is None:
            raise ValueError("aguarde o primeiro tijolo para calcular Keltner")
        band = self.means[20] + side * 2.5 * self.atr
        return math.floor(band) if side > 0 else math.ceil(band)
