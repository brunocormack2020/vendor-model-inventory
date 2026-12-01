"""Vendor-filtered Markdown equivalents of the All Models Excel sheet."""
from html import escape
from pathlib import Path
from inventory_schema import FIELDS, export_value

VENDORS = ('OpenAI', 'Anthropic', 'Google')
# HTML entities preserve literal table delimiters, Markdown punctuation and whitespace.
ENCODE = str.maketrans({c: f'&#{ord(c)};' for c in '|\\`*_[]~\r\n\t'})


def cell(value):
    if value is None or value == '':
        return ''
    return escape(str(value), quote=False).translate(ENCODE)


def render_vendor(records, vendor):
    # Filter by vendor only. Preserve the exact order of the Excel export.
    rows = [r for r in records if r['vendor'] == vendor]
    lines = [f'# {vendor} Model Inventory', '',
             'Vendor-filtered equivalent of the All Models Excel sheet, generated from [`data/models.json`](../data/models.json).', '',
             f'**Total model identifiers:** {len(rows)}', '',
             'All columns and model records are included. Empty cells indicate missing values; earliest retirement is not a confirmed shutdown. Dates and lifecycle status are reported as recorded, including historical and retired models.', '',
             '| ' + ' | '.join(FIELDS) + ' |',
             '| ' + ' | '.join(['---'] * len(FIELDS)) + ' |']
    for r in rows:
        lines.append('| ' + ' | '.join(cell(export_value(r, field)) for field in FIELDS) + ' |')
    if not rows:
        lines += ['', 'No model identifiers have been collected for this vendor yet.']
    lines += ['', 'Source coverage: [`source_health.json`](../data/source_health.json).']
    return '\n'.join(lines) + '\n'


def write_vendor_reports(records, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    records = list(records)
    for vendor in VENDORS:
        path = directory / (vendor.lower() + '.md')
        tmp = path.with_suffix('.md.tmp')
        tmp.write_text(render_vendor(records, vendor), encoding='utf-8', newline='\n')
        tmp.replace(path)
