"""Deterministic, human-readable vendor inventory reports."""
from collections import Counter
from html import escape
from itertools import groupby
from pathlib import Path
import re
from urllib.parse import urlsplit

VENDORS = ('OpenAI', 'Anthropic', 'Google')


def cell(value):
    if value is None or value == '':
        return '—'
    text = ' '.join(str(value).split())
    text = escape(text, quote=False).replace('|', '&#124;')
    return re.sub(r'([\\`*_\[\]~])', r'\\\1', text)


def source_urls(record):
    """Only HTTPS URLs safe for Markdown autolinks; no raw HTML or link injection."""
    for url in record.get('source_urls', []):
        if not isinstance(url, str) or re.search(r'[\s<>"\\]', url):
            continue
        try:
            parsed = urlsplit(url)
            if parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password:
                yield url
        except ValueError:
            continue


def render_vendor(records, vendor):
    rows = sorted((r for r in records if r['vendor'] == vendor),
                  key=lambda r: (r.get('family') or 'Unknown', r['model_id']))
    statuses = Counter(r.get('lifecycle_status') or 'unknown' for r in rows)
    urls = sorted({u for r in rows for u in source_urls(r)})
    indices = {u: i for i, u in enumerate(urls, 1)}
    lines = [f'# {vendor} Model Inventory', '',
             'Generated from the master model inventory (`data/models.json`).', '',
             f'**Total model identifiers:** {len(rows)}', '',
             '**Lifecycle status:** ' + (', '.join(f'{cell(k)}: {v}' for k, v in sorted(statuses.items())) or 'No records'), '',
             'A dash (—) means no value is documented in the inventory. An earliest retirement date is a lower bound, not a confirmed shutdown. Historical and retired models are retained. Month-only dates preserve vendor precision. Source coverage may be incomplete; see [`source_health.json`](../data/source_health.json).', '']
    columns = [('Model ID', 'model_id'), ('Model name', 'model_name'), ('Version', 'version'),
               ('Identifier type', 'identifier_type'), ('Release type', 'release_type'),
               ('Release date', 'release_date'), ('Status', 'lifecycle_status'),
               ('Deprecation notice', 'deprecation_date'), ('Earliest retirement', 'earliest_retirement_date'),
               ('Retirement / shutdown', 'retirement_date'), ('Replacement', 'replacement'),
               ('Routing target', 'routing_target')]
    for family, group in groupby(rows, key=lambda r: r.get('family') or 'Unknown'):
        lines += [f'## {cell(family)}', '',
                  '| ' + ' | '.join([label for label, _ in columns] + ['Sources']) + ' |',
                  '| ' + ' | '.join(['---'] * (len(columns) + 1)) + ' |']
        for r in group:
            refs = ', '.join(str(indices[u]) for u in sorted(set(source_urls(r)))) or '—'
            lines.append('| ' + ' | '.join([cell(r.get(field)) for _, field in columns] + [refs]) + ' |')
        lines.append('')
    if not rows:
        lines += ['No model identifiers have been collected for this vendor yet.', '']
    lines += ['## Sources', '']
    lines += [f'{i}. <{url}>' for i, url in enumerate(urls, 1)] or ['No source URLs recorded.']
    lines += ['', 'For field-level evidence, refer to the [master JSON](../data/models.json).']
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
