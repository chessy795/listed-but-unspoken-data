"""Offline lookups against the public Listed but Unspoken tables (MIT)."""

from __future__ import annotations

import csv
import math
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

__version__ = "1.1.0"
DATA = Path(__file__).resolve().parents[1] / "data"
LANGUAGES = {
    "en": "English", "de": "German", "es": "Spanish", "fr": "French",
    "it": "Italian", "ja": "Japanese", "ko": "Korean", "pt": "Portuguese",
    "ru": "Russian", "tl": "Tagalog", "yue": "Cantonese", "zh": "Mandarin",
}


def folded(text: str) -> str:
    """A search key only. Never use it to add or de-duplicate evidence."""
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def _boolean(value: str) -> bool:
    if value not in ("True", "False"):
        raise ValueError(f"invalid flag {value!r}")
    return value == "True"


def _frequency(row: dict, track: str) -> float | None:
    count, units, rate = (row[f"{track}_{k}"] for k in ("count", "units", "rate_pm"))
    if track != "spoken" and count == units == rate == "":
        return None
    if int(count) < 0 or int(units) <= 0:
        raise ValueError(f"invalid {track} count or denominator")
    expected = int(count) * 1_000_000 / int(units)
    # Both the CSV and the Parquet release round to four decimal places.
    if not math.isclose(expected, float(rate), rel_tol=0, abs_tol=0.00005001):
        raise ValueError(f"{track} rate disagrees with count and denominator")
    return float(rate)


@dataclass(frozen=True, slots=True)
class Entry:
    id: str
    type: str
    sources: str
    mined: bool


@dataclass(frozen=True, slots=True)
class Form:
    """One display string. All of its source IDs share one set of counts."""

    item: str
    entries: tuple[Entry, ...]
    count: int
    rate_pm: float
    ci_low: float
    ci_high: float
    videos: int
    evidence: str
    written_pm: float | None
    forum_pm: float | None
    translated_pm: float | None


@dataclass(frozen=True, slots=True)
class Result:
    query: str
    lang: str
    match: str
    units: int
    unit: str
    coverage_unit: str
    forms: tuple[Form, ...]


def _parse(row: dict) -> Form:
    item, ident = row["item"], row["id"]
    if not item.strip() or not ident.strip():
        raise ValueError("empty display or ID")
    count, videos = int(row["spoken_count"]), int(row["videos"])
    if not (0 <= videos <= count) or bool(count) != bool(videos):
        raise ValueError("inconsistent video or clip count")
    if _boolean(row["alive_3_videos"]) != (videos >= 3):
        raise ValueError("inconsistent coverage flag")
    corrected = _boolean(row["false_match_zeroed"])
    if corrected and count:
        raise ValueError("a corrected zero still has hits")
    rate = _frequency(row, "spoken")
    lo, hi = float(row["ci_low"]), float(row["ci_high"])
    if not (0 <= lo <= rate <= hi and math.isfinite(hi)):
        raise ValueError("invalid confidence interval")
    entry = Entry(ident, row["type"], row["sources"], _boolean(row["mined"]))
    evidence = "observed" if count else ("corrected_zero" if corrected else "unobserved")
    return Form(item, (entry,), count, rate, lo, hi, videos, evidence,
                _frequency(row, "written"), _frequency(row, "forum"),
                _frequency(row, "translated"))


class Corpus:
    """Index one language at a time. No remote calls or optional data tracks."""

    def __init__(self, lang: str, data_dir: Path = DATA):
        if lang not in LANGUAGES:
            raise ValueError(f"unknown language {lang!r}")
        self.lang = lang
        self.unit = "characters" if lang in ("ja", "ko", "yue", "zh") else "words"
        self.coverage_unit = "videos_or_clips" if lang == "yue" else "videos"
        self.units = 0
        self.forms: dict[str, Form] = {}
        self._index: dict[str, list[str]] = defaultdict(list)
        ids = set()
        shared = set()
        path = Path(data_dir) / f"{lang}.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            for row in reader:
                try:
                    if None in row or None in row.values():
                        raise ValueError("wrong number of fields")
                    form = _parse(row)
                    if row["id"] in ids:
                        raise ValueError(f"duplicate ID {row['id']!r}")
                    ids.add(row["id"])
                    self.units = self.units or int(row["spoken_units"])
                    if int(row["spoken_units"]) != self.units:
                        raise ValueError("mixed corpus sizes")
                    flagged = _boolean(row["shared_display"])
                    old = self.forms.get(form.item)
                    if old is not None:
                        if replace(old, entries=form.entries) != form:
                            raise ValueError(f"conflicting evidence for {form.item!r}")
                        if form.item not in shared or not flagged:
                            raise ValueError(f"missing shared-display flag for {form.item!r}")
                        form = replace(old, entries=old.entries + form.entries)
                    else:
                        if flagged:
                            shared.add(form.item)
                        self._index[folded(form.item)].append(form.item)
                    self.forms[form.item] = form
                except (KeyError, ValueError) as exc:
                    raise ValueError(f"{path.name}, line {reader.line_num}: {exc}") from exc
        if not ids:
            raise ValueError(f"{path.name} contains no rows")
        if any(len(self.forms[key].entries) == 1 for key in shared):
            raise ValueError(f"{path.name} has a shared display without a partner")
        self.rows = len(ids)

    def lookup(self, text: str) -> Result:
        """Prefer exact case. Keep all candidates if a fallback key collides."""
        if text in self.forms:
            match, forms = "exact", (self.forms[text],)
        else:
            keys = self._index.get(folded(text), ())
            forms = tuple(self.forms[k] for k in keys)
            match = "missing" if not forms else "normalized" if len(forms) == 1 else "ambiguous"
        return Result(text, self.lang, match, self.units, self.unit, self.coverage_unit, forms)
