# Licence for zh_emilia_nc.csv

`zh_emilia_nc.csv` holds counts of the Mandarin phrase list in the Mandarin (ZH) portion of the Emilia speech corpus
(He et al., 2024; https://huggingface.co/datasets/Amphion/Emilia-Dataset), 509.0 million characters of machine transcripts.
Emilia is licensed CC BY-NC 4.0, so this file is released under **CC BY-NC 4.0** (https://creativecommons.org/licenses/by-nc/4.0/),
not under the CC BY-SA 4.0 licence of the rest of this repository. No transcript text is included.

Columns: id, item, type, sources, mined (as in zh.csv), emilia_count (raw matcher hits, before the false-match check),
emilia_speakers (Emilia speakers with at least one hit), emilia_per_million (hits per million characters).
