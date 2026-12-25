import csv
import io
import tempfile
import unittest
from collections import Counter
from datetime import date, datetime, time, timedelta
from pathlib import Path

from daytrade_bot.win_intake import expected_sessions, normalize
from daytrade_bot.win_replay import WINDOW


class WinIntakeTest(unittest.TestCase):
    def write_prints(self, path, *, missing_date=None, skip_minute=False, wrong_contract=False, block="confirmation"):
        with path.open("w", newline="", encoding="utf-8") as out:
            writer = csv.writer(out)
            writer.writerow(("timestamp", "symbol", "price", "quantity"))
            for index, (day, symbol) in enumerate(expected_sessions(block).items()):
                if day == missing_date:
                    continue
                if wrong_contract and index == 0:
                    symbol = "WINJ26"
                start = datetime.combine(day, time(9), WINDOW.tz)
                for minute in range(WINDOW.bars):
                    if index == 0 and minute == 1 and skip_minute:
                        continue
                    stamp = start + timedelta(minutes=minute)
                    writer.writerow((stamp.isoformat(), symbol, 150_000, 2))
                    if minute == 0:
                        writer.writerow((stamp.isoformat(), symbol, 149_995, 3))
                        writer.writerow(((stamp + timedelta(seconds=1)).isoformat(), symbol, 150_005, 4))

    def test_exact_calendar_and_open_high_low_close_quantity(self):
        calendar = expected_sessions()
        self.assertEqual(Counter(calendar.values()), {"WING26": 31, "WINJ26": 29})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "prints.csv"
            self.write_prints(path)
            payload, report = normalize((path,))
        self.assertEqual((report["sessions"], report["m1_rows"]), (60, 28_800))
        first = next(csv.DictReader(io.StringIO(payload.decode("utf-8"))))
        self.assertEqual(first["timestamp"], "2026-01-02T09:00:00-03:00")
        self.assertEqual([int(first[key]) for key in ("open", "high", "low", "close", "volume")],
                         [150_000, 150_005, 149_995, 150_005, 9])

    def test_missing_day_minute_and_wrong_contract_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "prints.csv"
            self.write_prints(path, missing_date=next(iter(expected_sessions())))
            with self.assertRaisesRegex(ValueError, "faltam 1"):
                normalize((path,))
            self.write_prints(path, skip_minute=True)
            with self.assertRaisesRegex(ValueError, "incompleta|lacuna"):
                normalize((path,))
            self.write_prints(path, wrong_contract=True)
            with self.assertRaisesRegex(ValueError, "vencimento"):
                normalize((path,))

    def test_renko_prior_calendar_and_intake_are_separate_from_confirmation(self):
        calendar = expected_sessions("renko-prior")
        self.assertEqual(Counter(calendar.values()), {"WINV25": 29, "WINZ25": 31})
        self.assertEqual((min(calendar), max(calendar)), (date(2025, 9, 5), date(2025, 11, 28)))
        self.assertEqual(calendar[date(2025, 10, 15)], "WINV25")
        self.assertEqual(calendar[date(2025, 10, 16)], "WINZ25")
        self.assertNotIn(date(2025, 11, 20), calendar)
        self.assertTrue(calendar.keys().isdisjoint(expected_sessions()))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "prior.csv"
            self.write_prints(path, block="renko-prior")
            _, report = normalize((path,), block="renko-prior")
            self.assertEqual((report["block"], report["sessions"], report["m1_rows"]), ("renko-prior", 60, 28_800))
            with self.assertRaisesRegex(ValueError, "vencimento"):
                normalize((path,))
