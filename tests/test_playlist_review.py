import tempfile
import unittest
from pathlib import Path

from daytrade_bot.playlist_captions import read_cues, scan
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

    def test_caption_triage_prioritizes_relevant_windows_and_retains_chronological_view(self):
        item = Item(1, "ArcXnQPVfV0", "Técnica", "pendente")
        missing = Item(2, "dqQidIWWWo8", "Sem arquivo", "pendente")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / f"{item.key}.txt").write_text(
                "Video ID: ArcXnQPVfV0\nLanguage: pt\n[0:04] Olá, pessoal\n"
                "[1:06] No Renko, o cruzamento dá o gatilho\n"
                "[1:15] Stop e alvo depois do fechamento\n[1:32:12] Até mais\n",
                encoding="utf-8",
            )
            result, other = scan([item, missing], root, width=50, top=1, include_text=False)
            timeline, = scan([item], root, width=50, top=0, include_text=True)
            only_gap, = scan([item], root, width=50, top=0, include_text=False, topic="abertura_gap")
        selected, = result["janelas_selecionadas"]
        self.assertEqual((result["ultima_marca"], result["duracao_confirmada"]), (5532, None))
        self.assertEqual(result["idioma"], "pt")
        self.assertEqual(selected["primeira_marca"], 66)
        self.assertIn("renko", selected["temas"])
        self.assertTrue(selected["url"].endswith("&t=66s"))
        self.assertNotIn("falas", selected)
        self.assertEqual(timeline["janelas_no_arquivo"], 3)
        self.assertEqual([w["primeira_marca"] for w in timeline["janelas_selecionadas"]], [4, 66, 5532])
        self.assertEqual(other["estado"], "sem_arquivo")
        self.assertEqual(only_gap["janelas_selecionadas"], [])
        self.assertEqual(only_gap["janelas_no_arquivo"], 3)
        self.assertEqual(status(item, []), "pendente")

    def test_caption_sources_validate_export_id_and_read_srt_and_vtt(self):
        code = "ArcXnQPVfV0"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            export = root / f"youtube-{code}-00000000-0000-0000-0000-000000000000.txt"
            export.write_text("Video ID: dqQidIWWWo8\n[0:03] Outra aula\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ID"):
                read_cues(export, code)
            for extension, text in (
                (".srt", "1\n00:01:05,005 --> 00:01:07,000\nMédia móvel\n"),
                (".vtt", "WEBVTT\n\n01:05.005 --> 01:07.000 line:0\n<i>Média móvel</i>\n"),
            ):
                path = root / f"{code}{extension}"
                path.write_text(text, encoding="utf-8")
                _, cues = read_cues(path, code)
                self.assertEqual([(cue.second, cue.text) for cue in cues], [(65, "Média móvel")])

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
