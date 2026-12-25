"""Janelas de aquisição pré-especificadas para o estudo Renko 6R do WIN."""

from dataclasses import dataclass
from datetime import date, timedelta

PLAN = "win-renko-2025-2026-v1"


@dataclass(frozen=True, slots=True)
class CalendarBlock:
    first: date
    last: date
    roll: date
    before_roll: str
    after_roll: str
    exclusions: frozenset[date]

    def sessions(self) -> dict[date, str]:
        dates = (self.first + timedelta(days=offset) for offset in range((self.last - self.first).days + 1))
        return {day: self.before_roll if day < self.roll else self.after_roll for day in dates
                if day.weekday() < 5 and day not in self.exclusions}


RENKO_PRIOR = CalendarBlock(date(2025, 9, 5), date(2025, 11, 28), date(2025, 10, 16), "WINV25", "WINZ25",
                            frozenset({date(2025, 11, 20)}))
CONFIRMATION = CalendarBlock(date(2026, 1, 2), date(2026, 3, 31), date(2026, 2, 19), "WING26", "WINJ26",
                             frozenset(date(2026, 2, day) for day in (16, 17, 18)))
BLOCKS = {"renko-prior": RENKO_PRIOR, "confirmation": CONFIRMATION}
