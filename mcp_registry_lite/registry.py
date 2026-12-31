"""mcp-registry-lite core: a lightweight MCP registry.

One JSON file is the whole catalog. Registration is append-only; discovery is
read-only. Compatible field style with the MCP Center /apis data model.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Any

NAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
VALID_TYPES = ("local", "remote")
VALID_LIFECYCLE = ("design", "preview", "ga", "deprecated")

REGISTRY_NAME = "mcp-registry-lite"
SCHEMA_VERSION = 1


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def empty_registry() -> dict:
    return {"registry": REGISTRY_NAME, "schemaVersion": SCHEMA_VERSION, "servers": []}


def load_registry(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return normalize_registry(json.load(f))


def normalize_registry(raw: Any) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("registry must be a JSON object")
    servers = raw.get("servers", [])
    if not isinstance(servers, list):
        raise ValueError('"servers" must be a list')
    out = empty_registry()
    out["servers"] = [normalize_entry(s) for s in servers]
    names = [s["name"] for s in out["servers"]]
    if len(names) != len(set(names)):
        raise ValueError("duplicate server names in registry")
    return out


def normalize_entry(raw: Any) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("entry must be a JSON object")
    name = raw.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name) or "__" in name:
        raise ValueError(f'invalid "name": {name!r}')
    entry = {
        "name": name,
        "title": _str_field(raw, "title", default=name),
        "summary": _str_field(raw, "summary", default=""),
        "vendor": _str_field(raw, "vendor", default="Internal"),
        "type": raw.get("type", "remote"),
        "categories": _categories(raw.get("categories")),
        "docs": _docs(raw.get("docs")),
        "endpoint": _optional_str(raw.get("endpoint"), "endpoint"),
        "lastUpdated": _str_field(raw, "lastUpdated", default=None) or now_iso(),
    }
    if entry["type"] not in VALID_TYPES:
        raise ValueError(f'"type" must be one of {VALID_TYPES}, got {entry["type"]!r}')
    return entry


def _str_field(raw: dict, key: str, default: Any) -> str:
    v = raw.get(key, default)
    if v is not None and not isinstance(v, str):
        raise ValueError(f'"{key}" must be a string')
    return v if v is not None else default


def _optional_str(v: Any, key: str) -> str | None:
    if v is None:
        return None
    if not isinstance(v, str):
        raise ValueError(f'"{key}" must be a string')
    return v


def _categories(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [c.strip() for c in v.split(",") if c.strip()]
    if isinstance(v, list) and all(isinstance(c, str) for c in v):
        return list(v)
    raise ValueError('"categories" must be a string or list of strings')


def _docs(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [v]
    if isinstance(v, list) and all(isinstance(d, str) for d in v):
        return list(v)
    raise ValueError('"docs" must be a string or list of strings')


def save_registry(path: str, registry: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(registry, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def register(registry: dict, entry: Any, audit_path: str | None = None) -> dict:
    """Append-only registration. Existing names are never overwritten."""
    normalized = normalize_entry(entry)
    names = {s["name"] for s in registry["servers"]}
    if normalized["name"] in names:
        raise ValueError(f'"{normalized["name"]}" already registered (append-only)')
    registry["servers"].append(normalized)
    if audit_path:
        with open(audit_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"action": "register", "name": normalized["name"],
                                "at": now_iso()}, ensure_ascii=False) + "\n")
    return normalized


def query(registry: dict, *, type: str | None = None, vendor: str | None = None,
          category: str | None = None, q: str | None = None) -> list[dict]:
    servers = registry["servers"]
    if type:
        if type not in VALID_TYPES:
            raise ValueError(f'"type" must be one of {VALID_TYPES}')
        servers = [s for s in servers if s["type"] == type]
    if vendor:
        servers = [s for s in servers if s["vendor"].lower() == vendor.lower()]
    if category:
        c = category.lower()
        servers = [s for s in servers
                   if any(c == cat.lower() or c in cat.lower() for cat in s["categories"])]
    if q:
        needle = q.lower()
        servers = [s for s in servers
                   if needle in s["name"].lower() or needle in s["title"].lower()
                   or needle in s["summary"].lower()]
    return servers


def diff_against(registry: dict, baseline_path: str) -> list[dict]:
    """Return entries whose names are absent from a baseline catalog file."""
    with open(baseline_path, "r", encoding="utf-8") as f:
        baseline = json.load(f)
    base = baseline.get("servers", baseline if isinstance(baseline, list) else [])
    known = {s.get("name") for s in base}
    return [s for s in registry["servers"] if s["name"] not in known]
