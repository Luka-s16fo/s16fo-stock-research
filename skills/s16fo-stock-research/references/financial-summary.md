## Financial summary

Use **one grid on one full-width PNG** for all historical, TTM and forecast columns, including sparse estimates. In text-only chat, use one Markdown table with the same columns, row order, units and precision. Use the same unrounded values for the image, accessible text and research record. Put the issuer and cutoff in the caption. Mark provisional figures directly. Create a PDF only on an explicit request for PDF output.

### What readers see below the table

Give one short line of clickable source names, such as **FY2025 filing · Q3 results · MarketScreener**. Link only evidence actually used. For offline attachments without URLs, use short document names. Keep units, dates and precise labels such as **Adjusted EBITDA** in the table. Confine metric definitions, valuation conventions, formulas, reasons for missing cells, symbol glossaries and sourcing details to the separate research record.

**Revenue growth of 40% or more.** Check unrounded consolidated revenue YoY for each actual fiscal year, TTM and reported quarter shown. Compare like periods with a positive prior base. Exclude forecasts, segment growth and sequential changes. For each qualifying period, give one short sentence naming the main verified driver, such as higher shipments, pricing or acquired sales. Link the evidence in the sentence or the source line. Combine periods with a shared cause. If the driver is unconfirmed, say so briefly without guessing. In a full report, explain it once where the growth is discussed. Otherwise put it immediately after the source line, including for table-only requests.

### Columns and dates

Use the [rendered synthetic example](../assets/synthetic-financial-summary.png) to check the layout. Source every figure for the selected issuer and cutoff independently.

Start with **Metric** and **Unit**, then **FY-3A**, **FY-2A**, **FY-1A**, **TTM**, **FY+1E** and **FY+2E**. For each period, put the issuer’s period-end month and four-digit year on a second header line, for example `FY-1A` above `Mar 2026`. In plain text, the date can follow the tag in the same cell. Roll the dates with the issuer’s fiscal calendar and the cutoff. FY-1A is the latest fully reported fiscal year. FY+1E is the first fiscal year still under estimate. TTM ends on the most recent verified trailing-period date. Retain the preceding annual and TTM periods in the calculation record for growth.

### Annual forecast sources

1. Establish actuals and TTM from issuer filings. For FY+1E and the following fiscal year FY+2E, first check the issuer on **MarketScreener → Financials → Analysts' Forecasts → Annual**. Start with the projected income statement and check annual balance sheet and cash flow estimates where available. Use a dated export if supplied. Quarterly surprises, price targets and company guidance do not establish annual consensus.
2. Verify issuer, fiscal year-end, currency, units, consolidation scope and metric definitions. Use only forecasts available by the research cutoff. For a historical cutoff, require a contemporaneous snapshot. Reconcile adjusted and reported definitions before combining them. For example, check whether consensus EBITDA is comparable with the issuer's adjusted EBITDA. Calculate growth and multiples from the accepted inputs using this template.
3. If MarketScreener is inaccessible or lacks a comparable value, check another verifiable analyst consensus for the affected cells. Link the provider used and retain observation dates, basis, fallback coverage and gaps per figure in the research record. Use `n.a.` for unverified cells. Address material guidance differences in the expectations section of a full report. Never fill consensus gaps with management scenarios or render a second forecast table.
4. Keep even a revenue-only estimate year to the right of TTM. Omit a forecast year only when no underlying financial estimate is supported and record the reason internally. Repeating today's market cap alone does not support a forecast year. Preserve the correct fiscal tags and dates for remaining years.

### Rows in display order

| Metric | Unit | Meaning |
| --- | --- | --- |
| Revenue | USD m | Consolidated revenue. |
| YoY | % | Revenue growth against the comparable prior period. |
| Gross Profit | USD m | Revenue less cost of revenue on the disclosed basis. |
| Gross Margin | % | Gross profit divided by revenue. |
| EBITDA | USD m | Identify the reported basis or reconcile EBIT plus depreciation and amortization. |
| YoY | % | Growth in EBITDA on the same basis. |
| EBITDA Margin | % | EBITDA divided by revenue. |
| EBIT | USD m | Earnings before interest and taxes on a reconciled operating basis. |
| EBIT Margin | % | EBIT divided by revenue. |
| Net Income | USD m | Earnings attributable to common or parent shareholders. |
| Net Margin | % | The displayed net income divided by revenue. |
| Diluted EPS | USD/share | Show reported or explicitly labeled adjusted diluted EPS on a comparable basis. |
| EPS YoY | % | Growth in the displayed diluted EPS. |
| Net Debt | USD m | Defined debt and debt-like claims less eligible cash at the balance date. Use **Adjusted Net Debt** when the adjustments are documented. |
| Net Debt/EBITDA | x | Displayed net debt divided by matching EBITDA. |
| Capex | USD m | Cash capital expenditures expressed as a positive outlay or a verified zero. |
| Capex YoY | % | Growth in comparable cash capital expenditures. |
| Capex/Revenue | % | Displayed Capex divided by revenue. |
| FCF | USD m | Signed cash flow from operating activities (CFO) less the displayed cash Capex. |
| FCF/EBITDA | % | FCF divided by matching EBITDA. |
| Market Cap | USD m | Equity value at the applicable valuation date. |
| EV | USD m | Equity value plus reconciled net debt and other relevant claims. |
| EV/Revenue | x | EV divided by matching-period revenue. |
| EV/EBITDA | x | EV divided by matching EBITDA. |
| P/E | x | Equity value divided by common or parent-attributable earnings. |

For each actual, TTM or forecast period, calculate **FCF = CFO − CapEx** from same-period, same-currency inputs on the same consolidation basis. When cash purchases are shown as a negative investing flow, convert that outflow once to the positive amount used in the Capex row. Keep the sign of CFO. Exclude acquisitions and noncash asset additions. Keep CFO, treatment of intangibles, the Capex reconciliation and any vendor FCF differences in the research record. If either required input is unavailable, mark FCF unavailable for that period.

Growth uses the prior comparable fiscal year, or prior TTM for the TTM column. The first forecast compares with the last annual actual. Show a valid negative FCF/positive EBITDA or net cash/positive EBITDA in parentheses. Use `n.m.` for an economically undefined comparison with known inputs and `n.a.` for a missing input. Omit entirely unsupported rows or columns. Keep remaining rows in order. Label sector-specific substitutions directly in the metric column.

### Presentation

Use a dark navy header through TTM and a lighter blue header for estimates. Set header text in bold white. Left-align metric names in the body and center the unit and period values. Set principal rows in bold on pale gray bands, with dark text throughout. Keep Diluted EPS on white in regular type. Set growth, margin and multiple rows in italics on white. Use compact spacing without vertical gridlines or blank divider rows.

Format USD millions as whole numbers with thousands separators, EPS to two decimals, percentages to one decimal and multiples to one decimal followed by `x`. Put negative values in parentheses. Retain additional precision only where rounding obscures meaningful small values. Record provenance per cell and the scope of EPS, cash Capex and FCF in the research record.

Historical market cap and EV use the fiscal year-end share price, share count and capital structure. TTM and forecast market cap use the frozen current equity value. Forecast EV combines that equity value with the supported forecast capital structure. See [the research contract](research-contract.md) for valuation dates and coverage, and [the renderer input guide](financial-input.md) for the JSON schema.
