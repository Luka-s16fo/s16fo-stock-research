# S16FO Stock Research

Research a listed company with six editable role prompts covering financials, the business, the market, numerical review, an investment challenge and a lead analyst's synthesis. The S16FO v3.3 workflow produces an English-language report with USD financials, links to filings, a financial-summary image and a record of the inputs and calculations.

Reports appear in chat by default. Request a PDF explicitly if you want one. Every full report opens with a selectable seven-column company table. The text legend directly beneath it explains the upside bands, investment tenor and risk levels. The stock chart follows this opening. [Example table and legend](skills/s16fo-stock-research/references/quick-table.md#example-opening)

Reports and progress updates show times in **CET (UTC+01:00 year-round)**. Exchange session dates and fiscal period ends retain their original dates.

## Start in a chat

1. Download the [single-file research guide](https://github.com/Luka-s16fo/s16fo-stock-research/releases/latest/download/s16fo-stock-research.md). It includes the research contract, financial definitions and all six role prompts.
2. Attach it to a chat and send the request below. You can use the guide in ChatGPT, Claude, Gemini and other assistants, including Copilot, Perplexity, Grok or DeepSeek, when the chat accepts a document of this size. If the uploader requires `.txt`, rename the file. In a chat without uploads, paste the sections needed for the task within its context limit.

> Use the attached S16FO Stock Research guide to research Microsoft (NASDAQ: MSFT, common stock) as of the latest completed trading session. Link to the filings behind the figures and flag any missing evidence.

Enable web search for current filings and prices, or attach dated source documents yourself. A single assistant can perform the six roles in sequence and label its reviews as self-checks. If it cannot draw the financial-summary image, it can return a provisional table with sources. The [complete skill ZIP](https://github.com/Luka-s16fo/s16fo-stock-research/releases/latest/download/s16fo-stock-research-skill.zip) includes the Python renderer.

## Install once for repeated use

| App | How to use the skill |
| --- | --- |
| ChatGPT | If your workspace has Skills, open **Plugins → Skills → Add → Upload from your computer** and select the skill ZIP. For a **New plugin** dialog, select the separate [ChatGPT plugin ZIP](https://github.com/Luka-s16fo/s16fo-stock-research/releases/latest/download/s16fo-stock-research-chatgpt.zip). [ChatGPT help](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) |
| Claude | Enable code execution, open **Customize → Skills → + → Create skill → Upload a skill** and select the skill ZIP. Enable the skill in the list. [Claude help](https://support.claude.com/en/articles/12512180-use-skills-in-claude) |
| Gemini | Extract the skill ZIP. Open **Customize → Skills → Create → Upload**, select the inner `s16fo-stock-research` folder containing `SKILL.md` and save it. [Gemini help](https://support.google.com/gemini/answer/17094296) |
| Claude Code | Extract the skill folder into `~/.claude/skills/`, then invoke `/s16fo-stock-research`. [Claude Code docs](https://code.claude.com/docs/en/skills) |
| Codex | Extract the skill folder into `~/.agents/skills/`, then invoke `$s16fo-stock-research`. The marketplace commands below also install it. [Codex docs](https://learn.chatgpt.com/docs/build-skills) |
| Gemini CLI | Run `gemini skills install https://github.com/Luka-s16fo/s16fo-stock-research.git --path skills/s16fo-stock-research`. [Gemini CLI docs](https://geminicli.com/docs/cli/skills/) |

To install the Codex plugin from GitHub:

```sh
codex plugin marketplace add Luka-s16fo/s16fo-stock-research --ref main
codex plugin add s16fo-stock-research@s16fo-research
```

For a ChatGPT workspace marketplace import, use this repository's URL, branch `main` and the repository root. An administrator controls availability in that workspace. [Workspace plugin management](https://learn.chatgpt.com/docs/enterprise/plugin-management)

## Edit the method

Edit the [shared instructions](skills/s16fo-stock-research/references/shared.md), an individual [role prompt](skills/s16fo-stock-research/references/roles), or the [research contract](skills/s16fo-stock-research/references/research-contract.md). The [skill entry point](skills/s16fo-stock-research/SKILL.md) explains how a full run or a targeted update uses these files. Apply new defaults to subsequent runs and preserve the prompts used in earlier reports.

## Render the financial summary

The Financial summary shows three reported fiscal years, TTM and two forecast years side by side in **one full-width PNG**. Text-only chats use one Markdown table. The analyst checks issuer filings for actuals and TTM and uses **MarketScreener annual analyst consensus** first for FY+1E and FY+2E. If coverage is incomplete, the analyst identifies any other comparable consensus used and marks remaining gaps `n.a.`. Even a revenue-only forecast stays in the same table.

One short line of links follows the table. The separate research record holds definitions, formulas and source details. When actual consolidated revenue grows **40% or more year over year**, the report briefly explains the main driver or flags an unknown cause. The check uses unrounded growth and excludes forecasts.

**FCF = CFO − CapEx** in every period. CapEx is cash spent and appears as a positive amount. The example below uses synthetic December-year-end financials. Adjusted net debt includes leases and deducts unrestricted cash.

![Financial summary for an illustrative issuer, with three actual years, TTM and two estimate years](skills/s16fo-stock-research/assets/synthetic-financial-summary.png)

From `skills/s16fo-stock-research/`, try the bundled synthetic example:

```sh
python -m pip install -r requirements.txt
python scripts/render_financial_summary.py assets/example-financial-summary.json output/example.png --record output/example-record.json
```

For an actual report, supply checked inputs and real source links. The renderer verifies the data structure and supported arithmetic. The analyst verifies the figures against the filings and places clickable source notes below the image. [Input format](skills/s16fo-stock-research/references/financial-input.md)

## Build the downloads

From the repository root with Python 3.12:

```sh
python -m pip install -r skills/s16fo-stock-research/requirements.txt
python scripts/validate_package.py
python scripts/build_portable.py dist
python scripts/build_chatgpt_archive.py dist/s16fo-stock-research-chatgpt.zip
```

After an intentional source change, review the diff and run `python scripts/validate_package.py --write-manifest` to update the package hashes before verifying the build. Keep portfolio data, credentials and private reports outside the package.
