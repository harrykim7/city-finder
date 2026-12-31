# City Finder

Ranks world cities by what matters to you. A static site: scoring runs in the browser, with no accounts and no tracking.

- `web/`: the site (Vite, React, TypeScript)
- `pipeline/`: Python scripts that collect the data and write `web/public/data/`
- `docs/METHODS.md`: formulas, sources, licences and limits

## Run it

```bash
cd web && npm install && npm run dev
```

Tests: `npm test` in `web/`, and `PYTHONPATH=. .venv/bin/python -m pytest` in `pipeline/` (needs the raw data, which is not in this repository).

## Update and deploy

1. In `pipeline/`: `PYTHONPATH=. .venv/bin/python build.py --partial --public`. `--partial` leaves out cities still waiting for climate data. `--public` leaves out sources we don't have permission to publish.
2. In `web/`: `npm test && npx cf deploy`

The web build stops if the data was made without `--public`. Don't commit that data either.
