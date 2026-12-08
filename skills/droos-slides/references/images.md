# Images and 3D models

## Source order (keyless-first, verified live 2026-12-08)

1. **User files** — inspected; the outline is designed around them;
   never replaced silently.
2. **Wikimedia Commons API** (no key): `action=query&generator=search&
   gsrnamespace=6` (without namespace 6 you get zero results),
   `prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=1600`;
   licence from `extmetadata.LicenseShortName`. Strongest for exact
   entities (landmarks, manuscripts, artworks).
3. **Openverse API** (anonymous, rate-limited): `?q=…&
   license_type=commercial,modification` filters per-result licence.
4. **NASA Images API** for space/science: `images-api.nasa.gov/search`
   — record `nasa_id` and the collection's rights statement.
5. **Art Institute of Chicago API** for art/heritage:
   `api.artic.edu` search with `is_public_domain=true`, then IIIF URL
   `https://www.artic.edu/iiif/2/{image_id}/full/843,/0/default.jpg`
   (needs a `Referer` header).
6. **Pexels / Pixabay only if their keys already exist** in the user's
   environment (optional quality/diversity upgrade). Never ask the
   user to create an account or key to run the skill. Pixabay's 1280px
   cap makes it unfit for full-bleed heroes.
7. **Generated images** last, and only with consent (imagesMode).

Unsplash is excluded by default: its API mandates hotlinking, which
is incompatible with PPTX embedding and offline HTML. Universal rule:
download locally, always — no hotlinked images in any output.

## Licences as data

`_droos-slides/images/manifest.json` entries:
`{file, provider, source_url, author, license, tier, attribution_text, dims, alt}`.
Tiers: `no-attribution` (CC0/PDM/public domain), `attribution-required`
(CC BY — small inline credit printed on the slide itself + full entry
in `_droos-slides/licenses.md`), `manual` (user-supplied/unclear —
confirm before shipping). NC/ND/unknown licences are rejected
automatically. Credits never go inside speaker notes.

## Preparation (`scripts/prepare_images.py`, Pillow)

Probe (dims, EXIF orientation, size; warn on upscale) → normalise
(EXIF-transpose; RGB without dropping logo alpha channels) → crop to
slot ratio with focal anchor (`ImageOps.fit`) → resize to slot cap ×
DPR (never upscale; full-bleed = 1920×1080) → encode per route
(HTML: WebP/JPEG; PPTX: JPEG, PNG only for transparency) within
~150–300KB/image and ≤10MB/deck total → scrims: CSS overlays in HTML
(reversible), **baked darken/duotone into the derivative for PPTX**
(weak scrim support there). `--check` validates ratio/alt/size
against the manifest. Originals are never overwritten.

Standard slots: `bleed-16x9` (≥30% quiet area for text), `hero-21x9`,
`split-16x10`, `split-3x4`, `card-3x2`, `card-1x1` (uniform within a
group), `evidence-contain` (screenshots/manuscripts — never cropped),
`logo-contain`. Naming: `{nn}-{slot}-{english-slug}.ext` beside the
output. Alt text in deck language (+ English when dual); decorative
images get `alt=""`. In RTL decks mirror the *text* side, never the
image (faces/logos don't flip).

## 3D models (optional, topic-judged — never an intake question)

At G4 the agent judges whether the topic gains from a real 3D model
(anatomy, geography, engineering, space, mechanisms — car → 3D car,
tree → 3D tree). Benefiting topics get concrete model proposals in
the outline table (approve/reject there); others are not mentioned.

Keyless sources: **Poly Haven** (CC0, glTF direct + keyless API) ·
**Kenney** (CC0 GLB packs) · **Poly Pizza** (per-model CC0/CC-BY GLB) ·
Smithsonian/Wikimedia via Openverse. Manual-with-consent: **Sketchfab**
(downloadable models, auto GLB; CC-BY needs inline attribution) ·
**Quaternius** (licence changed 2026 to QAL: embedding in a finished
product is fine, redistributing the asset packs is not — check per
pack).

Preparation: single `.glb` with embedded textures (convert via
Blender headless or gltf-transform) → triangle/size budget → mandatory
preview image → calibrate `meterPerModelUnit` (default 0.5; documented
guidance `1/maxDimension`) → insert with controlled camera
(pos/lookAt/fov) → record in the same licence manifest. PowerPoint
2019+ renders the model; LibreOffice/Google Slides show the preview —
which must therefore look like a finished slide image, not a wireframe.
Safe fallback is always the static preview image.
