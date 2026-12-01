# OpenAI Model Inventory

Generated from the master model inventory (`data/models.json`).

**Total model identifiers:** 3

**Lifecycle status:** deprecated: 2, unknown: 1

A dash (—) means no value is documented in the inventory. An earliest retirement date is a lower bound, not a confirmed shutdown. Historical and retired models are retained. Month-only dates preserve vendor precision. Source coverage may be incomplete; see [`source_health.json`](../data/source_health.json).

## GPT

| Model ID | Model name | Version | Identifier type | Release type | Release date | Status | Deprecation notice | Earliest retirement | Retirement / shutdown | Replacement | Routing target | Sources |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-5 | GPT-5 | 5 | unclassified | unknown | — | deprecated | 2026-06-11 | — | 2026-12-11 | gpt-6.2-sol | — | 2 |
| gpt-5-mini | GPT-5 mini | 5 | unclassified | unknown | — | deprecated | 2026-06-11 | — | 2026-12-11 | gpt-6.1-terra | — | 2 |

## GPT Image

| Model ID | Model name | Version | Identifier type | Release type | Release date | Status | Deprecation notice | Earliest retirement | Retirement / shutdown | Replacement | Routing target | Sources |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-image-2.6-sunburst | GPT-Image-2.6 Sunburst | 2.6 | unclassified | unknown | 2026-11-04 | unknown | — | — | — | — | — | 1 |

## Sources

1. <https://developers.openai.com/api/docs/changelog>
2. <https://developers.openai.com/api/docs/deprecations>

For field-level evidence, refer to the [master JSON](../data/models.json).
