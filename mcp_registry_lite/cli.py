#!/usr/bin/env python3
"""mcp-registry-lite CLI — lightweight MCP registry.

Commands:
  init    <registry.json>                     create an empty registry
  add     <registry.json> <entry.json>        append-only registration
  list    <registry.json> [filters]           query the catalog
  diff    <registry.json> <baseline.json>     entries absent from baseline
  serve   <registry.json> [--port N]          read-only discovery API
"""

from __future__ import annotations

import argparse
import json
import sys

from .registry import (diff_against, empty_registry, load_registry, query,
                       register, save_registry)
from .server import serve


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mcp-registry-lite")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("registry")

    p_add = sub.add_parser("add")
    p_add.add_argument("registry")
    p_add.add_argument("entry", help="entry JSON file, or - for stdin")
    p_add.add_argument("--audit", default=None, help="append-only audit log path")

    p_list = sub.add_parser("list")
    p_list.add_argument("registry")
    p_list.add_argument("--type", dest="type")
    p_list.add_argument("--vendor")
    p_list.add_argument("--category")
    p_list.add_argument("--q")

    p_diff = sub.add_parser("diff")
    p_diff.add_argument("registry")
    p_diff.add_argument("baseline")

    p_serve = sub.add_parser("serve")
    p_serve.add_argument("registry")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8765)

    args = parser.parse_args(argv)

    if args.cmd == "init":
        save_registry(args.registry, empty_registry())
        print(f"initialized {args.registry}")
        return 0

    if args.cmd == "add":
        registry = load_registry(args.registry)
        raw = sys.stdin.read() if args.entry == "-" else open(args.entry, encoding="utf-8").read()
        entry = register(registry, json.loads(raw), audit_path=args.audit)
        save_registry(args.registry, registry)
        print(json.dumps(entry, ensure_ascii=False))
        return 0

    if args.cmd == "list":
        registry = load_registry(args.registry)
        servers = query(registry, type=args.type, vendor=args.vendor,
                        category=args.category, q=args.q)
        print(json.dumps({"count": len(servers), "servers": servers}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "diff":
        registry = load_registry(args.registry)
        new = diff_against(registry, args.baseline)
        print(json.dumps({"count": len(new), "servers": new}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "serve":
        registry = load_registry(args.registry)
        httpd = serve(registry, host=args.host, port=args.port)
        print(f"mcp-registry-lite serving {args.registry} on http://{args.host}:{args.port}")
        httpd.serve_forever()
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
