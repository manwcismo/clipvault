import json
import tempfile
from unittest import mock
import unittest
from pathlib import Path

from clipvault.cli import main
from clipvault.core import Vault


class ClipVaultTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "vault.json"
        self.vault = Vault(self.store)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_list_newest_first(self):
        self.vault.add("first")
        self.vault.add("second")
        texts = [e["text"] for e in self.vault.list()]
        self.assertEqual(texts, ["second", "first"])

    def test_dedupe_moves_to_top(self):
        self.vault.add("hello")
        self.vault.add("world")
        self.vault.add("hello")
        self.assertEqual(len(self.vault.list()), 2)
        self.assertEqual(self.vault.list()[0]["text"], "hello")

    def test_pin_sorts_first_and_survives_reload(self):
        e = self.vault.add("keep me")
        self.vault.add("newer")
        self.vault.set_pinned(e["id"], True)
        reloaded = Vault(self.store)
        self.assertEqual(reloaded.list()[0]["text"], "keep me")
        self.assertEqual(len(reloaded.list(pinned_only=True)), 1)

    def test_search_case_insensitive(self):
        self.vault.add("Hello World")
        self.vault.add("other")
        self.assertEqual(len(self.vault.search("hello")), 1)

    def test_delete(self):
        e = self.vault.add("bye")
        self.vault.delete(e["id"])
        self.assertEqual(self.vault.list(), [])

    def test_export_formats(self):
        self.vault.add("alpha")
        self.vault.add("beta")
        data = json.loads(self.vault.export("json"))
        self.assertEqual(len(data), 2)
        self.assertIn("alpha", self.vault.export("txt"))

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            self.vault.add("   ")

    def test_ambiguous_prefix_rejected_exact_id_wins(self):
        self.store.write_text(json.dumps({"entries": [
            {"id": "demo0001", "text": "one", "pinned": False, "ts": 2},
            {"id": "demo0002", "text": "two", "pinned": False, "ts": 1},
            {"id": "demo", "text": "exact", "pinned": False, "ts": 3},
        ]}), encoding="utf-8")
        vault = Vault(self.store)
        with self.assertRaises(ValueError):
            vault.delete("demo0")
        self.assertEqual(vault.get("demo")["text"], "exact")
        self.assertEqual(vault.delete("demo0001")["text"], "one")

    def test_malformed_entries_normalised_not_crashing(self):
        self.store.write_text(json.dumps({"entries": [
            {"id": "x"},
            {"text": "kept"},
            "junk",
            {"id": "y", "text": "also kept", "pinned": True, "ts": "bad"},
        ]}), encoding="utf-8")
        vault = Vault(self.store)
        self.assertEqual([e["text"] for e in vault.list()],
                         ["also kept", "kept"])

    def test_corrupt_store_backed_up_before_overwrite(self):
        self.store.write_text("not json {", encoding="utf-8")
        vault = Vault(self.store)
        vault.add("fresh")
        backups = list(Path(self.tmp.name).glob("vault.json.corrupt-*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), "not json {")
        self.assertEqual(Vault(self.store).list()[0]["text"], "fresh")

    def test_cli_errors_return_1_without_traceback(self):
        store = str(self.store)
        self.assertEqual(main(["--store", store, "pin", "nope123"]), 1)
        self.assertEqual(main(["--store", store, "add", "   "]), 1)
        self.assertEqual(main(["--store", store, "delete", ""]), 1)

    def test_cli_copy_uses_clipboard_writer(self):
        store = str(self.store)
        entry = self.vault.add("copy me")
        with mock.patch("clipvault.cli.set_clipboard") as writer:
            self.assertEqual(
                main(["--store", store, "copy", entry["id"]]), 0)
        writer.assert_called_once_with("copy me")

    def test_cli_roundtrip(self):
        store = str(self.store)
        self.assertEqual(main(["--store", store, "add", "cli text"]), 0)
        self.assertEqual(main(["--store", store, "list"]), 0)
        self.assertEqual(main(["--store", store, "search", "cli"]), 0)
        out = Path(self.tmp.name) / "export.json"
        self.assertEqual(
            main(["--store", store, "export", "-o", str(out)]), 0)
        self.assertIn("cli text", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
