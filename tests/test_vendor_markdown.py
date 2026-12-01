import csv
from html import unescape
from importlib.util import find_spec
import tempfile
import unittest
from pathlib import Path
from inventory import excel, export
from inventory_schema import FIELDS
from vendor_markdown import VENDORS, render_vendor, write_vendor_reports


def table(text):
    lines = [line for line in text.splitlines() if line.startswith('| ')]
    return [[unescape(value) for value in line[2:-2].split(' | ')]
            for line in lines[:1] + lines[2:]]


class VendorMarkdownTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            {'vendor': 'Anthropic', 'family': 'Claude Opus', 'model_id': 'claude-opus-4',
             'lifecycle_status': 'retired', 'retirement_date': '2026-10-01',
             'source_urls': ['https://example.com/lifecycle']},
            {'vendor': 'Anthropic', 'family': 'Claude Haiku', 'model_id': 'claude-haiku-4',
             'model_name': 'Haiku | <test>', 'earliest_retirement_date': '2027-05',
             'earliest_retirement_date_precision': 'month', 'api_created_date': '2025-01-01',
             'availability_note': 'Line 1\nLine 2 with *literal* [text] and \\',
             'first_discovered': '2026-12-01', 'last_updated': '2026-12-01',
             'source_urls': ['https://example.com/lifecycle'],
             'evidence': {'earliest_retirement_date': 'https://example.com/lifecycle'}},
            {'vendor': 'Google', 'family': 'Gemini', 'model_id': 'gemini-test',
             'model_name': '=1+1', 'retirement_date': None},
            {'vendor': 'OpenAI', 'family': 'GPT', 'model_id': 'gpt-test-latest'},
            {'vendor': 'OpenAI', 'family': 'GPT', 'model_id': 'gpt-test-20260101'},
        ]

    def test_csv_parity_and_complete_columns(self):
        with tempfile.TemporaryDirectory() as d:
            ordered = export({(r['vendor'], r['model_id']): r for r in self.records}, Path(d))
            with (Path(d) / 'models.csv').open(encoding='utf-8-sig', newline='') as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0], FIELDS)
            for vendor in VENDORS:
                actual = table(render_vendor(ordered, vendor))
                self.assertEqual(actual, [rows[0]] + [r for r in rows[1:] if r[0] == vendor])

    @unittest.skipUnless(find_spec('openpyxl'), 'Optional Excel dependency not installed')
    def test_excel_parity(self):
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'inventory.xlsx'
            excel(self.records, path)
            wb = load_workbook(path, read_only=True)
            try:
                rows = [[str(x) if x is not None else '' for x in row]
                        for row in wb['All Models'].iter_rows(values_only=True)]
                for vendor in VENDORS:
                    self.assertEqual(table(render_vendor(self.records, vendor)),
                                     [rows[0]] + [r for r in rows[1:] if r[0] == vendor])
            finally:
                wb.close()

    def test_all_records_no_truncation(self):
        records = [{'vendor': 'Google', 'model_id': f'gemini-test-{i}',
                    'lifecycle_status': 'retired' if i % 2 else 'active'} for i in range(250)]
        text = render_vendor(records, 'Google')
        self.assertIn('**Total model identifiers:** 250', text)
        self.assertEqual([r[FIELDS.index('model_id')] for r in table(text)[1:]],
                         [r['model_id'] for r in records])
        self.assertNotIn('gemini-test', render_vendor(records, 'OpenAI'))

    def test_write_all_and_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d) / 'reports'
            records = [r for r in self.records if r['vendor'] != 'OpenAI']
            write_vendor_reports(records, directory)
            first = {p.name: p.read_bytes() for p in directory.iterdir()}
            self.assertEqual(set(first), {'openai.md', 'anthropic.md', 'google.md'})
            self.assertIn(b'No model identifiers', first['openai.md'])
            write_vendor_reports(records, directory)
            self.assertEqual(first, {p.name: p.read_bytes() for p in directory.iterdir()})


if __name__ == '__main__':
    unittest.main()
