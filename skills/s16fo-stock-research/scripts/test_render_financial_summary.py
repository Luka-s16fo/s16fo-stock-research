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
        self.assertEqual([r["metric"] for r in record["rows"]], [
            "Revenue", "Revenue YoY", "Gross profit", "Gross margin", "EBITDA", "EBITDA YoY",
            "EBITDA margin", "EBIT", "EBIT margin", "Net income", "Net margin", "Diluted EPS",
            "EPS YoY", "Net debt", "Net debt / EBITDA", "Capex", "Capex YoY", "Capex / revenue",
            "Free cash flow", "FCF / EBITDA", "Market capitalization", "Enterprise value",
            "EV / revenue", "EV / EBITDA", "P/E",
        ])
        values = {r["metric"]: r["values"] for r in record["rows"]}
        self.assertEqual(len(record["periods"]), 6)
        self.assertEqual(values["Net debt"]["2024A"], 0)
        self.assertLess(values["Net debt / EBITDA"]["2025A"], 0)
        self.assertEqual(values["P/E"]["2025A"], "n.m.")
        self.assertEqual(values["Diluted EPS"]["2026E"], "n.a.")
        self.assertEqual(renderer.format_value(-0.2, "USD"), "(0.20)")
        self.assertEqual(renderer.format_value(-0.095, "%"), "(9.5%)")
        self.assertEqual(renderer.format_value(0, "USDm"), "0")

    def test_revenue_growth_review_uses_unrounded_actuals_and_ttm(self):
        sales, growth = self.row("Revenue"), self.row("Revenue YoY")
        self.data["rows"] = [sales, growth]
        sales["values"].update({"2024A": 1400, "2025A": 1959.44, "TTM": 1950, "2026E": 3000})
        growth["values"].update({
            "2024A": 1400 / 1000 - 1, "2025A": 1959.44 / 1400 - 1, "TTM": 1950 / 1300 - 1,
            "2026E": 3000 / 1959.44 - 1, "2027E": 1600 / 3000 - 1,
        })
        self.assertEqual(renderer.format_value(growth["values"]["2025A"], "%"), "40.0%")
        record = renderer.prepare(self.data)
        self.assertEqual(record["revenue_growth_review_periods"], ["2024A", "TTM"])

    def test_revenue_growth_review_excludes_omitted_and_unusable_periods(self):
        self.data["periods"].append({"key": "2022A", "label": "2022A", "kind": "actual", "year": 2022})
        growth = self.row("Revenue YoY")
        growth["values"] = {"2022A": 0.8, "2023A": None, "2024A": "n.m.", "2025A": -0.75}
        growth["provenance"] = {
            key: {"id": "growth-" + key, "kind": "sourced", "source_id": "example-disclosure"}
            for key in ("2022A", "2024A", "2025A")
        }
        growth["provenance"]["2024A"]["reason"] = "Zero base"
        record = renderer.prepare(self.data)
        self.assertIn("2022A", record["omitted_periods"])
        self.assertEqual(record["revenue_growth_review_periods"], [])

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
        self.row("EBITDA")["label"] = "Calculated EBITDA"
        da = next(observation for observation in self.data["observations"] if observation["metric"] == "D&A")
        da["metric"] = "Revenue"
        with self.assertRaisesRegex(ValueError, "EBITDA needs"):
            renderer.prepare(self.data)

    def cash_flow_document(self):
        return {
            "title": "Cash flow check", "currency": "USD", "money_unit": "USDm",
            "periods": [{"key": "FY", "label": "2025A", "kind": "actual", "year": 2025}],
            "sources": [{"id": "filing", "label": "Synthetic filing", "url": "https://example.com/filing"}],
            "observations": [
                {"id": "cash", "metric": "CFO", "period": "FY", "unit": "USDm", "value": 8, "source_id": "filing"},
            ],
            "rows": [
                {"metric": "Capex", "unit": "USDm", "values": {"FY": 12},
                 "provenance": {"FY": {"id": "spend", "kind": "sourced", "source_id": "filing"}}},
                {"metric": "Free cash flow", "unit": "USDm", "values": {"FY": -4},
                 "provenance": {"FY": {"id": "free", "kind": "calculated",
                                       "formula": {"op": "subtract", "inputs": ["cash", "spend"]}}}},
            ],
        }

    def test_fcf_uses_same_period_cfo_and_positive_displayed_capex(self):
        for spend, expected in ((12, -4), (8, 0), (0, 8)):
            with self.subTest(spend=spend):
                document = self.cash_flow_document()
                document["rows"][0]["values"]["FY"] = spend
                document["rows"][1]["values"]["FY"] = expected
                record = renderer.prepare(document)
                self.assertEqual(record["observations"]["free"]["value"], expected)
                self.assertEqual(record["displayed_source_ids"], ["filing"])

    def test_fcf_rejects_alternate_definitions_and_mismatched_inputs(self):
        for change, message in (("sourced", "CFO minus Capex"), ("add", "CFO minus Capex"),
                                ("wrong CFO metric", "same-period CFO"), ("wrong CFO period", "same-period CFO"),
                                ("alternate Capex", "Capex cell displayed"), ("signed outflow", "nonnegative")):
            with self.subTest(change=change):
                document = self.cash_flow_document()
                capex, fcf = document["rows"]
                cfo = document["observations"][0]
                formula = fcf["provenance"]["FY"]["formula"]
                if change == "sourced":
                    fcf["provenance"]["FY"] = {"id": "free", "kind": "sourced", "source_id": "filing"}
                elif change == "add":
                    formula["op"] = "sum"
                    fcf["values"]["FY"] = 20
                elif change == "wrong CFO metric":
                    cfo["metric"] = "Adjusted EBITDA"
                elif change == "wrong CFO period":
                    cfo["period"] = "prior FY"
                elif change == "alternate Capex":
                    document["observations"].append(dict(cfo, id="other", metric="Capex", value=12))
                    formula["inputs"][1] = "other"
                else:
                    capex["values"]["FY"] = -12
                    fcf["values"]["FY"] = 20
                with self.assertRaisesRegex(ValueError, message):
                    renderer.prepare(document)

    def test_calculated_cfo_and_source_signed_capex_preserve_the_bridge(self):
        document = self.cash_flow_document()
        cfo = document["observations"][0]
        document["observations"].extend([
            dict(cfo, id="ytd", value=5), dict(cfo, id="remainder", value=3),
            dict(cfo, id="outflow", metric="PP&E cash outflow", value=-12),
        ])
        del cfo["source_id"]
        cfo["formula"] = {"op": "sum", "inputs": ["ytd", "remainder"]}
        document["rows"][0]["provenance"]["FY"] = {
            "id": "spend", "kind": "calculated", "formula": {"op": "absolute", "inputs": ["outflow"]},
        }
        record = renderer.prepare(document)
        self.assertEqual(record["observations"]["cash"]["provenance"]["kind"], "calculated")
        self.assertEqual(record["observations"]["free"]["value"], -4)

    def test_missing_fcf_inputs_preserve_missing_value(self):
        document = self.cash_flow_document()
        document["observations"] = []
        document["rows"][1]["values"]["FY"] = None
        document["rows"][1]["provenance"] = {}
        record = renderer.prepare(document)
        self.assertIn("Free cash flow", record["omitted_metrics"])
        self.assertNotIn("free", record["observations"])

    def test_fcf_conversion_uses_the_displayed_cells(self):
        document = self.cash_flow_document()
        ebitda = {"metric": "EBITDA", "unit": "USDm", "values": {"FY": 10},
                  "provenance": {"FY": {"id": "earnings", "kind": "sourced", "source_id": "filing"}}}
        conversion = {"metric": "FCF / EBITDA", "unit": "%", "values": {"FY": -0.4},
                      "provenance": {"FY": {"id": "ratio", "kind": "calculated",
                                            "formula": {"op": "positive_ratio", "inputs": ["free", "earnings"]}}}}
        document["rows"].extend([ebitda, conversion])
        for denominator, expected in ((10, -0.4), (0, "n.m."), (-10, "n.m.")):
            with self.subTest(denominator=denominator):
                ebitda["values"]["FY"] = denominator
                conversion["values"]["FY"] = expected
                self.assertEqual(renderer.prepare(document)["observations"]["ratio"]["value"], expected)

        ebitda["values"]["FY"] = 10
        conversion["values"]["FY"] = -0.4
        document["observations"].append(dict(document["observations"][0], metric="Vendor FCF", id="vendor", value=-4))
        conversion["provenance"]["FY"]["formula"]["inputs"][0] = "vendor"
        with self.assertRaisesRegex(ValueError, "displayed same-period FCF"):
            renderer.prepare(document)
        conversion["provenance"]["FY"] = {"id": "ratio", "kind": "sourced", "source_id": "filing"}
        with self.assertRaisesRegex(ValueError, "displayed same-period FCF"):
            renderer.prepare(document)

    def test_negative_earnings_cannot_produce_numeric_pe(self):
        pe = self.row("P/E")
        pe["values"]["2025A"] = -50
        pe["provenance"]["2025A"]["formula"]["op"] = "divide"
        with self.assertRaisesRegex(ValueError, "nonpositive denominator"):
            renderer.prepare(self.data)

    def test_missing_denominator_is_unavailable_and_never_zero_filled(self):
        self.data["rows"] = [self.row(metric) for metric in ("EBIT", "EBITDA", "Net debt", "Net debt / EBITDA")]
        self.row("EBITDA")["values"]["2024A"] = None
        self.row("Net debt / EBITDA")["values"]["2024A"] = None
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
        self.row("EPS YoY")["values"] = {}
        record = renderer.prepare(self.data)
        self.assertIn("Diluted EPS", record["omitted_metrics"])
        self.assertIn("2028E", record["omitted_periods"])

    def test_source_without_url_requires_explicit_attachment(self):
        source = self.data["sources"][0]
        del source["url"]
        with self.assertRaises(ValueError):
            renderer.prepare(self.data)
        source["kind"] = "attachment"
        record = renderer.prepare(self.data)
        self.assertIn(source, record["sources"])
        self.assertIn(source["id"], record["displayed_source_ids"])
        source["url"] = "file:///private/report.pdf"
        with self.assertRaises(ValueError):
            renderer.prepare(self.data)

    def test_no_private_or_credential_source_links(self):
        for url in ("http://127.0.0.1/a", "https://localhost/a", "https://example.com/a?api_key=secret", "https://user:pass@example.com/a"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                renderer.public_url(url)

    def test_sparse_forecasts_share_one_png_with_actuals_and_ttm(self):
        from PIL import Image

        # Only revenue and its growth are supported for the next two fiscal years.
        forecasts = ("2026E", "2027E")
        for row in self.data["rows"]:
            if row["metric"] in {"Revenue", "Revenue YoY"}:
                continue
            for key in forecasts:
                row["values"][key] = None
                row["provenance"].pop(key, None)
        self.data["observations"] = [
            item for item in self.data["observations"] if item["period"] not in forecasts
        ]
        record = renderer.prepare(self.data)
        values = {row["metric"]: row["values"] for row in record["rows"]}
        for key in forecasts:
            self.assertEqual(values["Revenue"][key], self.row("Revenue")["values"][key])
            self.assertEqual(values["Free cash flow"][key], "n.a.")
        self.assertEqual(values["Free cash flow"]["TTM"], 150)

        with tempfile.TemporaryDirectory(prefix="sparse-forecast-") as directory:
            output = Path(directory) / "summary.png"
            renderer.render(record, output, width=1200)
            self.assertEqual(list(Path(directory).glob("*.png")), [output])
            with Image.open(output) as image:
                labels = json.loads(image.info["Description"])
                self.assertEqual(labels["periods"], [p["label"] for p in self.data["periods"]])
                self.assertEqual(len(labels["display_metrics"]), 25)
                self.assertIn("FCF", labels["display_metrics"])

    def test_actual_cli_png_dimensions_labels_and_audit(self):
        from PIL import Image
        with tempfile.TemporaryDirectory(prefix="stock-research-render-") as directory:
            output, audit = Path(directory) / "example.png", Path(directory) / "audit.json"
            result = subprocess.run([sys.executable, str(MODULE_PATH), str(EXAMPLE), str(output), "--record", str(audit)], capture_output=True, text=True, check=True)
            summary = json.loads(result.stdout)
            self.assertNotIn("notes", summary)
            with Image.open(output) as image:
                self.assertEqual(image.size, (summary["width"], summary["height"]))
                self.assertEqual(image.width, 2800)
                self.assertGreater(image.height, 1800)
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.getpixel((0, 0)), (255, 255, 255, 255))
                labels = json.loads(image.info["Description"])
                self.assertNotIn("notes", labels)
                self.assertEqual(len(labels["metrics"]), 25)
                self.assertIn("Gross Profit", labels["display_metrics"])
                self.assertIn("FCF", labels["display_metrics"])
                self.assertEqual(labels["periods"][-2:], ["2026E", "2027E"])
                self.assertEqual(labels["display_periods"], [
                    "FY-3A\nDec 2023", "FY-2A\nDec 2024", "FY-1A\nDec 2025",
                    "TTM\nSep 2026", "FY+1E\nDec 2026", "FY+2E\nDec 2027",
                ])
                colors = image.getcolors(maxcolors=image.width * image.height)
                rgb = {color[:3] for _, color in colors}
                self.assertIn((24, 52, 77), rgb)   # historical and trailing periods
                self.assertIn((71, 109, 139), rgb) # estimates
                self.assertIn((240, 243, 245), rgb) # principal row bands
            record = json.loads(audit.read_text(encoding="utf-8"))
            self.assertEqual(record["notes"], self.data["notes"])
            self.assertEqual(len(record["sources"]), 2)
            self.assertIn("formula", record["observations"]["net-margin:2024A"]["provenance"])
            eps = next(row for row in record["rows"] if row["metric"] == "Diluted EPS")
            self.assertEqual(eps["values"]["2026E"], "n.a.")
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
