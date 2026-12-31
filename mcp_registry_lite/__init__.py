"""mcp-registry-lite — a lightweight MCP registry (single JSON catalog + read-only API)."""

from .registry import (diff_against, empty_registry, load_registry, normalize_entry,
                       normalize_registry, query, register, save_registry)
from .server import serve

__all__ = [
    "diff_against", "empty_registry", "load_registry", "normalize_entry",
    "normalize_registry", "query", "register", "save_registry", "serve",
]
__version__ = "0.1.0"
