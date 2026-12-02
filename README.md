# figvault

Turn slide decks into a **reusable, verifiable library of vector figure assets**.

A 500-page figure deck is 500 drawings you cannot search, reuse, or cite. `figvault`
exports every page as a self-contained asset — canonical SVG, a preview, the original
page, and a JSON-LD manifest carrying licence and provenance — then checks that the
vector really does match the source artwork.

```
deck.pptx ──► canonical.svg ──► preview.png
              asset.json (licence, provenance, geometry, derivatives)
              source.pptx (the page you can still edit in PowerPoint)
```

## Why

Figures live in slides because that is where people draw them, but a slide deck is a
bad asset format: it is opaque, unsearchable, unlicensed, and every reuse starts with
a screenshot. Vector artwork already sits inside those decks — it just needs to be
lifted out with enough metadata to be trusted.

## Install

```bash
pip install figvault           # or: pip install -e ".[dev]"
```

Requirements: Python 3.10+.

`figvault` shells out to two external renderers:

| Renderer | Used for | Override |
|---|---|---|
| LibreOffice | deck page → PDF | `FIGVAULT_SOFFICE` |
| poppler `pdftocairo` | PDF → SVG | `FIGVAULT_PDFTOCAIRO` |
| Chrome / Chromium | SVG → PNG preview | `FIGVAULT_CHROME` |

```bash
figvault doctor      # shows which renderers were found
```

## Quickstart

Export a directory of single-page `.pptx` files as a vault:

```bash
figvault export \
  --source ./snippets/main \
  --out ./vault \
  --deck main \
  --category labware \
  --license CC-BY-4.0
```

Build the gallery document that indexes the vault:

```bash
figvault catalogue --root ./vault --out ./vault/assets.json --title "Lab figures"
```

Check that every preview still matches its reference raster:

```bash
figvault verify --root ./vault --threshold 0.02
```

## What lands on disk

```
vault/
└── main-003_c01/
    ├── canonical.svg     # portable vector, the primary derivative
    ├── preview.png       # transparent raster, rendered by Chrome
    ├── source.pptx       # single-page deck, still editable in PowerPoint
    └── asset.json        # JSON-LD manifest
```

`asset.json`:

```json
{
  "@context": {"@vocab": "https://schema.org/", "fv": "https://figvault.dev/schema/"},
  "@type": "ImageObject",
  "identifier": "main-003_c01",
  "name": "Beaker",
  "category": "labware",
  "license": "https://creativecommons.org/licenses/by/4.0/",
  "fv:licenseId": "CC-BY-4.0",
  "contentUrl": "canonical.svg",
  "geometry": {"width": 2175000, "height": 2339000, "unit": "emu", "aspectRatio": 0.9299},
  "provenance": {"deck": "main", "slide": 3, "sourceSha256": "…", "tool": "figvault 0.1.0"}
}
```

## Design

Four layers, dependencies pointing inwards only:

```
interfaces/    CLI: argument parsing, wiring
adapters/      LibreOffice, Chrome, python-pptx, Pillow, the filesystem
application/   use cases (export, verify, catalogue) + ports
domain/        asset model, licences, JSON-LD; standard library only
```

Ports are `typing.Protocol` definitions, so a use case never imports a renderer. The
domain layer cannot import `python-pptx`, `Pillow` or any adapter — enforced by
`import-linter` (`.importlinter`).

Files stay under ~200 lines and functions under ~50 (`code-shape check`), which keeps
each module responsible for one thing.

### Two renderers, on purpose

SVG is produced by LibreOffice and the preview by Chrome. Rendering through a
*different* engine than the one that wrote the SVG is what catches vector output that
only looks correct inside its authoring tool.

### Fidelity budget

`figvault verify` reports the share of pixels differing beyond a tolerance (default
2%). The budget absorbs antialiasing and font hinting between two engines; anything
above it is a real geometry change. We do not call a mismatch "passing" — the number is
printed so a human can judge it.

## Limitations

- **Fonts.** Text stays live (`fv:textLive: true`) so it remains editable. A machine
  without the original fonts will substitute them; outline the text upstream if you
  need pixel stability across machines.
- **Effects.** Soft edges, shadows and blurs stored as `.wdp` bitmaps are not vector
  and may not survive export. They are reported, not hidden.
- **PowerPoint-only constructs.** SmartArt, charts and OLE objects come through as
  whatever the renderer can flatten.

## Roadmap

- [ ] outline text to paths on request (`--text-to-path`)
- [ ] 3D assets: glTF/USD derivatives beside the 2D ones
- [ ] semantic search over names, synonyms and embedded previews
- [ ] provenance graph: which document used which asset
- [ ] citation export (BibTeX / CRediT) for assets used in a paper

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Run `pytest`, `ruff check`, `import-linter`
and `code-shape check` before opening a pull request.

## License

MIT. Assets you export keep whatever licence you declare for them; `figvault` never
grants rights to artwork it did not create.