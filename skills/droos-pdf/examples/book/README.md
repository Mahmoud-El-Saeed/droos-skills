# droos-pdf book-mode example — pilot sample (not the whole book)

A faithful-restyle **pilot sample** built with book mode
(`references/book.md`): generated title page + full original-order TOC +
the opening pages of the introduction only, in original wording/order,
with exactly one editor aid (a mindmap of the three highlighted sides).

`pilot/` contains the built sample: `pilot.pdf` (print), `pilot-screen.pdf`
(screen variant), `index.html`, and `cover-cmyk.pdf` (separate CMYK print
cover, front only). TOC page numbers in the pilot are provisional (only
`مقدمة` exists yet, resolved to its real pilot page); full numbers are
resolved by `resolve_toc.py` over the complete book at production time.

Rebuild:

```bash
S=../../scripts
python3 $S/assemble_book.py book_manifest.json pilot/body.html
python3 $S/build.py meta.json pilot/body.html pilot/index.html
node $S/render_pdf.js pilot/index.html pilot/pilot-raw.pdf
python3 $S/resolve_toc.py pilot/pilot-raw.pdf meta.json pilot/meta.resolved.json
python3 $S/build.py pilot/meta.resolved.json pilot/body.html pilot/index.html
python3 $S/book_pdf.py pilot/index.html pilot/pilot.pdf --variant print
# screen variant: copy meta.resolved.json with "screen_decor": true -> meta-screen.json, rebuild then:
# python3 $S/book_pdf.py pilot/index-screen.html pilot/pilot-screen.pdf --variant screen
python3 $S/make_cover.py --meta meta.json --html pilot/cover.html
node $S/render_pdf.js pilot/cover.html pilot/cover-rgb.pdf --width 216mm --height 303mm --top 0mm --bottom 0mm --left 0mm --right 0mm --no-header-footer
python3 $S/make_cover.py --convert pilot/cover-rgb.pdf pilot/cover-cmyk.pdf
python3 $S/make_cover.py --check pilot/cover-cmyk.pdf
# verify (pilot TOC lists sections not yet produced -> --allow-missing-toc):
python3 $S/verify.py pilot/index.html pilot/pilot.pdf --book --allow-missing-toc \
  --manifest book_manifest.json --meta pilot/meta.resolved.json \
  --aids-max 1 --check-fill --min-pages 1 --max-pages 80
```
