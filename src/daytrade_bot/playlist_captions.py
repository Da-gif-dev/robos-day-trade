"""Triagem local de legendas para a fila de revisão da playlist WIN."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from html import unescape
from pathlib import Path
import re
from typing import TYPE_CHECKING, Sequence
import unicodedata

if TYPE_CHECKING:
    from .playlist_review import Item

MAX_BYTES = 2 * 1024 * 1024
EXPORT_NAME = re.compile(r"youtube-([A-Za-z0-9_-]{11})-[0-9A-Fa-f-]{36}")
TEXT_CUE = re.compile(r"^\[((?:\d+:)?\d{1,3}:\d{2})\]\s*(.+)$", re.M)
CLOCK = r"(?:\d+:)?\d{1,3}:\d{2}[.,]\d{3}"
SUB_CUE = re.compile(rf"^[ \t]*({CLOCK})[ \t]+-->[ \t]+({CLOCK})(?:[ \t]+[^\n]*)?$", re.M)
TOPICS = {
    "renko": r"\b(?:renk[oa]|tijol\w+|ondas? de choque)\b",
    "medias_macd": r"\b(?:macd|histograma|mme|medias? (?:moveis|exponencia\w+)|cruz\w+)\b",
    "abertura_gap": r"\b(?:abertura|gap|faixa inicial)\b",
    "rompimento_pivo": r"\b(?:romp\w+|pivo\w*|fibonacci|reteste|suporte|resistencia)\b",
    "reversao": r"\b(?:revers\w+|engolf\w+|martelo|harami|inside bar|outside bar|divergen\w+)\b",
    "confluencia": r"\b(?:vwap|estocast\w+|keltner|bollinger|hilo|volume|agress\w+)\b",
    "pullback": r"\b(?:pull\s?back|recuo|zig\s?zag|continuac\w+)\b",
    "execucao_risco": r"\b(?:gatilho|stop|alvo|oco|entrada|invalida\w+|slippage)\b",
    "regime": r"\b(?:lateral\w+|volatil\w+|tendencia|noticia|liquidez)\b",
}
TERMS = {key: re.compile(pattern) for key, pattern in TOPICS.items()}


@dataclass(frozen=True)
class Cue:
    second: int
    text: str


def seconds(clock: str) -> int:
    parts = [int(part) for part in re.split("[.,]", clock, maxsplit=1)[0].split(":")]
    if parts[-1] >= 60 or (len(parts) == 3 and parts[1] >= 60):
        raise ValueError("minuto ou segundo inválido na legenda")
    return sum(part * 60 ** i for i, part in enumerate(reversed(parts)))


def read_cues(path: Path, key: str) -> tuple[str | None, list[Cue]]:
    if not path.is_file():
        raise ValueError("a legenda deve ser um arquivo regular")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("legenda vazia ou acima de 2 MiB")
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    origin = EXPORT_NAME.fullmatch(path.stem)
    actual_id = re.search(r"^Video ID:\s*([A-Za-z0-9_-]{11})\s*$", text, re.M)
    if (origin and (not actual_id or origin[1] != key)) or (actual_id and actual_id[1] != key):
        raise ValueError("ID da legenda não corresponde ao item da fila")
    language = re.search(r"^Language:\s*([A-Za-z0-9-]+)\s*$", text, re.M)
    if path.suffix.lower() == ".txt":
        cues = [Cue(seconds(match[1]), match[2].strip()) for match in TEXT_CUE.finditer(text)]
    else:
        cues = []
        for block in re.split(r"\n[ \t]*\n", text):
            if block.lstrip().startswith(("NOTE", "STYLE", "REGION")):
                continue
            timing = SUB_CUE.search(block)
            if timing:
                start = seconds(timing[1])
                body = unescape(re.sub(r"<[^>\n]*>", "", block[timing.end():])).strip()
                if body:
                    cues.append(Cue(start, " ".join(body.split())))
    if not cues or any(b.second < a.second for a, b in zip(cues, cues[1:])):
        raise ValueError("legenda sem marcações utilizáveis ou fora de ordem")
    return (language[1] if language else None), cues


def normalized(text: str) -> str:
    return "".join(letter for letter in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(letter))


def windows(cues: list[Cue], width: int, *, include_text: bool) -> list[dict]:
    groups: dict[int, list[Cue]] = defaultdict(list)
    for cue in cues:
        groups[(cue.second // width) * width].append(cue)
    result = []
    for start, group in groups.items():
        body = normalized(" ".join(cue.text for cue in group))
        matches = {key: len(rule.findall(body)) for key, rule in TERMS.items()}
        topics = [key for key, count in matches.items() if count]
        score = sum(min(count, 4) for count in matches.values()) + 2 * len(topics)
        if "execucao_risco" in topics and len(topics) > 1:
            score += 2
        result.append({
            "janela_inicio": start, "janela_fim_exclusivo": start + width,
            "primeira_marca": group[0].second, "ultima_marca": group[-1].second,
            "marcas": len(group), "temas": topics, "pontuacao": score,
            **({"falas": [[cue.second, cue.text] for cue in group]} if include_text else {}),
        })
    return result


def scan(items: Sequence[Item], directory: Path, *, width: int, top: int,
         include_text: bool, topic: str | None = None) -> list[dict]:
    wanted = {item.key: item for item in items}
    matches: dict[str, list[Path]] = defaultdict(list)
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in {".txt", ".srt", ".vtt"}:
            continue
        origin = EXPORT_NAME.fullmatch(path.stem)
        key = origin[1] if origin else path.stem
        if key in wanted:
            matches[key].append(path)
    result = []
    for key, item in wanted.items():
        row = {"posicao": item.position, "id": item.video_id, "titulo": item.title,
               "url": item.url, "duracao_confirmada": item.duration_seconds}
        options = sorted(matches[key], key=lambda path: (
            path.stem != key, path.suffix.lower() == ".txt", path.name,
        ))
        errors = []
        for path in options:
            try:
                language, cues = read_cues(path, key)
                break
            except (OSError, ValueError) as error:
                errors.append({"arquivo": path.name, "erro": str(error)})
        else:
            result.append({**row, "estado": "ilegivel" if errors else "sem_arquivo", "erros": errors})
            continue
        indexed = windows(cues, width, include_text=include_text)
        relevant = [window for window in indexed if topic is None or topic in window["temas"]]
        selected = (sorted(relevant, key=lambda window: (-window["pontuacao"], window["janela_inicio"]))[:top]
                    if top else relevant)
        if item.url:
            for window in selected:
                window["url"] = f'{item.url}&t={window["primeira_marca"]}s'
        result.append({
            **row, "estado": "indexada", "arquivo": path.name, "idioma": language,
            "ultima_marca": cues[-1].second, "marcas": len(cues),
            "janelas_no_arquivo": len(indexed), "janelas_selecionadas": selected, "erros": errors,
        })
    return result


def add_command(commands, position, total: int) -> None:
    cmd = commands.add_parser("triagem", help="indexa legendas locais e sugere janelas de revisão")
    cmd.add_argument("--legendas", type=Path, required=True, help="pasta de legendas autorizadas")
    cmd.add_argument("--a-partir", type=position, default=1, metavar="POSICAO")
    cmd.add_argument("--ate", type=position, default=total, metavar="POSICAO")
    cmd.add_argument("--janela", type=int, default=50, help="duração de cada janela em segundos")
    cmd.add_argument("--top", type=int, default=3, help="0 lista todas as janelas em ordem cronológica")
    cmd.add_argument("--tema", choices=TERMS, help="filtra as janelas pelo tema")
    cmd.add_argument("--excertos", action="store_true", help="inclui falas para leitura em ambiente local")


def triage(catalog: Sequence[Item], args: argparse.Namespace) -> dict:
    if not 15 <= args.janela <= 300 or not 0 <= args.top <= 20 or args.a_partir > args.ate:
        raise ValueError("use intervalo válido, janela entre 15 e 300 s e top entre 0 e 20")
    items = catalog[args.a_partir - 1:args.ate]
    rows = scan(items, args.legendas, width=args.janela, top=args.top,
                include_text=args.excertos, topic=args.tema)
    return {"modo": "cronologico" if args.top == 0 else "prioridade", "tema": args.tema,
            "janela_segundos": args.janela, "estados": dict(Counter(row["estado"] for row in rows)),
            "marcas_indexadas": sum(row.get("marcas", 0) for row in rows),
            "janelas_indexadas": sum(row.get("janelas_no_arquivo", 0) for row in rows),
            "itens": rows}
