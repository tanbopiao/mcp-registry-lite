# mcp-registry-lite

A lightweight MCP registry: one JSON file is the whole catalog, with a
read-only discovery API on top.

`mcp-registry-lite` does one thing well — it keeps a single append-only JSON
catalog of MCP servers (name, summary, vendor, type, categories, docs) and
serves it through a small read-only HTTP API with filtering and search.
Registration is append-only; existing entries are never overwritten. Nothing
else.

## Why

Existing MCP registries grow into full platforms: databases, OAuth flows,
review consoles, user systems. If all you need is "one catalog file, one
read-only API, an append-only onboarding rule", that complexity is dead
weight. `mcp-registry-lite` keeps the core and drops the rest.

The catalog field style follows the MCP Center data model (`name`, `title`,
`summary`, `vendor`, `type`, `categories`, `docs`, `lastUpdated`), so existing
catalog snapshots can be imported as-is.

## Install

No dependencies. Python 3.10+ standard library only.

```bash
git clone https://github.com/tanbopiao/mcp-registry-lite.git
cd mcp-registry-lite
```

## Use

```bash
python3 -m mcp_registry_lite.cli init registry.json
python3 -m mcp_registry_lite.cli add registry.json entry.json --audit audit.jsonl
python3 -m mcp_registry_lite.cli list registry.json --type remote --category "Developer Tools"
python3 -m mcp_registry_lite.cli diff registry.json baseline.json
python3 -m mcp_registry_lite.cli serve registry.json --port 8765
```

API:

- `GET /health` — liveness and entry count
- `GET /apis` — full catalog; filters `type`, `vendor`, `category`, `q`
- `GET /apis/<name>` — one entry

## Design

- **Zero dependencies** — Python standard library only.
- **One JSON file** — the catalog is the database; no state to migrate.
- **Append-only** — registration never overwrites; duplicates are rejected.
- **Traceable** — every registration appends a line to an optional audit log.
- **Diffable** — compare any catalog against a baseline snapshot to list new
  entries.
- **Small by design** — a few hundred lines of Python you can read in one
  sitting.

## Tests

```bash
python3 -m unittest discover -s test
bash scripts/smoke.sh
```

## License

MIT
