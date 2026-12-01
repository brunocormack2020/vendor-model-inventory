# Google Model Inventory

Generated from the master model inventory (`data/models.json`).

**Total model identifiers:** 4

**Lifecycle status:** active: 1, deprecated: 1, retired: 1, unknown: 1

A dash (—) means no value is documented in the inventory. An earliest retirement date is a lower bound, not a confirmed shutdown. Historical and retired models are retained. Month-only dates preserve vendor precision. Source coverage may be incomplete; see [`source_health.json`](../data/source_health.json).

## Gemini

| Model ID | Model name | Version | Identifier type | Release type | Release date | Status | Deprecation notice | Earliest retirement | Retirement / shutdown | Replacement | Routing target | Sources |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gemini-2.5-pro | — | 2.5 | unclassified | unknown | — | deprecated | 2026-12-01 | — | — | gemini-3.8-flash | gemini-3.8-flash | 1 |
| gemini-3-pro-preview | Gemini 3 Pro Preview | 3 | unclassified | preview | 2025-11-18 | retired | — | — | 2026-03-09 | gemini-3.1-pro-preview | — | 2 |
| gemini-3.1-flash-lite | Gemini 3.1 Flash-Lite | 3.1 | unclassified | unknown | 2026-05-07 | unknown | — | 2027-05-07 | — | gemini-3.5-flash-lite | — | 2 |
| gemini-4-neon | Gemini 4 Neon | 4 | unclassified | GA | 2026-11-18 | active | — | — | — | — | — | 2 |

## Sources

1. <https://aistudio.google.com/docs/changelog>
2. <https://aistudio.google.com/docs/deprecations>

For field-level evidence, refer to the [master JSON](../data/models.json).
