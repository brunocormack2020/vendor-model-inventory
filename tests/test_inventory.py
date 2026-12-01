import unittest
from inventory import parsed_date, parse_lifecycle, parse_catalog, merge, classify

class InventoryTests(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(parsed_date('Not sooner than November 9, 2027'),('2027-11-09','day'))
        self.assertEqual(parsed_date('2026-09-21T00:00:00Z'),('2026-09-21','day'))
        self.assertEqual(parsed_date('May 2027'),('2027-05','month'))
        self.assertEqual(parsed_date('1970-01-01T00:00:00Z'),('',''))
        self.assertEqual(parsed_date('No shutdown date announced'),('',''))
    def test_anthropic(self):
        s='''## Model status
| API model name | Current state | Deprecated | Tentative retirement date |
|---|---|---|---|
| claude-opus-5-5 | Active | N/A | Not sooner than September 22, 2027 |
| claude-opus-4-5-20251101 | Deprecated | November 23, 2026 | January 22, 2027 |
## Deprecation history
### 2026-11-23: Example
| Retirement date | Deprecated model | Recommended replacement |
|---|---|---|
| January 22, 2027 | `claude-opus-4-5-20251101` | `claude-opus-5-5` |
'''
        rows=parse_lifecycle('anthropic_lifecycle',s); store={}; merge(store,rows,'https://example.com','2026-12-01')
        active=store['Anthropic|claude-opus-5-5']; deprecated=store['Anthropic|claude-opus-4-5-20251101']
        self.assertEqual(active['earliest_retirement_date'],'2027-09-22'); self.assertNotIn('retirement_date',active)
        self.assertEqual(deprecated['retirement_date'],'2027-01-22'); self.assertEqual(deprecated['deprecation_date'],'2026-11-23')
        self.assertEqual(deprecated['version'],'4.5')
    def test_openai(self):
        s='''## Upcoming deprecations
| Shutdown date | Affected model | Status | Recommended replacement | Notice date |
|---|---|---|---|---|
| **Dec 11, 2026** | `gpt-5`, `gpt-5-2025-08-07` | Deprecated | `gpt-6.2-sol` | Jun 11, 2026 |
## Feature and endpoint deprecations
| Shutdown date | Affected model | Status | Recommended replacement | Notice date |
|---|---|---|---|---|
| Feb 26, 2027 | `gpt-5` | Deprecated | Example | Jan 1, 2027 |
'''
        rows=parse_lifecycle('openai_lifecycle',s); self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['retirement_date'],'2026-12-11'); self.assertEqual(rows[0]['deprecation_date'],'2026-06-11')
    def test_google(self):
        s='''## Gemini 3 models
{% table %}
  * Model
  * Release date
  * Shutdown date
  * Recommended replacement
  ---
  * `gemini-3.1-flash-lite`
  * May 7, 2026
  * May 7, 2027
  * `gemini-3.5-flash-lite`
  ---
  * `gemini-3.7-flash`
  * August 13, 2026
  * N/A
  * `gemini-3.8-flash` (endpoint automatically routes API requests to `gemini-3.8-flash`)
{% /table %}
### Deprecated models
{% table %}
  * Model
  * Release date
  * Shutdown date
  * Recommended replacement
  ---
  * `gemini-3-pro-preview`
  * November 18, 2025
  * March 9, 2026
  * `gemini-3.1-pro-preview`
{% /table %}
'''
        a,b,c=parse_lifecycle('google_lifecycle',s)
        self.assertEqual(a['earliest_retirement_date'],'2027-05-07'); self.assertNotIn('retirement_date',a)
        self.assertEqual(b['routing_target'],'gemini-3.8-flash'); self.assertIsNone(b['retirement_date'])
        self.assertEqual(c['lifecycle_status'],'retired'); self.assertEqual(c['retirement_date'],'2026-03-09')
    def test_non_destructive_merge(self):
        s={}; merge(s,[{'vendor':'OpenAI','model_id':'gpt-5','lifecycle_status':'retired'}],'s1','2026-12-01')
        merge(s,[{'vendor':'OpenAI','model_id':'gpt-5','lifecycle_status':'unknown'}],'s2','2026-12-02')
        self.assertEqual(s['OpenAI|gpt-5']['lifecycle_status'],'retired')
    def test_catalog_and_failure(self):
        rows=parse_catalog('openai_catalog','## Flagship models\n- [GPT](/api/docs/models/gpt-6.2-sol.md): Example')
        self.assertEqual(rows[0]['model_id'],'gpt-6.2-sol')
        with self.assertRaises(ValueError): parse_lifecycle('google_lifecycle','<html>error</html>')
    def test_version(self):
        self.assertEqual(classify('Anthropic','claude-opus-4-20250514')['version'],'4')
        self.assertEqual(classify('Anthropic','claude-3-7-sonnet-20250219')['version'],'3.7')
        self.assertEqual(classify('OpenAI','gpt-5-2025-08-07')['identifier_type'],'snapshot')

if __name__=='__main__': unittest.main()
