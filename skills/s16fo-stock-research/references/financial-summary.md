## Financial summary

Use one compact table for the financial summary. Build the image, accessible text and research record from the same unrounded values. Place the issuer name and cutoff in the caption and the definition notes and clickable sources below the table. For a standalone request, return the table with those notes. A text-only chat can deliver it as a Markdown table with the same columns, row order, units and precision. Mark figures provisional when their evidence or calculation is incomplete.

### Columns and dates

Use the [rendered synthetic example](../assets/synthetic-financial-summary.png) to check the layout. Source every figure for the selected issuer and cutoff independently.

Start with **Metric** and **Unit**, then **FY-3A**, **FY-2A**, **FY-1A**, **TTM**, **FY+1E** and **FY+2E**. For each period, put the issuer’s period-end month and four-digit year on a second header line, for example `FY-1A` above `Mar 2026`. In plain text, the date can follow the tag in the same cell. Roll the dates with the issuer’s fiscal calendar and the cutoff. FY-1A is the latest fully reported fiscal year. FY+1E is the first fiscal year still under estimate. TTM ends on the most recent verified trailing-period date. Retain the preceding annual and TTM periods in the calculation record for growth.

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

For each actual, TTM or forecast period, calculate **FCF = CFO − CapEx** from same-period, same-currency inputs on the same consolidation basis. When cash purchases are shown as a negative investing flow, convert that outflow once to the positive amount used in the Capex row. Keep the sign of CFO. Exclude acquisitions and noncash asset additions. State whether cash purchases include intangibles. Keep CFO and the Capex reconciliation in the research record. A vendor’s adjusted FCF or FCFF belongs in a separately identified reconciliation. If either required input is unavailable, mark FCF unavailable for that period.

Growth uses the prior comparable fiscal year, or prior TTM for the TTM column. The first forecast compares with the last annual actual. Show a valid negative FCF/positive EBITDA or net cash/positive EBITDA in parentheses. Use `n.m.` for an economically undefined comparison with known inputs and `n.a.` for a missing input. Omit entirely unsupported rows or columns. Keep remaining rows in order. Explain material changes of basis or sector-specific substitutions below the table.

### Presentation

Use a dark navy header through TTM and a lighter blue header for estimates. Set header text in bold white. Left-align metric names in the body and center the unit and period values. Set principal rows in bold on pale gray bands, with dark text throughout. Keep Diluted EPS on white in regular type. Set growth, margin and multiple rows in italics on white. Use compact spacing without vertical gridlines or blank divider rows.

Format USD millions as whole numbers with thousands separators, EPS to two decimals, percentages to one decimal and multiples to one decimal followed by `x`. Put negative values in parentheses. Retain additional precision only where rounding obscures meaningful small values. Cite the scope of EPS, cash Capex and FCF in the real-text notes below the table. Record provenance per cell in the research record.

Historical market cap and EV use the fiscal year-end share price, share count and capital structure. TTM and forecast market cap use the frozen current equity value. Forecast EV combines that equity value with the supported forecast capital structure. See [the research contract](research-contract.md) for valuation dates and coverage, and [the renderer input guide](financial-input.md) for the JSON schema.
