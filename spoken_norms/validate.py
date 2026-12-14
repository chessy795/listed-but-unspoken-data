"""Release checks. The optional full check compares every cell, including nulls."""

from __future__ import annotations

import csv
import math
from itertools import zip_longest
from pathlib import Path

from . import DATA, LANGUAGES, Corpus


def _same(value: str, expected) -> bool:
    if expected is None:
        return value == ""
    if isinstance(expected, float):
        return bool(value) and math.isclose(float(value), expected, rel_tol=1e-12, abs_tol=1e-12)
    return value == str(expected)


def check_parquet(path: Path) -> None:
    try:
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise ValueError("--parquet needs pyarrow. Run python -m pip install pyarrow") from exc
    table = pq.ParquetFile(path.with_suffix(".parquet"))
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != table.schema_arrow.names:
            raise ValueError(f"{path.name} has different columns from Parquet")
        records = (row for chunk in table.iter_batches(batch_size=4096) for row in chunk.to_pylist())
        for n, (actual, expected) in enumerate(zip_longest(reader, records), start=2):
            if actual is None or expected is None:
                raise ValueError(f"{path.name} has a different row count from Parquet")
            for key, value in expected.items():
                if not _same(actual[key], value):
                    raise ValueError(f"{path.name}, row {n}, {key} differs from Parquet")


def check_all(data_dir: Path = DATA, *, parquet: bool = False) -> None:
    total_rows = total_forms = 0
    print("Language      IDs     Forms   Shared forms")
    for lang in LANGUAGES:
        corpus = Corpus(lang, data_dir)
        if parquet:
            check_parquet(data_dir / f"{lang}.csv")
        size = len(corpus.forms)
        shared = sum(len(f.entries) > 1 for f in corpus.forms.values())
        print(f"{lang:<8} {corpus.rows:8,} {size:9,} {shared:14,}")
        total_rows += corpus.rows
        total_forms += size
    print(f"Checked {total_rows:,} rows and {total_forms:,} distinct forms within languages.")
    if parquet:
        print("CSV and Parquet agree on every column and row.")
