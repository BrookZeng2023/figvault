# Contributing

## Setup

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
```

## Before a pull request

```bash
pytest                                   # unit tests, no renderers needed
ruff check src tests && ruff format --check src tests
lint-imports                             # layer contracts (.importlinter)
code-shape check src tests               # <=200 line files, <=50 line functions
```

The renderer-backed path needs LibreOffice and Chrome. If either is missing those
steps are skipped rather than failed:

```bash
figvault doctor
```

## Layers

Imports only point inwards:

```
interfaces -> adapters -> application -> domain
```

- `domain/` uses the standard library only. No `pptx`, no `PIL`, no I/O.
- `application/` talks to `typing.Protocol` ports in `ports.py`.
- `adapters/` implements those ports and owns every external dependency.
- `interfaces/` parses arguments and wires adapters to use cases.

Adding a renderer means adding an adapter, not editing a use case.

## Style

- Files under ~200 lines, functions under ~50. Split by responsibility, not by size.
- Type annotations on public functions; `from __future__ import annotations`.
- Tests cover contracts and failure paths, not every line. A test whose body is only
  `pass` is rejected by `code-shape`.
- New behaviour needs a test that fails without the change.

## Assets and licences

Never add artwork to a fixture set unless its licence allows redistribution. When you
do, record the licence in the asset manifest and credit the creator — the manifest is
what downstream users rely on.