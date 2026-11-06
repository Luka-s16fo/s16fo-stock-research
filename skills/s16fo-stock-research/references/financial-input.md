# Rendering a financial summary

Use the packaged renderer after accepting the financial observations and calculations. It reads local JSON and makes no network requests. It checks schema, units, source references and supported arithmetic; it does not establish that a cited document is genuine or that a number was extracted correctly. Those checks remain part of R1 and R4.

From this skill's directory:

```sh
python -m pip install -r requirements.txt
python scripts/render_financial_summary.py financial-input.json financial-summary.png --record financial-record.json
```

The input shape is demonstrated by [the synthetic example](../assets/example-financial-summary.json). It is an illustrative fixture, never evidence about a real issuer.

- `currency` is `USD`; `money_unit` is `USDm`. Convert inputs first and retain the FX policy, source and observation date in the research record.
- `periods` contains `{key, label, kind}`. Actual and estimate periods also need integer `year`; TTM needs an ISO `period_end`. Kinds are `actual`, `ttm` and `estimate`.
- Each row contains `metric`, optional precise `label`, `unit`, `values` by period key and `provenance` by period key. Use the canonical metric keys in the example. Amounts use `USDm`, EPS uses `USD`, multiples use `x`, and `%` uses fractions: `0.15` means `15.0%`.
- Numeric cells require provenance `{id, kind}`. Sourced cells need a `source_id` from `sources`; calculated cells need `formula: {op, inputs}`, where inputs are observation IDs. Additional source observations can be supplied in `observations` as shown by the example.
- `sources` contains `{id, label, url}`. Use public document URLs with no credentials. Keep the actual source observations and period/definition reconciliation in the full research record.
- `null` or `n.a.` means unavailable. `n.m.` means economically not meaningful, supported by the applicable ratio or calculation rule. Do not convert either into zero.

Allowed arithmetic operations are `sum`, `subtract`, `absolute`, `divide`, `positive_ratio`, `growth` and `multiply`. There is no expression evaluation. The `Calculated EBITDA` label requires a same-period EBIT-plus-D&A bridge. Missing source IDs, inconsistent calculations, unknown periods and incompatible units fail validation.

The renderer chooses the supported recent actual/TTM/estimate columns and retains omissions in the normalized record. It produces a PNG at 2800 pixels wide by default; `--width` accepts 1200–6000. Readable period labels and accounting definitions take priority over a rigid six-column grid.

Inspect the PNG against the normalized record, embed it in the report, then put descriptive clickable source links in real text below the image. Provide the full research record as a separate artifact. The financial record generated here supplements that larger record; it does not contain agent attempts or the complete investment report.
