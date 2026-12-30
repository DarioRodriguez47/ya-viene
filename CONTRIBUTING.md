# Contributing

## Before writing code

- Every change starts as an OpenSpec change in `openspec/changes/` and needs a person's approval. See `AGENTS.md`.
- `contracts/` is the only thing back end and front end share. Code follows the contracts, not the other way round.
- Read `docs/architecture.md` and the records in `docs/adr/`.

## Setup

You need [uv](https://docs.astral.sh/uv/), Node 22, pnpm and Docker.

```sh
cd backend && uv sync && cd ..
cd frontend && pnpm install --frozen-lockfile && cd ..
```

## Checks

Run from the repository root. CI runs the same ones.

```sh
node scripts/checks.mjs lint         # ruff, import-linter, eslint
node scripts/checks.mjs types        # mypy, tsc
node scripts/checks.mjs unit         # fast tests
node scripts/checks.mjs integration  # tests against real Redis and PostgreSQL containers
```

## Back-end layout

- `backend/libs/platform`: what every service shares.
- `backend/services/<name>`: distribution `yaviene-<name>`, package `src/<name>`, tests in `tests/`.
  It is picked up by the workspace automatically, and import-linter checks its layers as long as it
  is listed in `backend/pyproject.toml`.
- Tests that need containers carry `@pytest.mark.integration`. The `redis_client`, `redis_url` and
  `postgres_dsn` fixtures are available everywhere.

## Commits and pull requests

One commit per task, imperative mood, in English. A pull request names the stories it covers and
includes the result of the checks.

## Service conventions

- `python -m <service>` starts it. HTTP services listen on port 8000 and expose `/health`; the edge strips `/api/<service>`.
- Settings come from environment variables: `REDIS_URL`, `DATABASE_URL`, `NETWORK_URL`, `INGESTION_URL`, `DEVICE_KEY`, `FAULTS_ENABLED`, plus the service's own.
- A worker owner id is `<hostname>-<random>`, so two replicas never collide.
- Processes are crash-only: on an unrecoverable error they exit and the container restarts them.
