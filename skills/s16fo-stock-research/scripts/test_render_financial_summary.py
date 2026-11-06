"""Offline behavioral checks. Run: python -m unittest discover -s scripts -p 'test_*.py'."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

MODULE_PATH = Path(__file__).with_name("render_financial_summary.py")
spec = importlib.util.spec_from_file_location("financial_summary", MODULE_PATH)
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
EXAMPLE = MODULE_PATH.parent.parent / "assets" / "example-financial-summary.json"


class FinancialSummaryTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def row(self, metric):
        return next(row for row in self.data["rows"] if row["metric"] == metric)

    def test_complete_fixture_with_negative_cash_zero_and_loss(self):
        record = renderer.prepare(self.data)
        self.assertEqual(len(record["rows"]), 18)
        self.assertEqual(len(record["periods"]), 6)
        self.assertEqual(record["rows"][6]["values"]["2024A"], 0)
        self.assertLess(record["rows"][7]["values"]["2025A"], 0)
        self.assertEqual(record["rows"][-1]["values"]["2025A"], "n.m.")
        self.assertEqual(record["rows"][5]["values"]["2026E"], "n.a.")
        self.assertEqual(renderer.format_value(-0.2, "USD"), "(0.20)")
        self.assertEqual(renderer.format_value(-0.095, "%"), "(9.5%)")
        self.assertEqual(renderer.format_value(0, "USDm"), "0")

    def test_wrong_units_and_wrong_arithmetic_rejected(self):
        self.row("Revenue")["unit"] = "USD"
        with self.assertRaisesRegex(ValueError, "unit must"):
            renderer.prepare(self.data)
        self.setUp()
        self.row("Net margin")["values"]["2024A"] = 0.5
        with self.assertRaisesRegex(ValueError, "does not match"):
            renderer.prepare(self.data)

    def test_unknown_source_and_nonfinite_value_rejected(self):
        self.row("Revenue")["provenance"]["2024A"]["source_id"] = "invented"
        with self.assertRaisesRegex(ValueError, "source_id"):
            renderer.prepare(self.data)
        self.setUp()
        self.row("Revenue")["values"]["2024A"] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite numbers"):
            renderer.prepare(self.data)

    def test_boolean_and_numeric_string_are_not_numbers(self):
        for value in (True, "1200"):
            with self.subTest(value=value):
                self.row("Revenue")["values"]["2024A"] = value
                with self.assertRaisesRegex(ValueError, "booleans and numeric strings"):
                    renderer.prepare(self.data)

    def test_expression_and_cycle_rejected(self):
        self.row("Net margin")["provenance"]["2024A"]["formula"]["op"] = "__import__('os').system('echo unsafe')"
        with self.assertRaisesRegex(ValueError, "Unsupported formula operation"):
            renderer.prepare(self.data)
        self.setUp()
        prov = self.row("Net margin")["provenance"]["2024A"]
        prov["formula"]["inputs"][0] = prov["id"]
        with self.assertRaisesRegex(ValueError, "Cyclic"):
            renderer.prepare(self.data)

    def test_calculated_ebitda_needs_semantic_bridge(self):
        self.data["observations"][0]["metric"] = "Revenue"
        with self.assertRaisesRegex(ValueError, "EBITDA needs"):
            renderer.prepare(self.data)

    def test_negative_earnings_cannot_produce_numeric_pe(self):
        pe = self.row("P/E")
        pe["values"]["2025A"] = -50
        pe["provenance"]["2025A"]["formula"]["op"] = "divide"
        with self.assertRaisesRegex(ValueError, "nonpositive denominator"):
            renderer.prepare(self.data)

    def test_missing_denominator_is_unavailable_and_never_zero_filled(self):
        self.row("EBITDA")["values"]["2024A"] = None
        self.row("Net debt / EBITDA")["values"]["2024A"] = None
        self.row("FCF / EBITDA")["values"]["2024A"] = None
        self.row("EV / EBITDA")["values"]["2024A"] = None
        record = renderer.prepare(self.data)
        row = next(r for r in record["rows"] if r["metric"] == "Net debt / EBITDA")
        self.assertEqual(row["values"]["2024A"], "n.a.")

    def test_empty_period_does_not_displace_earlier_supported_period(self):
        self.data["periods"].append({"key": "2022A", "label": "2022A", "kind": "actual", "year": 2022})
        for row in self.data["rows"]:
            row["values"]["2025A"] = None
        self.row("Revenue")["values"]["2022A"] = 900
        self.row("Revenue")["provenance"]["2022A"] = {"id": "display-revenue-2022", "kind": "sourced", "source_id": "example-disclosure"}
        # Strip calculated rows that depend on an intentionally removed source cell.
        self.data["rows"] = [self.row("Revenue"), self.row("Market capitalization")]
        record = renderer.prepare(self.data)
        self.assertEqual([p["key"] for p in record["periods"]][:3], ["2022A", "2023A", "2024A"])
        self.assertIn("2025A", record["omitted_periods"])
        self.assertEqual(len(record["rows"]), 2)

    def test_all_missing_rows_omitted_and_no_valuation_only_column(self):
        self.data["periods"].append({"key": "2028E", "label": "2028E", "kind": "estimate", "year": 2028})
        row = self.row("Market capitalization")
        row["values"]["2028E"] = 1400
        row["provenance"]["2028E"] = {"id": "cap-2028E", "kind": "sourced", "source_id": "example-consensus"}
        self.row("Diluted EPS")["values"] = {}
        record = renderer.prepare(self.data)
        self.assertIn("Diluted EPS", record["omitted_metrics"])
        self.assertIn("2028E", record["omitted_periods"])

    def test_no_private_or_credential_source_links(self):
        for url in ("http://127.0.0.1/a", "https://localhost/a", "https://example.com/a?api_key=secret", "https://user:pass@example.com/a"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                renderer.public_url(url)

    def test_actual_cli_png_dimensions_labels_and_audit(self):
        from PIL import Image
        with tempfile.TemporaryDirectory(prefix="stock-research-render-") as directory:
            output, audit = Path(directory) / "example.png", Path(directory) / "audit.json"
            result = subprocess.run([sys.executable, str(MODULE_PATH), str(EXAMPLE), str(output), "--record", str(audit)], capture_output=True, text=True, check=True)
            summary = json.loads(result.stdout)
            with Image.open(output) as image:
                self.assertEqual(image.size, (summary["width"], summary["height"]))
                self.assertEqual(image.width, 2800)
                self.assertGreater(image.height, 1800)
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.getpixel((0, 0)), (255, 255, 255, 255))
                labels = json.loads(image.info["Description"])
                self.assertEqual(len(labels["metrics"]), 18)
                self.assertIn("Calculated EBITDA", labels["metrics"])
                self.assertEqual(labels["periods"][-2:], ["2026E", "2027E"])
                colors = image.getcolors(maxcolors=image.width * image.height)
                rgb = {color[:3] for _, color in colors}
                self.assertIn((36, 95, 135), rgb)  # blue header
                self.assertIn((22, 115, 66), rgb)  # green sourced amounts
                self.assertIn((23, 33, 43), rgb)  # black calculated amounts
            record = json.loads(audit.read_text(encoding="utf-8"))
            self.assertEqual(len(record["sources"]), 2)
            self.assertIn("formula", record["observations"]["net-margin:2024A"]["provenance"])
            self.assertEqual(record["rows"][5]["values"]["2026E"], "n.a.")
            self.assertIn("EXAMPLE", record["title"])

    def test_cli_invalid_input_writes_no_image(self):
        with tempfile.TemporaryDirectory(prefix="stock-research-invalid-") as directory:
            source, output = Path(directory) / "invalid.json", Path(directory) / "invalid.png"
            self.row("Net margin")["values"]["2024A"] = 99
            source.write_text(json.dumps(self.data), encoding="utf-8")
            result = subprocess.run([sys.executable, str(MODULE_PATH), str(source), str(output)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("does not match", result.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
