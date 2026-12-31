#!/usr/bin/env bash
# End-to-end smoke: real server, real registration, real HTTP calls.
# Exit 0 = pass.
set -euo pipefail
cd "$(dirname "$0")/.."

PORT=8791
BASE="http://127.0.0.1:${PORT}"
WORK="$(mktemp -d)"
trap 'kill ${SRV_PID:-0} 2>/dev/null || true; rm -rf "$WORK"' EXIT

python3 -m mcp_registry_lite.cli init "$WORK/registry.json"

cat > "$WORK/e1.json" <<'EOF'
{"name":"demo-search","title":"Demo Search","summary":"search tools","vendor":"Internal","type":"remote","endpoint":"https://search.example/mcp","categories":"Developer Tools"}
EOF
cat > "$WORK/e2.json" <<'EOF'
{"name":"demo-fs","title":"Demo FS","summary":"local file tools","vendor":"Internal","type":"local","categories":"Developer Tools"}
EOF

python3 -m mcp_registry_lite.cli add "$WORK/registry.json" "$WORK/e1.json" --audit "$WORK/audit.jsonl" >/dev/null
python3 -m mcp_registry_lite.cli add "$WORK/registry.json" "$WORK/e2.json" --audit "$WORK/audit.jsonl" >/dev/null

# duplicate registration must fail
if python3 -m mcp_registry_lite.cli add "$WORK/registry.json" "$WORK/e1.json" >/dev/null 2>&1; then
  echo "SMOKE FAIL: duplicate registration was accepted" >&2; exit 1
fi

python3 -m mcp_registry_lite.cli serve "$WORK/registry.json" --port "$PORT" &
SRV_PID=$!
for i in $(seq 1 50); do
  if curl -sf "$BASE/health" >/dev/null 2>&1; then break; fi
  sleep 0.1
done

python3 - "$BASE" <<'EOF'
import json, sys, urllib.request
base = sys.argv[1]
get = lambda p: json.load(urllib.request.urlopen(base + p))

health = get("/health")
assert health == {"status": "ok", "count": 2}, health

full = get("/apis")
assert full["count"] == 2, full

remote = get("/apis?type=remote")
assert remote["count"] == 1 and remote["servers"][0]["name"] == "demo-search", remote

one = get("/apis/demo-fs")
assert one["title"] == "Demo FS", one

try:
    urllib.request.urlopen(base + "/apis/nope")
    raise AssertionError("expected 404")
except urllib.error.HTTPError as e:
    assert e.code == 404

bad = base + "/apis?type=nope"
try:
    urllib.request.urlopen(bad)
    raise AssertionError("expected 400")
except urllib.error.HTTPError as e:
    assert e.code == 400

print("SMOKE OK: health/apis/filter/detail/404/400 all pass")
EOF

# audit log has exactly two register lines
LINES=$(wc -l < "$WORK/audit.jsonl")
[ "$LINES" -eq 2 ] || { echo "SMOKE FAIL: audit lines=$LINES" >&2; exit 1; }

echo "SMOKE OK: exit 0"
