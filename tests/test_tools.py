"""用临时文件和真实命令行验证两个离线工具的输入、输出及退出码。"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDLES = ROOT / "skills/market-data-quality/scripts/audit_candles.py"
EVIDENCE = ROOT / "skills/repo-overview/scripts/check_evidence.py"
HEADER = "open_time,open,high,low,close,volume\n"
FIRST = "2026-01-01T00:00:00Z,1,3,1,2,7\n"


def run_tool(script, *args):
    return subprocess.run(
        [sys.executable, str(script), *map(str, args)],
        capture_output=True, encoding="utf-8", timeout=10,
    )


class CandleTests(unittest.TestCase):
    def audit(self, body, interval=60):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.csv"
            path.write_text(HEADER + body, encoding="utf-8")
            return run_tool(CANDLES, path, "--interval", interval)

    def test_valid_zero_volume_and_contiguous(self):
        result = self.audit(FIRST + "2026-01-01T00:01:00Z,2,2,2,2,0\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "issues=0")

    def test_public_fixture(self):
        result = run_tool(CANDLES, ROOT / "examples/candles.csv", "--interval", 60)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "record=3 time=2026-01-01T00:00:00Z issue=duplicate",
            "record=4 time=2026-01-01T00:00:00Z issue=conflict",
            "record=5 time=2026-01-01T00:02:00Z issue=ohlc",
            "record=5 time=2026-01-01T00:02:00Z issue=gap missing=1",
            "record=6 time=2026-01-01T00:03:00Z issue=negative_volume",
            "issues=5",
        ])

    def test_decimal_precision_and_first_version(self):
        rows = FIRST + FIRST.replace(",7\n", ",7.000000000000000001\n") + FIRST
        result = self.audit(rows)
        self.assertEqual(result.returncode, 1)
        self.assertIn("issue=conflict", result.stdout)
        self.assertIn("issue=duplicate", result.stdout)

    def test_incomplete_input(self):
        for body, interval in [
            ("", 60), (FIRST, 0), (FIRST.replace("00Z", "01Z"), 60),
            (FIRST.replace(",7", ",NaN"), 60), (FIRST.replace(",7", ""), 60),
            (FIRST.replace("00:00:00", "00:01:00") + FIRST, 60),
            (FIRST.replace("Z", "+08:00"), 60),
        ]:
            with self.subTest(body=body, interval=interval):
                result = self.audit(body, interval)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertNotIn("issues=", result.stdout)
                self.assertNotIn("Traceback", result.stderr)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "repo"
        self.doc = self.root / "docs/SERVICE_OVERVIEW.md"
        self.doc.parent.mkdir(parents=True)
        (self.root / "a b.go").write_text("one\ntwo\n", encoding="utf-8")

    def check(self, content):
        self.doc.write_text(content, encoding="utf-8")
        return run_tool(EVIDENCE, "--root", self.root)

    def test_only_live_links_are_checked(self):
        result = self.check(
            "[src](../a%20b.go#L1-L2)\n"
            "~~~\n[example](missing#L1)\n~~~\n"
            "`[inline](missing#L1)`\n"
            "[external](https://example.org/file#L1)\n"
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_or_missing_evidence(self):
        (self.root / ".env").write_text("sample\n")
        (self.root.parent / "elsewhere").write_text("outside\n")
        (self.root / "shortcut").symlink_to(self.root.parent / "elsewhere")
        for link in [
            "../a%20b.go#L3", "../a%20b.go#L2-L1", "../missing#L1",
            "../.env#L1", "../../elsewhere#L1", "../shortcut#L1",
            "SERVICE_OVERVIEW.md#L1", "#heading",
        ]:
            with self.subTest(link=link):
                result = self.check(f"[source]({link})")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertNotIn("Traceback", result.stderr)
