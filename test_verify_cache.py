import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import verify_cache


class VerifyCacheTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.input_path = os.path.join(self.dir, "input.txt")
        self.cache_path = os.path.join(self.dir, "cache.json")
        with open(self.input_path, "w", encoding="utf-8") as f:
            f.write("version 1\n")
        self.checks = [{
            "name": "always passes",
            "command": [sys.executable, "-c", "print('ok')"],
            "inputs": [self.input_path],
        }]

    def test_first_run_executes_second_reuses(self):
        out = verify_cache.run_checks(self.checks, self.cache_path)
        self.assertEqual((out["ran"], out["reused"]), (1, 0))
        self.assertTrue(out["all_pass"])
        out = verify_cache.run_checks(self.checks, self.cache_path)
        self.assertEqual((out["ran"], out["reused"]), (0, 1))
        self.assertTrue(out["all_pass"])

    def test_input_change_reruns(self):
        verify_cache.run_checks(self.checks, self.cache_path)
        with open(self.input_path, "w", encoding="utf-8") as f:
            f.write("version 2\n")
        out = verify_cache.run_checks(self.checks, self.cache_path)
        self.assertEqual((out["ran"], out["reused"]), (1, 0))

    def test_full_ignores_cache(self):
        verify_cache.run_checks(self.checks, self.cache_path)
        out = verify_cache.run_checks(self.checks, self.cache_path,
                                      full=True)
        self.assertEqual((out["ran"], out["reused"]), (1, 0))

    def test_failed_result_is_reused(self):
        # Documented behavior: failures are cached too. --full or an
        # input change is required to re-run a failed check.
        checks = [{
            "name": "always fails",
            "command": [sys.executable, "-c", "raise SystemExit(3)"],
            "inputs": [self.input_path],
        }]
        out = verify_cache.run_checks(checks, self.cache_path)
        self.assertEqual((out["ran"], out["reused"]), (1, 0))
        self.assertFalse(out["all_pass"])
        self.assertEqual(out["results"][0]["returncode"], 3)
        out = verify_cache.run_checks(checks, self.cache_path)
        self.assertEqual((out["ran"], out["reused"]), (0, 1))
        self.assertFalse(out["all_pass"])

    def test_missing_input_then_created_reruns(self):
        missing = os.path.join(self.dir, "later.txt")
        checks = [{
            "name": "missing input",
            "command": [sys.executable, "-c", "print('ok')"],
            "inputs": [missing],
        }]
        verify_cache.run_checks(checks, self.cache_path)
        out = verify_cache.run_checks(checks, self.cache_path)
        self.assertEqual((out["ran"], out["reused"]), (0, 1))
        with open(missing, "w", encoding="utf-8") as f:
            f.write("now it exists\n")
        out = verify_cache.run_checks(checks, self.cache_path)
        self.assertEqual((out["ran"], out["reused"]), (1, 0))

    def test_command_change_reruns(self):
        verify_cache.run_checks(self.checks, self.cache_path)
        changed = [dict(self.checks[0],
                        command=[sys.executable, "-c", "print('other')"])]
        out = verify_cache.run_checks(changed, self.cache_path)
        self.assertEqual((out["ran"], out["reused"]), (1, 0))

    def test_cache_file_written(self):
        verify_cache.run_checks(self.checks, self.cache_path)
        with open(self.cache_path, encoding="utf-8") as f:
            cache = json.load(f)
        self.assertEqual(len(cache), 1)


if __name__ == "__main__":
    unittest.main()
