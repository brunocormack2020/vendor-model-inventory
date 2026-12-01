# OpenAI Model Inventory

Vendor-filtered equivalent of the All Models Excel sheet, generated from [`data/models.json`](../data/models.json).

**Total model identifiers:** 3

All columns and model records are included. Empty cells indicate missing values; earliest retirement is not a confirmed shutdown. Dates and lifecycle status are reported as recorded, including historical and retired models.

| vendor | family | model_name | model_id | version | identifier_type | release_date | release_date_precision | release_type | api_created_date | lifecycle_status | deprecation_date | earliest_retirement_date | earliest_retirement_date_precision | retirement_date | retirement_date_precision | replacement | routing_target | availability_note | first_discovered | last_updated | source_urls | evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| OpenAI | GPT | GPT-5 | gpt-5 | 5 | unclassified |  |  | unknown |  | deprecated | 2026-06-11 |  |  | 2026-12-11 | day | gpt-6.2-sol |  |  | 2026-12-01 | 2026-12-01 | &#91;"https://developers.openai.com/api/docs/deprecations"&#93; | {"deprecation&#95;date": "https://developers.openai.com/api/docs/deprecations", "lifecycle&#95;status": "https://developers.openai.com/api/docs/deprecations", "model&#95;name": "https://developers.openai.com/api/docs/deprecations", "replacement": "https://developers.openai.com/api/docs/deprecations", "retirement&#95;date": "https://developers.openai.com/api/docs/deprecations", "retirement&#95;date&#95;precision": "https://developers.openai.com/api/docs/deprecations"} |
| OpenAI | GPT | GPT-5 mini | gpt-5-mini | 5 | unclassified |  |  | unknown |  | deprecated | 2026-06-11 |  |  | 2026-12-11 | day | gpt-6.1-terra |  |  | 2026-12-01 | 2026-12-01 | &#91;"https://developers.openai.com/api/docs/deprecations"&#93; | {"deprecation&#95;date": "https://developers.openai.com/api/docs/deprecations", "lifecycle&#95;status": "https://developers.openai.com/api/docs/deprecations", "model&#95;name": "https://developers.openai.com/api/docs/deprecations", "replacement": "https://developers.openai.com/api/docs/deprecations", "retirement&#95;date": "https://developers.openai.com/api/docs/deprecations", "retirement&#95;date&#95;precision": "https://developers.openai.com/api/docs/deprecations"} |
| OpenAI | GPT Image | GPT-Image-2.6 Sunburst | gpt-image-2.6-sunburst | 2.6 | unclassified | 2026-11-04 | day | unknown |  | unknown |  |  |  |  |  |  |  |  | 2026-12-01 | 2026-12-01 | &#91;"https://developers.openai.com/api/docs/changelog"&#93; | {"model&#95;name": "https://developers.openai.com/api/docs/changelog", "release&#95;date": "https://developers.openai.com/api/docs/changelog", "release&#95;date&#95;precision": "https://developers.openai.com/api/docs/changelog"} |

Source coverage: [`source_health.json`](../data/source_health.json).
