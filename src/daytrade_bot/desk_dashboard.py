"""Gera um painel HTML local de leitura a partir de um relatório QuantDesk."""

import argparse
import base64
import hashlib
import json
import stat
from os import fstat
from pathlib import Path

from .quantdesk import EXPERIMENT

MAX_REPORT_BYTES = 64 * 1024 * 1024


def inline_hash(template: str, tag: str) -> str:
    inline = template.split(f"<{tag}>", 1)[1].split(f"</{tag}>", 1)[0]
    digest = hashlib.sha256(inline.encode("utf-8")).digest()
    return "sha256-" + base64.b64encode(digest).decode("ascii")


def render(report: Path, output: Path) -> None:
    if output.suffix.lower() != ".html" or output.exists():
        raise ValueError("escolha um novo caminho .html")
    if not report.is_file():
        raise ValueError("o relatório deve ser um arquivo regular")
    with report.open("rb") as source:
        info = fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_REPORT_BYTES:
            raise ValueError("o relatório deve ter até 64 MiB")
        payload = source.read(MAX_REPORT_BYTES + 1)
    if len(payload) > MAX_REPORT_BYTES:
        raise ValueError("o relatório deve ter até 64 MiB")
    data = json.loads(payload)
    if (not isinstance(data, dict) or data.get("schema") != 1 or data.get("experiment") != EXPERIMENT
            or data.get("mode") != "backtest" or not isinstance(data.get("holdout"), dict)):
        raise ValueError("relatório QuantDesk desconhecido ou sem período final")
    template = Path(__file__).with_name("quantdesk.html").read_text(encoding="utf-8")
    embedded = json.dumps(data, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    # O parser HTML reconhece </script> mesmo dentro de JSON. Todo '<' fica escapado.
    html = template.replace("__SCRIPT_HASH__", inline_hash(template, "script"), 1)
    html = html.replace("__STYLE_HASH__", inline_hash(template, "style"), 1)
    html = html.replace("__REPORT_JSON__", embedded.replace("<", "\\u003c"), 1)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as target:
        target.write(html)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--html", required=True, type=Path)
    args = parser.parse_args()
    try:
        render(args.report, args.html)
    except (OSError, ValueError) as error:
        parser.exit(2, f"erro: {error}\n")
    print(args.html)


if __name__ == "__main__":
    main()
