# Listed but Unspoken

How often do people actually say *break the ice*? In the English speech sample, the matcher found **98 hits across 81 videos**. The same form occurs at a different rate in news and in translated subtitles and talks.

**[Download the offline phrase explorer](https://github.com/chessy795/listed-but-unspoken-data/releases/download/v1.1.0/listed-but-unspoken.html)** · [Browse the tables](data/) · [Research paper](https://doi.org/10.5281/zenodo.25058963)

Save the HTML file and open it in a current browser. Pick a language, type part of a phrase, then select a result to compare rates or save its evidence as JSON. All twelve tables are in the file. Search works without a server, network connection or account.

## What a lookup tells you

| Try this | What to look for |
| --- | --- |
| English · **at the end of the day** | Two dictionary IDs share one count. Adding the rows would turn 4,551 hits into 9,102. |
| Cantonese · **冇理由** | The form has 267 hits in 255 videos or transcript clips. The comparison sample comes from forum posts. |
| French · **MESDAMES ET MESSIEURS** | Two spellings share a search key. The lowercase record has 147 hits and the capitalized one has zero. Both remain visible. |
| Mandarin · **畫蛇添足** | The entry exists but has no hits in this sample. An absent entry has no estimate at all. |

These are **form counts**. Some hits may have a literal reading. A zero can also follow removal of false matches. A query will tell you when that happened.

## Python and batch use

Run these commands from an extracted [source archive](https://github.com/chessy795/listed-but-unspoken-data/releases/tag/v1.1.0) or a clone with Python 3.10 or later. The lookup and build use only the standard library.

```sh
python -m spoken_norms lookup en "at the end of the day" "break the ice"
python -m spoken_norms lookup yue "冇理由" --jsonl
python -m spoken_norms lookup fr "MESDAMES ET MESSIEURS"
python -m spoken_norms check
```

Use `--stdin --jsonl` for one UTF-8 phrase per line. Blank and unknown queries each produce a `missing` result so output stays aligned with input. In a POSIX shell, use `python -m spoken_norms lookup en --stdin --jsonl < phrases.txt > results.jsonl`.

```python
from spoken_norms import Corpus

english = Corpus("en")  # Build once and reuse for a whole list.
result = english.lookup("at the end of the day")
form, = result.forms
assert (form.count, len(form.entries)) == (4551, 2)
print(form.rate_pm, result.unit)  # 16.1392 words (hits per million words)
```

The API matches a complete form. It tries the original spelling first, then Unicode NFC, case folding and whitespace normalization. The result identifies an `exact`, `normalized`, `ambiguous` or `missing` match. For ambiguous results, inspect each spelling. The browser also supports substring searches. Neither interface translates, generates, or inflects a query.

## Which rows are included?

The twelve public main tables contain **138,498 ID rows**. Grouping identical display strings within each language yields **137,768 forms**. All 730 shared forms occur in English. Grouping preserves each ID, source and type without summing repeated evidence.

The paper's **133,302 dictionary items** use a separate research selection. For instance, the public tables include corpus-mined phrases and withhold some Cantonese inventories. The study also applies source and self-match filters. See [selection code](code/analysis/evidence_table.py), [research totals](HEADLINE_NUMBERS.md) and the [data guide](data/README.md). A public row count alone cannot reproduce the study sample.

| Lookup code | Language | Lookup code | Language | Lookup code | Language |
| --- | --- | --- | --- | --- | --- |
| en | English | de | German | es | Spanish |
| fr | French | it | Italian | pt | Portuguese |
| ru | Russian | tl | Tagalog | ja | Japanese |
| ko | Korean | zh | Mandarin | yue | Cantonese |

Rates are per million words, or per million characters for Japanese, Korean, Mandarin and Cantonese. Compare within a language. Rare-item rankings in those four languages and Tagalog are less stable. Captions capture a mix of planned and conversational speech. The extra automatic-caption and Emilia comparison files are excluded from lookups.

## Software and maintenance

- [Release history](CHANGELOG.md) covers the Cantonese unit correction, separate caption tracks and reusable lookup tools.
- [Contributing and running checks](CONTRIBUTING.md) explains how to reproduce a lookup, report a miscount, compare the CSV and Parquet files, and build the HTML.
- The original [matcher and analysis scripts](code/) document how the counts were produced. Rebuilding the underlying corpora requires separate source files. Querying the released tables does not.

## Research and citation

- **Latest Preprint (`v1.3`):** https://doi.org/10.5281/zenodo.25058963
- **Concept DOI (always resolves to latest version):** https://doi.org/10.5281/zenodo.24893396
- **Data / Code Archive:** https://doi.org/10.5281/zenodo.24886482
- **Hugging Face Dataset:** https://huggingface.co/datasets/chessy795/listed-but-unspoken
- **Notes:** Companion repository to `listed-but-unspoken-preprint` (`v1.3`).
- **Author:** Peter Pang (`ORCID: 0009-0006-5503-0604`) · Independent Researcher, Hong Kong
- **Contact:** `22080209d@connect.polyu.hk`

## Licences

The [lookup software](spoken_norms/LICENSE) and [analysis code](code/LICENSE) are MIT licensed. The public main [tables](LICENSE) are CC BY-SA 4.0, with [source credits and notices](spoken_norms/NOTICES.txt). The separate [Emilia comparison file](data/zh_emilia_nc.LICENSE.md) is CC BY-NC 4.0. Keep the source notices when reusing the data.

The Japanese inventory uses JMdict material from the Electronic Dictionary Research and Development Group. See its [documentation](https://www.edrdg.org/jmdict/j_jmdict.html) and [licence](https://www.edrdg.org/edrdg/licence.html).
