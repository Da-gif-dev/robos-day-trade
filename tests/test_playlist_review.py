import tempfile
import unittest
from pathlib import Path

from daytrade_bot.playlist_review import (
    CATALOG, Item, Segment, describe, find_media, load_catalog, load_segments, queue, register, status,
)


class PlaylistReviewTest(unittest.TestCase):
    def test_catalog_preserves_original_positions_and_existing_evidence(self):
        items = load_catalog(CATALOG)
        self.assertEqual(len(items), 1419)
        self.assertEqual(sum(item.url is None for item in items), 96)
        self.assertGreaterEqual(sum(item.initial == "trechos" for item in items), 46)
        self.assertEqual(sum(item.initial == "sem_legenda" for item in items), 7)
        self.assertIsNone(items[9].video_id)
        self.assertEqual(items[10].video_id, "_qOPvOa8Nqc")
        self.assertEqual(items[35].reference, "REVISAO_PLAYLIST_WIN_LOTE_02.md")

    def test_evidence_survives_restart_and_video_requires_contiguous_coverage(self):
        item = Item(1, "ArcXnQPVfV0", "Configuração", "trechos")
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "review.sqlite3"
            first = Segment("video", 0, 30, 60, "Cópia autorizada", "Abertura")
            self.assertTrue(register(db, item, first))
            self.assertFalse(register(db, item, first))
            self.assertTrue(register(db, item, Segment("video", 31, 60, 60, first.source, "Fechamento")))
            self.assertEqual(status(item, load_segments(db)[item.key]), "trechos")
            self.assertTrue(register(db, item, Segment("legenda", 0, 60, 60, "Legendas públicas", "Aula")))
            self.assertEqual(status(item, load_segments(db)[item.key]), "conteudo_integral")
            with self.assertRaises(ValueError):
                register(db, item, Segment("video", 30, 31, 61, first.source, "Duração incorreta"))
            self.assertTrue(register(db, item, Segment("video", 29, 32, 60, first.source, "Intervalo")))
            self.assertEqual(status(item, load_segments(db)[item.key]), "video_integral")

    def test_unavailable_item_can_be_routed_to_authorized_local_media(self):
        item = Item(10, None, None, "sem_link")
        self.assertEqual(queue([describe(item, [], [])], "acesso")[0]["position"], 10)
        with tempfile.TemporaryDirectory() as folder:
            media = Path(folder)
            (media / "pos-0010.MP4").touch()
            row = describe(item, [], find_media(media)[item.key])
            self.assertEqual(queue([row], "arquivo"), [row])
            self.assertEqual(queue([row], "acesso"), [])
            self.assertEqual(row["estado"], "sem_link")


if __name__ == "__main__":
    unittest.main()
