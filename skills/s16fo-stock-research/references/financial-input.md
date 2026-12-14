# Rendering a financial summary

Use the packaged renderer after accepting the financial observations and calculations. It reads local JSON and makes no network requests. It checks schema, units, source references and supported arithmetic; it does not establish that a cited document is genuine or that a number was extracted correctly. Those checks remain part of R1 and R4.

Before rendering, follow the [annual forecast sourcing rules](financial-summary.md). Collect MarketScreener consensus or a verified fallback alongside issuer actuals and TTM. Supply **one JSON document** with all those periods in `periods` and their values in the same rows. Pass only the two target fiscal years as estimates. Keep a partially covered year, using `null` for unsupported cells. Render the complete grid in one call. Leave guidance scenarios outside the input.

Run these commands from the skill directory.

```sh
python -m pip install -r requirements.txt
python scripts/render_financial_summary.py financial-input.json financial-summary.png --record financial-record.json
```

The input shape is demonstrated by [the synthetic example](../assets/example-financial-summary.json). It is an illustrative fixture, never evidence about a real issuer.

- `currency` is `USD`; `money_unit` is `USDm`. Convert inputs first and retain the FX policy, source and observation date in the research record.
- `periods` contains `{key, label, kind}`. Kinds are `actual`, `ttm` and `estimate`. For annual actuals and estimates, provide integer `year` and the verified issuer fiscal `period_end` in ISO format (`YYYY-MM-DD`). Older annual inputs with only `year` show the year alone on the second header line. TTM requires an ISO `period_end`.
- Each row contains `metric`, optional precise `label`, `unit`, `values` by period key and `provenance` by period key. Use the canonical metric keys in the example. The renderer maps input keys such as `Free cash flow` to display labels such as `FCF`. Amounts use `USDm` (displayed as `USD m`), EPS uses `USD` (displayed as `USD/share`), multiples use `x`, and percentage values use fractions such as `0.15` for 15.0%.
- Numeric cells require provenance `{id, kind}`. Sourced cells need a `source_id` from `sources`; calculated cells need `formula: {op, inputs}`, where inputs are observation IDs. Additional source observations can be supplied in `observations` as shown by the example.
- For public sources, supply `{id, label, url}` in `sources` with a verified public URL free of credentials. For an inspected user attachment without a public URL, use `{"id":"fy25","label":"FY2025 results","kind":"attachment"}` and cite the short label. Keep the document reference, exact pages and source observations in the research record.
- `null` or `n.a.` means unavailable. `n.m.` means economically not meaningful, supported by the applicable ratio or calculation rule. Do not convert either into zero.

For each numeric `Free cash flow` cell, set `kind` to `calculated` and use `{"op":"subtract","inputs":["cfo_id","capex_id"]}` with actual observation IDs. The first ID identifies an observation with `metric: CFO`, the same `period` key and `unit: USDm`. Record CFO with its original sign. The second ID identifies the numeric cell in the `Capex` row for that very period. Convert a cash-purchase outflow reported as negative to its nonnegative spending amount before subtraction, and use that same amount in the displayed Capex row. Negative FCF is valid. If CFO or cash Capex lacks support, use `null` or `n.a.` for FCF. Keep CFO in the observation ledger so the table preserves its reference row order.

For the `FCF / EBITDA` row, use `positive_ratio` with the IDs of the displayed same-period FCF and EBITDA cells, in that order. `divide` is also accepted for positive EBITDA. Negative FCF divided by positive EBITDA is a valid negative percentage. Nonpositive EBITDA gives `n.m.` when both inputs are known. A missing input gives `n.a.`.

Allowed arithmetic operations are `sum`, `subtract`, `absolute`, `divide`, `positive_ratio`, `growth` and `multiply`. There is no expression evaluation. The `Calculated EBITDA` label requires a same-period EBIT-plus-D&A bridge. Missing source IDs, inconsistent calculations, unknown periods and incompatible units fail validation.

The renderer chooses the supported recent actual/TTM/estimate columns and retains omissions in the normalized record. It produces a PNG at 2800 pixels wide by default. The `--width` option accepts 1200–6000. Embed the single image at the full available content width, preserving its aspect ratio. Check every supported year appears and is legible at normal viewing size.

Inspect the PNG against the normalized record and embed it in the report with a single short line of clickable links. Keep `notes`, definitions and formulas in the separate research record.

The normalized record's `revenue_growth_review_periods` lists displayed actual FY and TTM keys where the supplied `Revenue YoY` is at least 40% before display rounding. Check the [revenue growth rule](financial-summary.md) for those periods and for any reported quarters discussed elsewhere. Verify the business cause against evidence before writing the sentence. When the renderer is unavailable, perform the same check manually.
