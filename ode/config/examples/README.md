# ODE config examples

All files here are **examples only**; ODE does not read them unless passed via
`--config` or copied into a domain config.

## 1. Switch the research topic (new domain)

Copy `custom-domain.example.json` to `ode/config/domains/<your-topic>.json`,
edit keywords/candidates, then:

```sh
python3 -m ode init --run-id my-topic-2026-12-24 --domain <your-topic> --adapter mock
```

`--domain` also accepts an absolute path to a JSON file.

## 2. Override thresholds / budget for a run

```sh
python3 -m ode init --run-id budget-test --adapter mock \
  --config ode/config/examples/overrides.example.json
```

## 3. Scripted mock scenario (offline tests / approval gate demo)

`passing-case.example.json` scripts one candidate (C1) so that all gates pass
under mock data. It is **mock only** and must never be used as market evidence.

```sh
python3 -m ode init --run-id mock-pass --adapter mock \
  --config ode/config/examples/passing-case.example.json
python3 -m ode run --run-id mock-pass --adapter mock
python3 -m ode report --run-id mock-pass
```

## 4. Selecting a real adapter (explicit)

Real execution is never implicit:

- `--adapter data` — offline analysis of imported real snapshots (safe, read-only)
- `--adapter mock` — deterministic simulation (clearly tagged `mock=true`)
- `--adapter orca` — read-only probe; execution returns **BLOCKED** until the
  Orca worker dispatch/callback contract is verified
- `--adapter harness` — explicit **BLOCKED**

