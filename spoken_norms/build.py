"""Build the self-contained, read-only browser edition with the Python index."""

from __future__ import annotations

import argparse
import base64
import html
import json
import zlib
from dataclasses import asdict
from pathlib import Path

from . import DATA, LANGUAGES, Corpus, __version__

HERE = Path(__file__).resolve().parent
EXAMPLES = {
    "en": "break the ice", "de": "ins Gras beißen", "es": "meter la pata",
    "fr": "mesdames et messieurs", "it": "in bocca al lupo", "ja": "一石二鳥",
    "ko": "어쩔 수 없다", "pt": "pelo amor de Deus", "ru": "на самом деле",
    "tl": "maraming salamat", "yue": "冇理由", "zh": "畫蛇添足",
}


def pack(corpus: Corpus) -> str:
    # Keep each language separate. Opening the page only decodes one table.
    payload = {
        "name": LANGUAGES[corpus.lang],
        "example": EXAMPLES[corpus.lang],
        "unit": corpus.unit, "units": corpus.units, "coverage_unit": corpus.coverage_unit,
        "forms": [asdict(f) for f in corpus.forms.values()],
    }
    if payload["example"] not in corpus.forms:
        raise ValueError(f"Missing example for {corpus.lang}")
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return base64.b64encode(zlib.compress(raw.encode("utf-8"), 6)).decode("ascii")


def build(output: Path, data_dir: Path = DATA) -> None:
    if output.suffix.lower() != ".html":
        raise ValueError("Choose an .html output file")
    tables = {code: pack(Corpus(code, data_dir)) for code in LANGUAGES}
    # JS has lowercase but no casefold. Emit just the differences (e.g. ß).
    # A per-character transform also avoids context-sensitive final sigma.
    folds = {}
    for n in range(0x110000):
        char = chr(n)
        if char.lower() != char.casefold():
            folds[char] = char.casefold()
    options = "\n".join(f'<option value="{k}">{name}</option>' for k, name in LANGUAGES.items())
    template = (HERE / "explorer.html").read_text(encoding="utf-8")
    page = (template.replace("@@VERSION@@", __version__)
            .replace("@@OPTIONS@@", options)
            .replace("@@CREDITS@@", html.escape((HERE / "NOTICES.txt").read_text(encoding="utf-8")))
            .replace("@@LICENSE@@", html.escape((HERE / "LICENSE").read_text(encoding="utf-8")))
            .replace("@@FOLDS@@", json.dumps(folds, ensure_ascii=True))
            .replace("@@TABLES@@", json.dumps(tables, separators=(",", ":"))))
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_bytes(page.encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, default=Path("dist/listed-but-unspoken.html"))
    args = parser.parse_args()
    build(args.output)
    print(f"{args.output} written ({args.output.stat().st_size:,} bytes)")
