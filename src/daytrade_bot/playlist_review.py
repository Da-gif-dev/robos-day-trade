"""Fila e registro local da revisão da playlist Wall Street Invest."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from dataclasses import asdict, dataclass
from pathlib import Path

from .playlist_captions import add_command, triage

PLAYLIST_ID = "PL4dPKG5K74yEOoJl7ZjNyFrh3XYhs66hH"
TOTAL = 1419
CATALOG = Path("docs/catalogo_playlist_win.json")
DATABASE = Path("reports/playlist_win.sqlite3")
MEDIA = Path("data/playlist-win")
METHODS = ("legenda", "audio", "video")
EXTENSIONS = (".vtt", ".srt", ".txt", ".mp4", ".webm", ".mkv", ".wav", ".mp3", ".m4a")
INITIAL_STATES = {"pendente", "trechos", "sem_legenda", "sem_link"}
STATES = ("video_integral", "conteudo_integral", "trechos", "pendente", "sem_legenda", "sem_link")
ROUTES = {"arquivo": "arquivo local", "youtube": "legendas ou player do YouTube",
          "player": "player sem legenda", "acesso": "fonte autorizada pendente"}
QUEUES = ("novas", "conteudo", "video", "acesso", "arquivo")


@dataclass(frozen=True)
class Item:
    position: int
    video_id: str | None
    title: str | None
    initial: str
    reference: str | None = None
    duration_seconds: int | None = None
    published_at: str | None = None
    captions: bool | None = None

    @property
    def key(self) -> str:
        return self.video_id or f"pos-{self.position:04d}"

    @property
    def url(self) -> str | None:
        return f"https://www.youtube.com/watch?v={self.video_id}" if self.video_id else None


@dataclass(frozen=True)
class Segment:
    method: str
    start: int
    end: int
    duration: int
    source: str
    note: str


def load_catalog(path: Path) -> list[Item]:
    if path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("catálogo acima de 2 MiB")
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    if snapshot["playlist_id"] != PLAYLIST_ID or len(snapshot["items"]) != TOTAL:
        raise ValueError("o catálogo deve identificar a playlist de 1.419 posições")
    items = [Item(**row) for row in snapshot["items"]]
    for expected, item in enumerate(items, start=1):
        if item.position != expected or item.initial not in INITIAL_STATES:
            raise ValueError(f"posição ou estado inválido no item {expected}")
        if item.duration_seconds is not None and (
            type(item.duration_seconds) is not int or item.duration_seconds <= 0
        ):
            raise ValueError(f"duração inválida no item {expected}")
        if item.captions is not None and type(item.captions) is not bool:
            raise ValueError(f"disponibilidade de legenda inválida no item {expected}")
        if item.video_id is None:
            if item.title is not None or item.initial != "sem_link":
                raise ValueError(f"posição sem identificação inválida em {expected}")
        elif (not re.fullmatch(r"[A-Za-z0-9_-]{11}", item.video_id)
              or not item.title or not item.title.strip() or item.initial == "sem_link"):
            raise ValueError(f"identificação inválida em {expected}")
    return items


def load_segments(path: Path) -> dict[str, list[Segment]]:
    if not path.exists():
        return {}
    segments: dict[str, list[Segment]] = {}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for key, *fields in db.execute(
            "SELECT item, metodo, inicio, fim, duracao, fonte, nota FROM segmentos ORDER BY metodo, inicio"
        ):
            segments.setdefault(key, []).append(Segment(*fields))
    return segments


def register(path: Path, item: Item, segment: Segment) -> bool:
    if segment.method not in METHODS or not 0 <= segment.start < segment.end <= segment.duration:
        raise ValueError("use um intervalo válido dentro da duração da mídia")
    if not segment.source.strip() or not segment.note.strip():
        raise ValueError("informe a fonte e uma nota baseada no conteúdo consultado")
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS segmentos (
                item TEXT NOT NULL, metodo TEXT NOT NULL, inicio INTEGER NOT NULL, fim INTEGER NOT NULL,
                duracao INTEGER NOT NULL, fonte TEXT NOT NULL, nota TEXT NOT NULL,
                PRIMARY KEY (item, metodo, inicio, fim)
            )
        """)
        db.execute("BEGIN IMMEDIATE")
        same_method = db.execute(
            "SELECT inicio, fim, duracao, fonte, nota FROM segmentos WHERE item = ? AND metodo = ?",
            (item.key, segment.method),
        )
        for start, end, duration, source, note in same_method:
            if segment.duration != duration:
                raise ValueError("a duração difere dos segmentos já registrados para este método")
            if (segment.start, segment.end) == (start, end):
                if (segment.source, segment.note) != (source, note):
                    raise ValueError("já existe outra fonte ou nota para este intervalo")
                return False
        db.execute("INSERT INTO segmentos VALUES (?, ?, ?, ?, ?, ?, ?)", (item.key, *asdict(segment).values()))
    return True


