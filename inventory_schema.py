"""Shared field order and serialization for every inventory export."""
import json

FIELDS = ['vendor','family','model_name','model_id','version','identifier_type','release_date','release_date_precision','release_type','api_created_date','lifecycle_status','deprecation_date','earliest_retirement_date','earliest_retirement_date_precision','retirement_date','retirement_date_precision','replacement','routing_target','availability_note','first_discovered','last_updated','source_urls','evidence']


def export_value(record, field):
    value = record.get(field, '')
    if isinstance(value, (list, dict)):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True)
    # Preserve the existing spreadsheet formula-injection guard in all formats.
    if isinstance(value, str) and value.startswith(('=', '+', '-', '@', '\t', '\r')):
        value = "'" + value
    return value
