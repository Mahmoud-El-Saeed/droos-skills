# droos-pdf example — smallest complete lesson

The minimal complete input/output pair for the
[`droos-pdf`](../../skills/droos-pdf/) skill:

| File | What |
|---|---|
| [`meta.json`](meta.json) | lesson metadata (title, theme, page range) |
| [`body.html`](body.html) | lesson body fragment (the agent writes this part) |
| [`sample.pdf`](sample.pdf) | built output: print-ready A4 PDF + offline HTML lesson |

More rendered samples (Classic / Teal / Band themes) are in the repo-root
[`previews/`](../../previews/) folder, linked from the main README.

Rebuild it yourself with the skill installed:

```bash
# from a folder containing meta.json + body.html:
python3 <skill>/scripts/build.py meta.json body.html index.html --theme classic
```
