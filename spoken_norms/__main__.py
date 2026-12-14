"""Command-line interface. Run from the root of a release or checkout."""

import argparse
import csv
import json
import sys
from dataclasses import asdict

from . import LANGUAGES, Corpus, Result, __version__

NOTES = {
    "observed": "observed",
    "unobserved": "no recorded hits in this sample",
    "corrected_zero": "zero after false-match review",
}


def describe(result: Result) -> str:
    if not result.forms:
        return f"{result.query} — no entry in the public {result.lang} table"
    lines = []
    if result.match == "ambiguous":
        lines.append(f"{result.query} — multiple spellings. Use the exact case to select one.")
    for form in result.forms:
        coverage = result.coverage_unit.replace("_", " ")
        lines.append(f"{form.item} — {NOTES[form.evidence]}")
        lines.append(f"  {form.count:,} hits in {form.videos:,} {coverage} · "
                     f"{form.rate_pm:g} per million {result.unit} "
                     f"(95% interval {form.ci_low:g}–{form.ci_high:g})")
        if len(form.entries) > 1:
            lines.append(f"  {len(form.entries)} IDs share this count.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Look up published spoken phrase frequencies.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    lookup = sub.add_parser("lookup", help="look up one or more complete phrase forms")
    lookup.add_argument("language", choices=LANGUAGES)
    lookup.add_argument("phrases", nargs="*", help="quote each phrase separately")
    lookup.add_argument("--stdin", action="store_true", help="read one UTF-8 query per line")
    lookup.add_argument("--jsonl", action="store_true", help="write one JSON object per query")
    check = sub.add_parser("check", help="validate all main tables and show row counts")
    check.add_argument("--parquet", action="store_true", help="compare all CSV fields to Parquet (needs pyarrow)")
    args = parser.parse_args(argv)
    if args.command == "check":
        from .validate import check_all
        check_all(parquet=args.parquet)
        return
    if bool(args.phrases) == args.stdin:
        lookup.error("provide quoted phrases or use --stdin")
    corpus = Corpus(args.language)
    queries = (line.rstrip("\r\n") for line in sys.stdin) if args.stdin else args.phrases
    for text in queries:
        result = corpus.lookup(text)
        print(json.dumps(asdict(result), ensure_ascii=False, allow_nan=False)
              if args.jsonl else describe(result))


if __name__ == "__main__":
    try:
        if not sys.stdin.isatty():
            sys.stdin.reconfigure(encoding="utf-8-sig")
        if not sys.stdout.isatty():
            sys.stdout.reconfigure(encoding="utf-8")
        main()
    except (OSError, ValueError, csv.Error) as exc:
        sys.exit(f"spoken_norms: {exc}")
