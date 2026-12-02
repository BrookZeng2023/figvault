# Design notes

## What an asset is

An asset is a **figure someone can reuse without opening the deck it came from.**
That sentence drives every decision here:

- a portable vector (`canonical.svg`) that opens in Illustrator, Inkscape, a
  browser, LaTeX, or an Office importer;
- a preview (`preview.png`) so a library can be browsed without rendering anything;
- the editable original (`source.pptx`) because a figure almost always needs a
  tweak before reuse;
- a manifest (`asset.json`) that states licence, provenance and geometry, because
  artwork without a licence is not reusable in a paper.

## Layers

```
interfaces -> adapters -> application -> domain
```

`domain` is the only layer with no dependencies; it may not import `pptx`, `PIL`
or `lxml`, and `.importlinter` enforces that. `application` defines the ports it
needs; `adapters` implement them; `interfaces` wires them together.

The payoff shows up as testability: the export use case runs in the test suite
with fake ports, so the unit tests need no LibreOffice, no Chrome and no fixture
decks. Only the end-to-end acceptance run touches real renderers.

## The rendering pipeline

```
deck.pptx
   └─ LibreOffice ──► page.pdf          faithful, keeps every shape
        └─ pdftocairo ──► page.svg      real vector paths
             ├─ tidy ──► canonical.svg  portable, sized, no external DTD
             └─ Chrome ──► preview.png  independent engine
                  └─ compare ──► fidelity number
```

Both intermediate formats are chosen for fidelity, not for tidiness:

- **PDF, not SVG, out of LibreOffice.** Its SVG exporter dropped shapes on a
  measured test page while its PDF exporter and PNG exporter kept them.
- **Chrome, not LibreOffice, for the preview.** A second engine is what makes the
  check meaningful; asking the authoring renderer to confirm its own output is
  not a test.

## Normalisation rules, and one deliberate omission

`svg_tidy` removes the external DOCTYPE, drops empty `font-face` declarations,
strips LibreOffice's ` embedded` suffix from font families, and gives the document
a physical size in px — converting from the unit the file already uses (`pt` from
poppler, `px`, `mm`, `in`) and only falling back to LibreOffice's 1/100 mm
convention when no unit is declared.

It deliberately keeps attributes in private namespaces (`ooo:`, `presentation:`).
Removing them was measured to make headless Chrome hang — reproducibly, on a
single attribute — and they are legal SVG that consumers ignore. That is recorded
in the module docstring so nobody "cleans it up" later.

## The fidelity budget

`figvault verify` reports the share of pixels differing beyond a tolerance
(default 2%), optionally searching small integer offsets so a one-pixel framing
difference between renderers is not reported as a content change.

On a 20-asset acceptance run against LibreOffice-rendered references: median
1.1%, worst 2.9%. The residual sits on glyph outlines and edges — the same vectors
rasterised at different resolutions — not on missing or moved geometry, which a
diff mask shows clearly.

The number is printed, never rounded into a pass/fail story. A maintainer should
be able to see *how* close a conversion was.

## Known limits

- Effects that the PDF stores as bitmaps (soft edges, shadows) stay bitmaps.
- Text is outlined, so it is not editable in the SVG; the pptx is.
- A deck must be split into single-page packages first. `figvault` refuses a
  multi-page deck rather than guessing which page was meant.