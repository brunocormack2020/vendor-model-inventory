# Vendor Model Inventory

A standalone, source-backed register of model identifiers, model families and lifecycle events for OpenAI, Anthropic (Claude) and Google. This is a **v0.1 starter implementation**, not an assertion of exhaustive historical coverage.

## Scope and data semantics

- One row per vendor and exact model identifier. Retired models are retained. Catalog IDs and API IDs are never automatically collapsed into one record; suffix-based identifier classification is best effort. `unclassified` means the identifier's alias/snapshot relationship has not been verified.
- Provider-direct catalogs/APIs and public documentation are the primary scope. Google Vertex AI, Bedrock and Azure/Foundry deployment-specific lifecycles, internal checkpoints, customer fine-tunes, undisclosed models and every downloadable Gemma variant are **not** exhaustively covered. Open-weight models are included when the monitored sources list them. Model APIs reflect account access; a model missing from an API response is not necessarily retired.
- `release_date` is an explicitly documented release date, not the date encoded in an ID. OpenAI `created` is stored separately as `api_created_date` because creation and release are different. Anthropic documents `created_at` as release time; the epoch placeholder is ignored. Google lifecycle tables supply release dates. `release_type` and family/version parsing are best-effort; ambiguous values remain unknown. 
- `deprecation_date` is the date of the notice. `earliest_retirement_date` is a lower bound, not a scheduled or completed retirement. `retirement_date` is the vendor-reported shutdown/scheduled date; `lifecycle_status` distinguishes a completed retirement from one that is planned. A past scheduled date alone does not prove retirement. Month-only dates remain `YYYY-MM` with precision `month`.
- Google automatic routing is recorded separately from shutdown. Unknown date values are blank/null and must not be extrapolated. No model is deleted because a source is temporarily unavailable.
- `source_urls` and field-level `evidence` show official documentation provenance. For optional API calls, the evidence URL links to the API documentation, not a public copy of the account's API response. Source health and changes are recorded. Classification from ID strings is derived, not verified vendor metadata.

## Getting started (Windows PowerShell)

Extract this project to its own folder, open PowerShell in that folder, and run:

```powershell
python --version                         # Python 3.11 or newer
python -m unittest discover -s tests -v
python inventory.py status
python inventory.py refresh --docs-only  # public sources, no API keys required
python inventory.py status
```

To enrich using the vendor APIs, configure keys in your shell (do not commit them or paste them into source files), then run `python inventory.py refresh`. Use environment variables `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, and `GEMINI_API_KEY`. Missing credentials skip the corresponding API rather than failing public collection. Create dedicated least-privilege keys where possible; do not enable account-specific API enrichment in a public repo without reviewing the exported IDs. No inference/model generation requests are made.

To limit a refresh to specific vendors:

```powershell
python inventory.py refresh --vendors Anthropic Google --docs-only
```

To produce an Excel workbook locally, install the optional dependencies into a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-excel.txt
.\.venv\Scripts\python.exe inventory.py excel
```

The CSV is immediately usable in Excel without installing dependencies. The optional XLSX export writes a filterable All Models sheet. JSON and CSV are canonical tracked outputs; XLSX is generated on demand to avoid daily binary churn.

## Vendor Markdown reports

Every refresh regenerates the following reports. Each is a vendor-filtered equivalent of the All Models Excel sheet: the exact same columns (in the same order), full source URLs and field-level evidence, and every model identifier for that vendor in the master JSON. No model families or lifecycle statuses are excluded.

- [OpenAI](reports/openai.md)
- [Anthropic (Claude)](reports/anthropic.md)
- [Google](reports/google.md)

To regenerate all three from the existing JSON inventory without querying vendors or requiring API keys:

```powershell
.\.venv\Scripts\python.exe inventory.py markdown
```

The reports are deterministic derived outputs, committed by the daily workflow along with JSON and CSV. Missing values are blank, as in Excel, and earliest retirement dates are not treated as confirmed shutdowns. Markdown escapes special characters without dropping their values. All formats use the shared `inventory_schema.py` field order and value serialization. A local refresh does not automatically update GitHub; run the Actions workflow to refresh the repository independently, or publish reviewed local inventory changes.

## Create the GitHub repository

Use a new private repository in your account. If using GitHub CLI, after authenticating (`gh auth login`) run these commands in the extracted project root:

