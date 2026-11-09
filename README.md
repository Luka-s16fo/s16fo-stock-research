# S16FO Stock Research

Private skill and ChatGPT/Codex plugin for the S16FO v3.3 company-research approach. The plugin version is `1.0.0`.

The workflow covers R0 Lead, R1 Financials, R2 Business, R3 Market, R4 Numerical Review and R5 Investment Skeptic. Shared instructions and each role prompt are separate files. Reports contain sourced financial-summary images and a reproducible research record. An Excel model is not a deliverable.

Actual multi-agent tools can run distinct agents. A host with one assistant performs sequential role passes and discloses that limitation. Activity summaries show verified work, remaining tasks and actual attempts; they do not expose private chain-of-thought or invent independent reviewers.

## Use in ChatGPT desktop or Codex

Register this repository as a private marketplace and install its plugin with a current supported CLI:

```sh
codex plugin marketplace add AiR0z/s16fo-stock-research --ref main
codex plugin add s16fo-stock-research@s16fo-research
```

GitHub access to this private repository is required. Refresh the Plugins/Skills directory or start a new chat after installation. In ChatGPT, select the installed skill with `@`; in Codex, invoke `$s16fo-stock-research`. Merely cloning this repository does not install it in a ChatGPT web workspace.

Example request:

> Research the selected share class of a listed company as of the latest completed trading session. Use the S16FO workflow, show actual progress, and deliver the English/USD report, financial-summary image and research record.

Current research needs browsing or equivalent verified source access. Rendering needs Python and the libraries in the skill's `requirements.txt`. Agent execution and publication depend on tools actually available in the host.

## Use in a ChatGPT web workspace

For the **New plugin** file-upload dialog, build a single-plugin ZIP:

```sh
python scripts/build_chatgpt_archive.py dist/s16fo-stock-research-chatgpt.zip
```

Choose that ZIP, then **Add plugin**. It contains one top-level plugin folder, a generated `.codex-plugin/plugin.json` compatibility manifest, an icon, and the skill resources. The builder checks required listing fields (including `interface.capabilities`, `logo` and `composerIcon`), field types and length limits, the packaged square SVG, ZIP integrity, a single manifest, exact resource bytes, and links after extraction. It does not prove acceptance by the live ChatGPT importer; verify that the plugin appears after upload.

Do not upload a ZIP of this whole repository (which also contains marketplace and development files) or a standalone `s16fo-stock-research/SKILL.md` skill ZIP to this plugin dialog.

A workspace administrator can import `https://github.com/AiR0z/s16fo-stock-research` through **Admin → Plugins → Add → Import marketplace**. Use the repository root (empty Path) and `main`, then choose who may install the plugin. GitHub authorization must include this private repository. Do not publish to the public directory or broaden workspace access unless that is intended.

This is a private plugin-marketplace package, not an OpenAI API `/v1/skills` object and not a claim that a ZIP has been installed into a web account. See [OpenAI packaging](https://developers.openai.com/plugins/build/plugins) and [private GitHub import](https://learn.chatgpt.com/docs/enterprise/plugin-management) for supported surfaces and workspace controls.

## Edit prompts

Edit `skills/s16fo-stock-research/references/shared.md` or the selected `references/roles/R0.md`–`R5.md`. The full policy is in `references/research-contract.md`. Preserve the run's exact prompt snapshots, record changes in Git, and apply updated defaults to new runs. A requested role rerun keeps the prior shared and unrelated prompts unless the user includes them in the change.

This is a reusable instruction package. It does not supply a dashboard editor, execution scheduler or durable run database. The host records the actual activity and prompt snapshots according to its capabilities.

## Financial image

From `skills/s16fo-stock-research`:

```sh
python -m pip install -r requirements.txt
python scripts/render_financial_summary.py assets/example-financial-summary.json output/example.png --record output/example-record.json
```

The included data is visibly synthetic and has no real issuer. For an actual report, use accepted source observations and checked formulas. The renderer checks structure and arithmetic, not the truth of an external source. Inspect the image and keep real source links outside it. See `references/financial-input.md` for input conventions.

## Privacy and integrations

This repository contains prompts, rendering code and synthetic fixtures. Keep report outputs, portfolio data, credentials and private source documents outside Git. No publication destination, account identifier or API key is packaged. Brain is optional and is used only through an existing authorized connector when the user asks to read or save there; this package does not change the dashboard's Brain integration.

## Layout

```text
.agents/plugins/marketplace.json  Private marketplace entry
plugin.json                      Portable plugin manifest
skills/s16fo-stock-research/      Standalone skill and its resources
scripts/validate_package.py      Package validation and synthetic renderer smoke check
scripts/build_chatgpt_archive.py Single-plugin ZIP for the ChatGPT upload dialog
```

Run `python scripts/validate_package.py` from the repository root after editing. Reinstall or refresh the local plugin after changing installed files. For workspace GitHub imports, use the administrator's sync controls.
