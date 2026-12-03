import tempfile
import unittest
from pathlib import Path
from contextforge.core import select_context


class ContextForgeTests(unittest.TestCase):
    def test_selects_relevant_files_with_exact_byte_budget(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "src").mkdir()
            (root / "src/router.py").write_text("def route(): return 'fallback'\n", encoding="utf-8")
            (root / "notes.md").write_text("unrelated prose\n", encoding="utf-8")
            result = select_context(root, "route fallback", 100)
            self.assertEqual([row["path"] for row in result["files"]], ["src/router.py"])
            self.assertEqual(result["used_bytes"], len((root / "src/router.py").read_bytes()))

    def test_excludes_sensitive_names_and_generated_directories(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".env").write_text("API_KEY=example-not-a-secret\n", encoding="utf-8")
            (root / "credentials.json").write_text("{}", encoding="utf-8")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "match.js").write_text("route", encoding="utf-8")
            (root / "app.py").write_text("route fallback", encoding="utf-8")
            result = select_context(root, "route fallback", 1000)
            skipped = {(row["path"], row["reason"]) for row in result["skipped"]}
            self.assertIn((".env", "sensitive_name"), skipped)
            self.assertIn(("credentials.json", "sensitive_name"), skipped)
            self.assertNotIn("node_modules/match.js", [row["path"] for row in result["files"]])

    def test_budget_overflow_is_reported(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "a.py").write_text("routing", encoding="utf-8")
            result = select_context(root, "routing", 2)
            self.assertEqual(result["files"], [])
            self.assertIn(("a.py", "byte_budget"), {(x["path"], x["reason"]) for x in result["skipped"]})

    def test_invalid_query_and_budget_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError, "searchable"):
                select_context(td, "!!!", 100)
            with self.assertRaisesRegex(ValueError, "positive integer"):
                select_context(td, "route", True)

    def test_user_ignore_glob_is_applied(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "private.py").write_text("route", encoding="utf-8")
            result = select_context(root, "route", 100, ignore_patterns=["private.py"])
            self.assertEqual(result["files"], [])
            self.assertEqual(result["skipped"][0]["reason"], "user_ignore")

if __name__ == "__main__":
    unittest.main()