```powershell
git init -b main
git add .
git commit -m "Initial Vendor Model Inventory"
gh repo create vendor-model-inventory --private --source=. --remote=origin --push
```

If you prefer the browser, create an empty repository called `vendor-model-inventory` at https://github.com/new (do not initialize a README), then `git init -b main`, `git add .`, `git commit -m "Initial Vendor Model Inventory"`, `git remote add origin <your-repository-url>`, and `git push -u origin main`.

Open **Settings → Secrets and variables → Actions** to add any optional vendor API keys as repository secrets, never as plain variables or files. Make sure Actions is enabled and the workflow has permission to write contents. Branch protection or organization policy may require replacing direct pushes with an approved PR process.

Open **Actions → Refresh vendor model inventory → Run workflow** and inspect the first run. The checked-in workflow schedules the refresh at **07:07 America/Toronto** daily (timezone-aware; minute 07 avoids the top-of-hour rush), with a manual trigger. Scheduled runs may be delayed by GitHub. The workflow tests the collectors, refreshes the inventory, commits changed data, and reports a failed run if a configured source failed. GitHub must actually receive the workflow on the default branch before scheduling starts.

## Outputs

| Path | Content |
|---|---|
| `data/models.json` | Canonical record list including field provenance |
| `data/models.csv` | Excel-compatible flat inventory |
| `reports/{openai,anthropic,google}.md` | Vendor-specific Markdown inventories |
| `data/changes.json` | Append-only field changes and release-note change signals |
| `data/source_health.json` | Latest source outcomes, record counts, and release-note fingerprints |
| `data/reviewed_evidence.json` | Reviewed official release dates and immutable identity metadata |
| `inventory.py` | Collectors, merge, export, CLI |
| `.github/workflows/refresh.yml` | Daily GitHub Actions workflow |
| `tests/test_inventory.py` | Offline fixture-based tests |

The repository inventory was synchronized from the user's documentation-only CSV export (329 model identifiers: OpenAI 202, Anthropic 38, Google 89). The three Markdown files preserve every CSV row and all 23 fields. This is an inventory snapshot, not a claim of exhaustive vendor coverage. Empty CSV fields remain undocumented; the CSV does not contain source-health or change-history files, so these are retained independently. Subsequent refreshes use the synchronized master JSON.

## Source strategy

- OpenAI: model catalog Markdown and deprecation tables; optional list API (`created`, `shutdown_date`). Changelog is monitored for review, not blindly treated as a release event for every model mention.
- Anthropic: lifecycle status and historical tables; optional current Models API with `active`, `deprecated`, and `retired` filters, release/deprecation/retirement metadata and pagination. Release notes are monitored for changes.
- Google: catalog model codes, lifecycle tables (including preview and historical shutdowns), and optional paginated Models API; changelog is monitored for changes. Google's published earliest shutdown dates are not assumed to be confirmed retirement dates.

The three release-note pages are fingerprinted. A changed fingerprint records a `release_notes_changed_review_required` event. Review the linked page and add explicit release evidence when needed. For example, OpenAI's changelog describes model features and releases together; interpreting every mention as the release date would contaminate the register. Reviewed release data can be recorded in `data/reviewed_evidence.json` as an object with `vendor`, `model_id`, `release_date`, `release_date_precision`, and `source_url`. This file intentionally cannot overwrite mutable lifecycle status. Validate IDs, dates and provenance before approving edits.

## Reliability, limitations, and validation

The parser is deliberately conservative and will raise a source error on empty/unrecognized documentation formats. The source health report is not a guarantee that every row was parsed; partial format changes and newly named model families can still reduce coverage. Check source counts and reconcile the public catalogs after initial live collection. A successful HTTP request alone does not certify complete data. No source is silently treated as authoritative for a platform outside its stated scope. The workflow should be trialed manually and reviewed before relying on it for lifecycle governance. There is no automatic warning email or separate ChatGPT schedule in this project.

The code was unit-tested against offline fixtures representing the official documentation formats. Live HTTP/API integration tests and the first GitHub Actions run require your repository/network/credentials and have not been completed in this environment. Initial sources and current sample facts were verified against vendor documentation on December 1, 2026; markdown schema, API authentication and pagination should be checked in the live run. Review the use of direct-push workflow permissions before using the code for enterprise governance.
