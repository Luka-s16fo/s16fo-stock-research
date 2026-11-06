## Financial summary contract

Present this summary as a high-quality image in the report, generated deterministically from accepted structured data. Keep formulas, source observations and provenance in the machine-checkable research record; do not author a spreadsheet. Put real clickable source links in a separate text note immediately below the image. Inspect rendered values against the record. For full image/period/calculation requirements, consult section 9 and the machine-checkable record contract in [research-contract.md](research-contract.md).

When local code execution is available, [financial-input.md](financial-input.md) documents the packaged deterministic renderer, schema and commands. Its arithmetic checks supplement source verification and independent review; they do not replace them.

Use the reference structure:

**Metric | Unit | 2023A | 2024A | 2025A | TTM Sep26 | 2026E | 2027E**

Roll these example years with the issuer's fiscal calendar and the research cutoff. `A` means fully reported actual; `E` means an estimate for a fiscal year not fully reported. The first forecast is the first fiscal year lacking a complete actual result. Prior TTM belongs in the calculation bridge for growth, not an extra default main-table column.

| Order | Metric | Unit |
|---:|---|---|
| 1 | Revenue | USDm |
| 2 | Revenue YoY | % |
| 3 | Calculated EBITDA | USDm |
| 4 | Net income | USDm |
| 5 | Net margin | % |
| 6 | Diluted EPS | USD |
| 7 | Net debt | USDm |
| 8 | Net debt / EBITDA | x |
| 9 | Capex: investing PP&E | USDm |
| 10 | Capex YoY | % |
| 11 | Capex / revenue | % |
| 12 | Free cash flow | USDm |
| 13 | FCF / EBITDA | % |
| 14 | Market capitalization | USDm |
| 15 | Enterprise value | USDm |
| 16 | EV / revenue | x |
| 17 | EV / EBITDA | x |
| 18 | P/E | x |

Use these rows when supported and economically appropriate. Preserve an accurate label when the source definition differs. "Calculated EBITDA" requires a reconciled EBIT-plus-depreciation/amortization bridge. Parent/common net income must match the earnings used in P/E. Reported diluted EPS cannot silently become adjusted forecast EPS. PP&E means property, plant and equipment; if cash spending includes intangibles or other assets, use an accurately broader capex label and a consistent FCF calculation.

**Periods and valuation.** Historical market capitalization uses historical fiscal-year-end prices and shares; historical EV uses the corresponding capital structure. TTM valuation uses frozen current equity value and the latest disclosed balance sheet. Forecast market capitalization remains current equity value. Forecast EV uses current equity value plus forecast net debt and other supported forecast claims. Label this convention: it is a modeled EV at today's equity price, not a future share-price forecast. Do not replace unknown forecast balances with current balances silently. Net debt is a dated snapshot, never a sum of quarterly balances.

**Ratios.** Use comparable fiscal periods and consistent definitions. Calculate TTM YoY against prior TTM, and forecast YoY against the previous full-year actual or estimate. P/E with nonpositive earnings and EV/EBITDA with nonpositive EBITDA are `n.m.`. Negative net debt with positive EBITDA and negative FCF with positive EBITDA remain valid negative ratios. If the inputs cannot be verified, the issue is unavailable data (`n.a.`), not economic non-meaningfulness.

**Presentation.** Match the reference's blue header and white bold labels, separate Metric/Unit columns, right-aligned numbers, bold principal rows, italic supporting growth/margin/multiple rows, light rules and parentheses for negatives. Directly sourced observations and unchanged values linked from accepted input records are green; calculated values are black. The color shows provenance, not whether a result is favorable. Use sensible whole-million financial totals, two-decimal EPS and one-decimal percentages/multiples. Markdown embeds the accepted image and keeps its source links in a separate real-text note. The research record preserves accessible data, structure and hierarchy. Do not append a meaningless Total row.
