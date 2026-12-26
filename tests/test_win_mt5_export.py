import csv
import hashlib
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from daytrade_bot.renko_research import read_prints
from daytrade_bot.win_mt5_export import convert


class WinMt5ExportTest(unittest.TestCase):
    def test_utf16_mt5_ticks_skip_quotes_and_preserve_equal_time_sequence(self):
        raw = (
            "<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>\n"
            "2026.01.02\t12:00:00.001\t150000\t150005\t150000\t6\t6\n"
            "2026.01.02\t12:00:00.002\t150000\t150005\t150005\t2\t56\n"
            "2026.01.02\t12:00:00.002\t150000\t150005\t150000\t3\t88\n"
            "2026.01.02\t12:00:01.012\t150000\t150010\t150000\t3\t4\n"
        ).encode("utf-16")
        with TemporaryDirectory() as tmp:
            path, output = Path(tmp) / "mt5.csv", Path(tmp) / "prints.csv"
            path.write_bytes(raw)
            report = convert(path, output, symbol="WING26", utc_offset_minutes=0,
                             source="fixture sintética", license_="gerada para teste")
            parsed = list(read_prints(output, []))
            with output.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(report["mt5_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual((report["trades"], report["quote_rows_skipped"]), (2, 2))
        self.assertEqual([r["price"] for r in rows], ["150005", "150000"])
        self.assertEqual([r["quantity"] for r in rows], ["2", "3"])
        self.assertEqual(parsed[0].timestamp, datetime.fromisoformat("2026-01-02T09:00:00.002-03:00"))
        self.assertEqual(parsed[0].timestamp, parsed[1].timestamp)

    def test_trade_missing_quantity_or_off_grid_is_rejected_without_output(self):
        with TemporaryDirectory() as tmp:
            path, output = Path(tmp) / "mt5.csv", Path(tmp) / "prints.csv"
            for price, volume in (("150000", ""), ("150003", "2")):
                text = f"DATE,TIME,BID,ASK,LAST,VOL,FLAGS\n2026.01.02,09:00:00,,,{price},{volume},24\n"
                path.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "linha 2"):
                    convert(path, output, symbol="WING26", utc_offset_minutes=-180,
                            source="fixture", license_="teste")
                self.assertFalse(output.exists())

    def test_rejects_continuous_symbol_and_out_of_order_export(self):
        with TemporaryDirectory() as tmp:
            path, output = Path(tmp) / "mt5.csv", Path(tmp) / "prints.csv"
            path.write_text("DATE;TIME;BID;ASK;LAST;VOLUME;FLAGS\n"
                            "2026.01.02;09:00:01;;;150000,00;2;24\n"
                            "2026.01.02;09:00:00;;;150000,00;2;24\n", encoding="utf-8")
            for symbol, match in (("WINFUT", "vencimento individual"), ("WING26", "fora de ordem")):
                with self.assertRaisesRegex(ValueError, match):
                    convert(path, output, symbol=symbol, utc_offset_minutes=-180, source="fixture", license_="teste")
                self.assertFalse(output.exists())
