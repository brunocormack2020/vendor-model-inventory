import tempfile
import unittest
from pathlib import Path
from vendor_markdown import render_vendor, write_vendor_reports


class VendorMarkdownTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            {'vendor': 'Anthropic', 'family': 'Claude Opus', 'model_id': 'claude-opus-4',
             'lifecycle_status': 'retired', 'retirement_date': '2026-10-01',
             'source_urls': ['https://example.com/lifecycle']},
            {'vendor': 'Anthropic', 'family': 'Claude Haiku', 'model_id': 'claude-haiku-4',
             'model_name': 'Haiku | <test>', 'earliest_retirement_date': '2027-05',
             'source_urls': ['https://example.com/lifecycle', 'javascript:alert(1)']},
            {'vendor': 'Google', 'family': 'Gemini', 'model_id': 'gemini-test'},
        ]

    def test_grouping_and_isolation(self):
        text = render_vendor(self.records, 'Anthropic')
        self.assertIn('**Total model identifiers:** 2', text)
        self.assertLess(text.index('## Claude Haiku'), text.index('## Claude Opus'))
        self.assertNotIn('gemini-test', text)
        self.assertIn('retired', text)
        self.assertIn('2026-10-01', text)
        self.assertIn('2027-05', text)
        self.assertIn('—', text)
        self.assertIn('Haiku &#124; &lt;test&gt;', text)
        self.assertNotIn('javascript:', text)
        self.assertEqual(text.count('<https://example.com/lifecycle>'), 1)
        self.assertEqual(text, render_vendor(reversed(self.records), 'Anthropic'))

    def test_write_all_and_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d) / 'reports'
            write_vendor_reports(self.records, directory)
            first = {p.name: p.read_bytes() for p in directory.iterdir()}
            self.assertEqual(set(first), {'openai.md', 'anthropic.md', 'google.md'})
            self.assertIn(b'No model identifiers', first['openai.md'])
            write_vendor_reports(self.records, directory)
            self.assertEqual(first, {p.name: p.read_bytes() for p in directory.iterdir()})


if __name__ == '__main__':
    unittest.main()
