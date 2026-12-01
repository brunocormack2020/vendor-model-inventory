# Anthropic Model Inventory

Generated from the master model inventory (`data/models.json`).

**Total model identifiers:** 3

**Lifecycle status:** active: 1, deprecated: 1, retired: 1

A dash (—) means no value is documented in the inventory. An earliest retirement date is a lower bound, not a confirmed shutdown. Historical and retired models are retained. Month-only dates preserve vendor precision. Source coverage may be incomplete; see [`source_health.json`](../data/source_health.json).

## Claude Opus

| Model ID | Model name | Version | Identifier type | Release type | Release date | Status | Deprecation notice | Earliest retirement | Retirement / shutdown | Replacement | Routing target | Sources |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude-opus-4-5-20251101 | Claude Opus 4.5 | 4.5 | snapshot | unknown | — | deprecated | 2026-11-23 | — | 2027-01-22 | claude-opus-5-5 | — | 1 |
| claude-opus-5-5 | Claude Opus 5.5 | 5.5 | unclassified | unknown | — | active | — | 2027-09-22 | — | — | — | 1 |

## Claude Sonnet

| Model ID | Model name | Version | Identifier type | Release type | Release date | Status | Deprecation notice | Earliest retirement | Retirement / shutdown | Replacement | Routing target | Sources |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude-sonnet-4-5-20250929 | Claude Sonnet 4.5 | 4.5 | snapshot | unknown | — | retired | 2026-09-30 | — | 2026-11-30 | claude-sonnet-5-5 | — | 1 |

## Sources

1. <https://platform.claude.com/docs/en/about-claude/model-deprecations>

For field-level evidence, refer to the [master JSON](../data/models.json).
