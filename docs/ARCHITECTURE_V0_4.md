# TNMAA v0.4.0 — Core Architecture

## Architecture decision
TNMAA is moving toward a hybrid, local-first architecture for Windows and macOS,
with a multilingual Arabic/French/English interface. The existing browser app
remains available and the native desktop shell hosts that same local application.

## Layers

- `engine/`: stable, UI-independent facade over the existing core, advanced,
  comparison and vocal-melody algorithms.
- `backend/`: existing FastAPI endpoints and v0.3.x analysis implementations.
- `core/`: shared runtime paths and non-destructive SQLite initialization.
- `frontend/`: existing responsive multilingual web interface.
- `desktop/`: optional pywebview native shell for Windows/macOS.
- `data/`: local SQLite research library.

## Compatibility policy

1. Existing API routes and response structures are retained.
2. Existing analyzer modules and their formulas are not rewritten in v0.4.0.
3. The existing `analyses` SQLite table and stored JSON are retained.
4. Desktop dependencies are optional; the Web edition remains installable without them.
5. No audio is sent to a cloud service by this local desktop shell.

## Launch

Web edition: follow `README.md` and run `uvicorn backend.main:app --host 127.0.0.1 --port 8000`.

Desktop edition: install `desktop/requirements.txt`, then run
`python -m desktop.launcher` from the `app` directory.

## Important current boundary

The v0.4.0 engine facade is the stable integration boundary for new clients.
Existing API routes continue using the established v0.3.x functions directly in
this compatibility release. Subsequent work can migrate routes to the facade
incrementally, with regression tests before each migration. Cloud sync, accounts,
collaboration and hosted storage are not implemented in this release.
