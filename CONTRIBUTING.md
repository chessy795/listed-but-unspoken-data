# Contributing

## Report a lookup or data problem

[Open an issue](https://github.com/chessy795/listed-but-unspoken-data/issues/new) with the release version, language code, phrase as entered, expected result and actual result. Include the ID or exported JSON if you can. Please leave out private transcripts, full subtitle tracks, passwords and local file paths.

A low frequency alone does not indicate an error. Useful reports distinguish a missed spelling, a wrong source count and a confusing display. A small example with the exact input makes that distinction easier to check.

## Test a change

Run from the repository root with Python 3.10 or newer.

```sh
python -m unittest discover -s tests -v
python -m spoken_norms check
python -m spoken_norms.build
```

The first command runs the regression suite. The second checks every public main table. The third creates `dist/listed-but-unspoken.html`. Open that file in a current browser. The file in `spoken_norms/` is a template and needs the build step.

For a full release check in a clean Python 3.13 virtual environment, run the commands above followed by these commands.

```sh
python -m pip install --only-binary=:all: pyarrow==26.0.1 playwright==1.64.0
python -m spoken_norms check --parquet
python -m playwright install chromium --only-shell
python tests/browser_check.py dist/listed-but-unspoken.html
```

The comparison checks column order, row order, text, missing values and numeric agreement across all twelve CSV/Parquet pairs. Each language keeps its own IDs and denominator. The browser test loads the built file with networking disabled.

## Review conventions

- Keep changes to the lookup code separate from data revisions. Add a regression test for any corrected behavior.
- Keep source IDs and display forms intact. Record the reason and provenance of any data change and update both public formats together.
- Do not combine main counts with separate automatic-caption or noncommercial comparison tracks.
- For a new source, document its attribution, redistribution terms and unit of measurement before proposing an import.
- Generated HTML belongs in a release asset. Commit the source template and builder instead of a generated copy.