def status(item: Item, segments: list[Segment]) -> str:
    complete = set()
    for method in METHODS:
        covered = 0
        for part in sorted((part for part in segments if part.method == method), key=lambda part: part.start):
            if part.start > covered:
                break
            covered = max(covered, part.end)
            if covered == part.duration:
                complete.add(method)
                break
    if "video" in complete:
        return "video_integral"
    if complete:
        return "conteudo_integral"
    return "trechos" if segments else item.initial


def find_media(directory: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    if directory.exists():
        for path in sorted(directory.iterdir()):
            if path.suffix.lower() in EXTENSIONS and path.is_file():
                found.setdefault(path.stem, []).append(str(path))
    return found


def describe(item: Item, segments: list[Segment], files: list[str]) -> dict:
    if files:
        route = "arquivo"
    elif item.initial == "sem_legenda" or item.captions is False:
        route = "player"
    else:
        route = "youtube" if item.url else "acesso"
    return {**asdict(item), "url": item.url, "estado": status(item, segments), "via": route,
            "arquivos": files, "segmentos": [asdict(segment) for segment in segments]}


def queue(rows: list[dict], name: str) -> list[dict]:
    if name == "acesso":
        return [row for row in rows if row["via"] == "acesso" and row["estado"] != "video_integral"]
    if name == "arquivo":
        return [row for row in rows if row["via"] == "arquivo" and row["estado"] != "video_integral"]
    if name == "novas":
        return [row for row in rows if row["estado"] == "pendente"]
    if name == "video":
        return [row for row in rows if row["estado"] != "video_integral" and row["via"] != "acesso"]
    return [row for row in rows if row["estado"] not in {"video_integral", "conteudo_integral"}
            and row["via"] != "acesso"]


def timestamp(value: str) -> int:
    try:
        parts = [int(part) for part in value.split(":")]
        if len(parts) <= 3 and min(parts) >= 0 and all(part < 60 for part in parts[1:]):
            return sum(part * 60 ** i for i, part in enumerate(reversed(parts)))
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("use segundos, MM:SS ou HH:MM:SS")


def position(value: str) -> int:
    try:
        number = int(value)
        if 1 <= number <= TOTAL:
            return number
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(f"use uma posição entre 1 e {TOTAL}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalogo", type=Path, default=CATALOG)
    parser.add_argument("--registro", type=Path, default=DATABASE)
    parser.add_argument("--midias", type=Path, default=MEDIA)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="conta os estados das 1.419 posições")
    add_command(commands, position, TOTAL)
    batch = commands.add_parser("lote", help="mostra os próximos itens que atendem ao filtro")
    batch.add_argument("--fila", choices=QUEUES, default="novas")
    batch.add_argument("--a-partir", type=position, metavar="POSICAO", default=1)
    batch.add_argument("--limite", type=int, default=12)
    show = commands.add_parser("item", help="mostra as fontes e os segmentos de uma posição")
    record = commands.add_parser("registrar", help="salva um segmento realmente revisado")
    for command in (show, record):
        command.add_argument("posicao", type=position, metavar="POSICAO")
    record.add_argument("--metodo", choices=METHODS, required=True)
    record.add_argument("--inicio", type=timestamp, required=True)
    record.add_argument("--fim", type=timestamp, required=True)
    record.add_argument("--duracao", type=timestamp, required=True)
    record.add_argument("--fonte", required=True)
    record.add_argument("--nota", required=True)
    args = parser.parse_args()
    try:
        catalog = load_catalog(args.catalogo)
        saved = None
        if args.command == "registrar":
            saved = register(args.registro, catalog[args.posicao - 1],
                             Segment(args.metodo, args.inicio, args.fim, args.duracao, args.fonte, args.nota))
        if args.command == "triagem":
            result = triage(catalog, args)
        else:
            reviews = load_segments(args.registro)
            media = find_media(args.midias)
            if args.command in {"item", "registrar"}:
                item = catalog[args.posicao - 1]
                result = describe(item, reviews.get(item.key, []), media.get(item.key, []))
                if saved is not None:
                    result["novo_segmento"] = saved
            else:
                rows = [describe(item, reviews.get(item.key, []), media.get(item.key, [])) for item in catalog]
                if args.command == "status":
                    totals = Counter(row["estado"] for row in rows)
                    routes = Counter(row["via"] for row in rows)
                    result = {"posicoes": len(rows), "com_link_youtube": sum(item.url is not None for item in catalog),
                              "estados": {name: totals[name] for name in STATES},
                              "vias": {ROUTES[name]: routes[name] for name in ROUTES}}
                else:
                    if args.limite <= 0:
                        raise ValueError("o limite deve ser positivo")
                    pending = queue(rows[args.a_partir - 1:], args.fila)
                    result = {"fila": args.fila, "total_na_fila": len(pending), "itens": pending[:args.limite]}
        if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
            sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (KeyError, OSError, OverflowError, TypeError, ValueError, sqlite3.Error) as error:
        parser.exit(2, f"erro: {error}\n")


if __name__ == "__main__":
    main()
