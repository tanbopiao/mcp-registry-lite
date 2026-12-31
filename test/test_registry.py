import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mcp_registry_lite.registry import (diff_against, empty_registry, load_registry,
                              normalize_entry, query, register, save_registry)


def entry(**kw):
    base = {"name": "demo", "title": "Demo", "summary": "a demo server",
            "vendor": "Internal", "type": "remote", "endpoint": "https://x/mcp"}
    base.update(kw)
    return base


class TestValidation(unittest.TestCase):
    def test_valid_entry_normalizes(self):
        e = normalize_entry(entry(categories="Dev Tools, Data"))
        self.assertEqual(e["categories"], ["Dev Tools", "Data"])
        self.assertTrue(e["lastUpdated"].endswith("Z"))

    def test_bad_name_rejected(self):
        for bad in ["", "has space", "a__b", None, 42]:
            with self.assertRaises(ValueError):
                normalize_entry(entry(name=bad))

    def test_bad_type_rejected(self):
        with self.assertRaises(ValueError):
            normalize_entry(entry(type="sideways"))

    def test_remote_without_endpoint_ok(self):
        e = normalize_entry(entry(endpoint=None))
        self.assertEqual(e["type"], "remote")

    def test_local_without_endpoint_ok(self):
        e = normalize_entry(entry(type="local", endpoint=None))
        self.assertEqual(e["type"], "local")


class TestAppendOnly(unittest.TestCase):
    def setUp(self):
        self.reg = empty_registry()

    def test_register_adds(self):
        register(self.reg, entry(name="a"))
        self.assertEqual(len(self.reg["servers"]), 1)

    def test_duplicate_rejected(self):
        register(self.reg, entry(name="a"))
        with self.assertRaises(ValueError):
            register(self.reg, entry(name="a", title="Changed"))

    def test_save_load_roundtrip(self):
        import tempfile
        register(self.reg, entry(name="a"))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.json")
            save_registry(p, self.reg)
            loaded = load_registry(p)
            self.assertEqual(loaded["servers"][0]["name"], "a")

    def test_audit_log_written(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            audit = os.path.join(d, "audit.jsonl")
            register(self.reg, entry(name="a"), audit_path=audit)
            lines = [json.loads(l) for l in open(audit, encoding="utf-8")]
            self.assertEqual(lines[0]["name"], "a")
            self.assertEqual(lines[0]["action"], "register")


class TestQuery(unittest.TestCase):
    def setUp(self):
        self.reg = empty_registry()
        register(self.reg, entry(name="alpha", type="remote", vendor="Internal",
                                 categories="Dev Tools", summary="build things"))
        register(self.reg, entry(name="beta", type="local", vendor="Partner",
                                 categories="Data", summary="data tools"))

    def test_filter_type(self):
        self.assertEqual([s["name"] for s in query(self.reg, type="local")], ["beta"])

    def test_filter_vendor(self):
        self.assertEqual([s["name"] for s in query(self.reg, vendor="partner")], ["beta"])

    def test_filter_category(self):
        self.assertEqual([s["name"] for s in query(self.reg, category="dev")], ["alpha"])

    def test_search_q(self):
        self.assertEqual([s["name"] for s in query(self.reg, q="build")], ["alpha"])

    def test_bad_type_query_raises(self):
        with self.assertRaises(ValueError):
            query(self.reg, type="nope")


class TestDiff(unittest.TestCase):
    def test_new_entries_detected(self):
        import tempfile
        reg = empty_registry()
        register(reg, entry(name="alpha"))
        register(reg, entry(name="brand-new"))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "base.json")
            json.dump({"servers": [{"name": "alpha"}]}, open(p, "w"))
            new = diff_against(reg, p)
            self.assertEqual([s["name"] for s in new], ["brand-new"])


if __name__ == "__main__":
    unittest.main()
