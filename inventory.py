"""Vendor model inventory: public evidence first, optional API enrichment."""
from __future__ import annotations
import argparse, csv, hashlib, json, os, re, sys, time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.parse import urlencode
from vendor_markdown import write_vendor_reports

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
SOURCES = {
    'openai_catalog': ('OpenAI', 'https://developers.openai.com/api/docs/models/all.md'),
    'openai_release_notes': ('OpenAI', 'https://developers.openai.com/api/docs/changelog.md'),
    'anthropic_release_notes': ('Anthropic', 'https://platform.claude.com/docs/en/release-notes/overview.md'),
    'openai_lifecycle': ('OpenAI', 'https://developers.openai.com/api/docs/deprecations.md'),
    'anthropic_lifecycle': ('Anthropic', 'https://platform.claude.com/docs/en/about-claude/model-deprecations.md'),
    'google_catalog': ('Google', 'https://aistudio.google.com/docs/models.md'),
    'google_lifecycle': ('Google', 'https://aistudio.google.com/docs/deprecations.md'),
    'google_release_notes': ('Google', 'https://aistudio.google.com/docs/changelog.md'),
}
API_DOCS = {
    'OpenAI': 'https://developers.openai.com/api/reference/resources/models/methods/list',
    'Anthropic': 'https://platform.claude.com/docs/en/api/models/list',
    'Google': 'https://ai.google.dev/api/models',
}
FIELDS = ['vendor','family','model_name','model_id','version','identifier_type','release_date','release_date_precision','release_type','api_created_date','lifecycle_status','deprecation_date','earliest_retirement_date','earliest_retirement_date_precision','retirement_date','retirement_date_precision','replacement','routing_target','availability_note','first_discovered','last_updated','source_urls','evidence']
ID = re.compile(r'^[a-zA-Z0-9][a-zA-Z0-9._-]{1,150}$')
PREFIX = {'OpenAI': r'^(?:gpt-|chatgpt-|o\d(?:-|$)|codex-|text-embedding-|text-|dall-e-|whisper-|tts-|davinci-|babbage-|curie-|ada-|omni-moderation-|sora-|computer-use-|chat-latest$)', 'Anthropic': r'^claude-', 'Google': r'^(?:gemini-|gemma-|imagen-|veo-|embedding-|text-embedding-|aqa$|learnlm-|lyria-|genie-|nano-banana-|palm-|gemini$)'}

def utc_day(): return datetime.now(timezone.utc).date().isoformat()

def model_id(vendor, value):
    s = value.strip().strip('`*').removeprefix('models/')
    return s if ID.fullmatch(s) and re.match(PREFIX[vendor], s, re.I) else None

def ids(vendor, value):
    # Only exact inline-code tokens or a cell consisting of a single identifier.
    tokens = re.findall(r'`([^`]+)`', value)
    if not tokens: tokens = [value.strip().strip('*')]
    return list(dict.fromkeys(i for token in tokens if (i := model_id(vendor, token))))

def parsed_date(value):
    """Return ISO date or year-month with precision; never invent a day."""
    if not value: return ('','')
    s = str(value).replace('**','').strip()
    m = re.search(r'\b(\d{4}-\d{2}-\d{2})(?=\D|$)', s)
    if m:
        try:
            d = date.fromisoformat(m[1]); return (d.isoformat(),'day') if d.year > 1970 else ('','')
        except ValueError: pass
    m = re.search(r'\b([A-Za-z]+\s+\d{1,2},?\s+\d{4})\b', s)
    if m:
        for fmt in ('%B %d %Y','%b %d %Y'):
            try: return (datetime.strptime(m[1].replace(',',''), fmt).date().isoformat(),'day')
            except ValueError: pass
    m = re.search(r'\b([A-Za-z]+\s+\d{4})\b', s)
    if m:
        for fmt in ('%B %Y','%b %Y'):
            try: return (datetime.strptime(m[1], fmt).strftime('%Y-%m'),'month')
            except ValueError: pass
    return ('','')

def put_date(row, name, value):
    d,p = parsed_date(value)
    if d:
        row[name] = d
        if name in ('release_date','earliest_retirement_date','retirement_date'):
            row[name+'_precision'] = p

def classify(vendor, mid):
    if vendor == 'Anthropic':
        m = re.search(r'\b(opus|sonnet|haiku|fable|mythos)\b',mid)
        family = 'Claude ' + m[1].title() if m else 'Claude'
        ver = re.search(r'claude-(\d{1,2}(?:-\d{1,2})?)(?=-|$)',mid)
        if not ver: ver = re.search(r'(?:opus|sonnet|haiku|fable|mythos)-(\d{1,2}(?:-\d{1,2})?)(?=-|$)',mid)
        version = ver[1].replace('-','.') if ver else ''
    elif vendor == 'Google':
        family = next((f for p,f in [('gemini-embedding','Gemini Embedding'),('text-embedding','Embedding'),('gemini','Gemini'),('gemma','Gemma'),('imagen','Imagen'),('veo','Veo'),('lyria','Lyria'),('genie','Genie'),('nano-banana','Nano Banana'),('learnlm','LearnLM'),('embedding','Embedding'),('palm','PaLM')] if mid.startswith(p)), 'Other')
        m = re.search(r'-(\d+(?:\.\d+)?)(?=-|$)',mid); version = m[1] if m else ''
    else:
        family = next((f for p,f in [('gpt-oss','GPT-OSS'),('gpt-image','GPT Image'),('gpt-audio','GPT Audio'),('gpt-realtime','GPT Realtime'),('gpt-live','GPT Live'),('gpt-transcribe','GPT Transcribe'),('text-embedding','Embedding'),('omni-moderation','Moderation'),('gpt','GPT'),('chatgpt','GPT'),('codex','Codex'),('whisper','Whisper'),('tts','TTS'),('dall-e','DALL-E'),('sora','Sora')] if mid.startswith(p)), 'Reasoning' if re.match(r'o\d',mid) else 'Other')
        m = re.search(r'-(\d+(?:\.\d+)?)(?=-|$)',mid); version = m[1] if m else ''
    typ = 'snapshot' if re.search(r'-(?:20\d{6}|20\d{2}-\d{2}-\d{2})$',mid) else 'alias' if mid.endswith('-latest') or mid=='chat-latest' else 'unclassified'
    return dict(family=family,version=version,identifier_type=typ,release_type='preview' if 'preview' in mid else 'experimental' if re.search(r'-exp(?:-|$)',mid) else 'unknown')

def row(vendor, mid, **fields): return {'vendor':vendor,'model_id':mid,**fields}

def tables(text):
    """Read pipe Markdown and Google's documented {% table %} blocks."""
    section=''; sub=''; hdr=None; block=None; group=[]; groups=[]
    for raw in text.splitlines():
        s=raw.strip()
        h=re.match(r'^(#{2,6})\s+(.+)',s)
        if h:
            if len(h[1])==2: section=h[2].split('{%')[0].strip(); sub=''
            else: sub=h[2].split('{%')[0].strip()
            hdr=None
        if s.startswith('{% table'):
            block=True; group=[]; groups=[]; continue
        if block:
            if s.startswith('{% /table'):
                if group: groups.append(group)
                if groups:
                    for r in groups[1:]:
                        if len(r)==len(groups[0]): yield section,sub,groups[0],r
                block=None; continue
            if s=='---':
                if group: groups.append(group)
                group=[]; continue
            m=re.match(r'^\*\s?(.*)$',s)
            if m: group.append(m[1].strip())
            elif s and group: group[-1]+=' '+s
            continue
        if s.startswith('|'):
            cells=[v.strip() for v in s.strip('|').split('|')]
            if all(re.fullmatch(r'[:\- ]+',c) for c in cells): continue
            if hdr is None: hdr=cells
            elif len(cells)==len(hdr): yield section,sub,hdr,cells
        elif s: hdr=None

def parse_lifecycle(source, text):
    vendor=SOURCES[source][0]; rows=[]
    for section,sub,h,values in tables(text):
        h=[x.lower().strip('*') for x in h]; d=dict(zip(h,values)); sec=(section+' '+sub).lower()
        if vendor=='OpenAI':
            if not (section.lower().startswith(('upcoming deprecations','past deprecations')) and 'shutdown date' in d): continue
            affected=d.get('affected model',d.get('affected model or feature',''))
            for mid in ids(vendor,affected):
                r=row(vendor,mid,lifecycle_status='retired' if section.lower().startswith('past') else 'deprecated')
                put_date(r,'retirement_date',d['shutdown date']); put_date(r,'deprecation_date',d.get('notice date',''))
                rep=d.get('recommended replacement',d.get('listed replacement','')); r['replacement']=rep.replace('`','')
                rows.append(r)
        elif vendor=='Anthropic':
            if 'api model name' in d and 'current state' in d:
                for mid in ids(vendor,d['api model name']):
                    status=d['current state'].strip('*').lower()
                    if status not in ('active','deprecated','retired','legacy'): status='unknown'
                    r=row(vendor,mid,lifecycle_status=status); put_date(r,'deprecation_date',d.get('deprecated'))
                    val=d.get('tentative retirement date',d.get('retirement date',''))
                    # An active-model floor is not a confirmed retirement date.
                    if 'not sooner' in val.lower() or status in ('active','legacy'):
                        put_date(r,'earliest_retirement_date',val)
                    else: put_date(r,'retirement_date',val)
                    rows.append(r)
            elif section.lower().startswith('deprecation history') and 'deprecated model' in d and 'retirement date' in d:
                for mid in ids(vendor,d['deprecated model']):
                    r=row(vendor,mid); put_date(r,'deprecation_date',sub); put_date(r,'retirement_date',d['retirement date'])
                    r['replacement']=d.get('recommended replacement','').replace('`','')
                    # Historical table alone does not prove actual retirement.
                    if r.get('retirement_date','') >= utc_day(): r['lifecycle_status']='deprecated'
                    rows.append(r)
        else:
            if 'model' not in d or 'release date' not in d or 'shutdown date' not in d: continue
            for mid in ids(vendor,d['model']):
                r=row(vendor,mid); put_date(r,'release_date',d['release date'])
                val=d['shutdown date']; rep=d.get('recommended replacement',''); r['replacement']=rep.replace('`','')
                if re.search(r'automatically routes?|automatic routing|automatically redirect',rep,re.I):
                    r['lifecycle_status']='deprecated'; r['availability_note']='Endpoint automatically reroutes; not an endpoint shutdown.'; r['retirement_date']=None; r['retirement_date_precision']=None; r['earliest_retirement_date']=None; r['earliest_retirement_date_precision']=None
                    # First replacement token is not asserted as a route unless explicitly identified.
                    m=re.search(r'(?:routes? (?:API )?requests to|routes? to|redirects? to)\s*`([^`]+)`',rep,re.I)
                    if m and model_id(vendor,m[1]): r['routing_target']=m[1]
                elif 'deprecated models' in sec or 'shutdown models' in sec:
                    r['lifecycle_status']='retired'; put_date(r,'retirement_date',val)
                elif parsed_date(val)[0]:
                    put_date(r,'earliest_retirement_date',val)
                elif 'no shutdown date announced' in val.lower():
                    r['lifecycle_status']='active'; r['earliest_retirement_date']=None; r['earliest_retirement_date_precision']=None; r['retirement_date']=None; r['retirement_date_precision']=None
                else: r['lifecycle_status']='unknown'
                if 'preview' in sec or 'preview' in mid: r['release_type']='preview'
                rows.append(r)
    if not rows: raise ValueError('No recognized lifecycle records; vendor format may have changed')
    if vendor=='Anthropic':
        # Current-state table takes precedence over historical entries.
        rows.sort(key=lambda r: 0 if 'replacement' in r else 1)
    return rows

def parse_catalog(source,text):
    vendor=SOURCES[source][0]; rows=[]
    if vendor=='OpenAI':
        section=''
        for line in text.splitlines():
            if line.startswith('## '): section=line[3:].lower()
            m=re.search(r'^\s*-\s*\[([^\]]+)\]\(/api/docs/models/([a-zA-Z0-9._-]+)\.md\)\s*:\s*(.*)',line)
            if not m: continue
            mid=model_id(vendor,m[2]); desc=m[3].lower()
            if not mid: continue
            status='retired' if desc.startswith('shut down.') else 'deprecated' if desc.startswith('deprecated.') else 'unknown'
            rows.append(row(vendor,mid,model_name=m[1],lifecycle_status=status))
    else:
        for sec,sub,h,values in tables(text):
            h=[x.lower().strip('*') for x in h]; d=dict(zip(h,values))
            if 'endpoint' in d:
                for mid in ids(vendor,d['endpoint']):
                    label=re.search(r'\[([^\]]+)\]\(',d.get('model',''))
                    rows.append(row(vendor,mid,model_name=label[1] if label else ''))
        for token in re.findall(r'\*Model code\*\s*\*\*([^*]+)\*\*',text):
            if mid:=model_id(vendor,token): rows.append(row(vendor,mid))
    if not rows: raise ValueError('No recognized catalog entries')
    return rows

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def get(url, headers=None, as_json=False):
    # No secrets in URLs or errors. A new request always uses a fixed HTTPS vendor endpoint.
    for attempt in range(3):
        try:
            req=Request(url,headers={'User-Agent':'VendorModelInventory/0.1','Accept':'application/json' if as_json else 'text/markdown, text/plain;q=0.9',**(headers or {})})
            opener=build_opener(NoRedirect()).open if as_json else urlopen
            with opener(req, timeout=40) as response:
                raw=response.read(8_000_001)
                if len(raw)>8_000_000: raise ValueError('Response exceeds size limit')
            text=raw.decode('utf-8')
            if as_json: return json.loads(text)
            if re.search(r'(?i)<(?:!doctype html|html\b)',text[:1000]): raise ValueError('Expected Markdown but received HTML')
            return text
        except Exception as exc:
            if attempt==2: raise RuntimeError(f'Fetch failed ({type(exc).__name__})') from None
            time.sleep(2**attempt)

def api_rows(vendor,key):
    if vendor=='OpenAI':
        payload=get('https://api.openai.com/v1/models',{'Authorization':'Bearer '+key},True); records=payload['data']
        for item in records:
            mid=model_id(vendor,item['id'])
            if not mid or str(item.get('owned_by','')).lower() not in ('openai','system','openai-internal'): continue
            r=row(vendor,mid)
            if item.get('created'): r['api_created_date']=datetime.fromtimestamp(item['created'],timezone.utc).date().isoformat()
            if item.get('shutdown_date'): put_date(r,'retirement_date',item['shutdown_date']); r['lifecycle_status']='deprecated'
            yield r
    elif vendor=='Anthropic':
        cursor=None; seen=set()
        for _ in range(100):
            q=[('limit','100'),('lifecycle','active'),('lifecycle','deprecated'),('lifecycle','retired')]
            if cursor: q.append(('after_id',cursor))
            payload=get('https://api.anthropic.com/v1/models?'+urlencode(q),{'Authorization':'Bearer '+key,'anthropic-version':'2026-10-21'},True)
            for item in payload['data']:
                if not (mid:=model_id(vendor,item['id'])): continue
                r=row(vendor,mid,model_name=item.get('display_name','')); put_date(r,'release_date',item.get('created_at'))
                if item.get('line'): r['family']='Claude '+item['line'].title()
                if item.get('lifecycle') in ('deprecated','retired'):
                    put_date(r,'deprecation_date',item.get('deprecated_at')); put_date(r,'retirement_date',item.get('retires_at'))
                if item.get('lifecycle') in ('active','deprecated','retired'): r['lifecycle_status']=item['lifecycle']
                yield r
            if not payload.get('has_more'): return
            cursor=payload.get('last_id')
            if not cursor or cursor in seen: raise ValueError('Invalid Anthropic pagination cursor')
            seen.add(cursor)
        raise ValueError('Anthropic pagination safety limit exceeded')
    else:
        token=None; seen=set()
        for _ in range(100):
            q={'pageSize':100}
            if token: q['pageToken']=token
            payload=get('https://generativelanguage.googleapis.com/v1beta/models?'+urlencode(q),{'x-goog-api-key':key},True)
            for item in payload.get('models',[]):
                if mid:=model_id(vendor,item.get('name','')): yield row(vendor,mid,model_name=item.get('displayName',''))
            token=payload.get('nextPageToken')
            if not token: return
            if token in seen: raise ValueError('Repeated Google page token')
            seen.add(token)
        raise ValueError('Google pagination safety limit exceeded')

def load(path, default): return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default

def write_json(path,obj):
    tmp=path.with_suffix(path.suffix+'.tmp'); tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf-8'); tmp.replace(path)

def merge(store, updates, source, today):
    for update in updates:
        v,mid=update['vendor'],update['model_id']; k=v+'|'+mid
        if k not in store: store[k]=row(v,mid,**classify(v,mid),first_discovered=today,lifecycle_status='unknown',evidence={})
        record=store[k]
        # An unknown status or empty observation never destroys previously sourced evidence.
        for field,val in update.items():
            if field in ('vendor','model_id') or val=='' or (field=='lifecycle_status' and val=='unknown'): continue
            if field=='lifecycle_status' and record.get(field)=='retired' and val!='retired' and 'api/reference/resources/models' in source: continue
            if field not in record or record.get(field)!=val:
                record[field]=val; record.setdefault('evidence',{})[field]=source
            elif field not in record.setdefault('evidence',{}): record['evidence'][field]=source
        record['source_urls']=sorted(set(record.get('source_urls',[])+[source]))

def export(records, directory=DATA):
    ordered=sorted(records.values(),key=lambda r:(r['vendor'],r.get('family',''),r['model_id']))
    def flat(r): return {k:json.dumps(r.get(k),ensure_ascii=False,sort_keys=True) if isinstance(r.get(k),(dict,list)) else r.get(k,'') for k in FIELDS}
    write_json(directory/'models.json',ordered)
    with (directory/'models.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader()
        for r in ordered: w.writerow({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v) for k,v in flat(r).items()})
    return ordered

def excel(records, path):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    wb=Workbook(); ws=wb.active; ws.title='All Models'; ws.append(FIELDS)
    for r in records:
        values=[]
        for k in FIELDS:
            v=r.get(k,''); v=json.dumps(v,ensure_ascii=False,sort_keys=True) if isinstance(v,(list,dict)) else v
            if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')): v="'"+v
            values.append(v)
        ws.append(values)
    for cell in ws[1]: cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='17365D'); cell.alignment=Alignment(wrap_text=True)
    ws.freeze_panes='D2'; ws.auto_filter.ref=ws.dimensions
    for i,k in enumerate(FIELDS,1): ws.column_dimensions[get_column_letter(i)].width=45 if k in ('model_id','replacement','source_urls','evidence','availability_note') else max(18,min(30,len(k)+3))
    wb.save(path)

def refresh(vendors, docs_only=False):
    DATA.mkdir(exist_ok=True); today=utc_day()
    old={r['vendor']+'|'+r['model_id']:r for r in load(DATA/'models.json',[])}; store=json.loads(json.dumps(old)); health={}; failures=[]
    prev=load(DATA/'source_health.json',{}); health=dict(prev); changed_docs=[]
    # Discovery first, then API metadata, then published lifecycle documentation.
    def run(name,source,fn,monitor=False):
        try:
            payload=fn()
            if monitor:
                if 'release notes' not in payload.lower() and 'changelog' not in payload.lower(): raise ValueError('Unrecognized release notes')
                fingerprint=hashlib.sha256(payload.encode()).hexdigest(); previous=prev.get(name,{}).get('sha256')
                if previous!=fingerprint: changed_docs.append({'source':source,'change':'release_notes_changed_review_required','date':today,'sha256':fingerprint})
                health[name]={'status':'ok','sha256':fingerprint,'source':source}; return
            if not payload: raise ValueError('Empty result')
            merge(store,payload,source,today); health[name]={'status':'ok','records':len(payload),'source':source}
        except Exception as exc:
            failures.append(name); health[name]={'status':'failed','error':type(exc).__name__,'source':source,'previous_sha256':prev.get(name,{}).get('sha256','')}
            print(f'{name}: failed ({type(exc).__name__}); previous data retained',file=sys.stderr)
    for name,(vendor,url) in SOURCES.items():
        if vendor in vendors and name.endswith('_catalog'): run(name,url,lambda n=name,u=url:parse_catalog(n,get(u)))
    for vendor,env in [('OpenAI','OPENAI_API_KEY'),('Anthropic','ANTHROPIC_API_KEY'),('Google','GEMINI_API_KEY')]:
        if vendor not in vendors: continue
        key=os.getenv(env)
        if key and not docs_only: run(vendor.lower()+'_api',API_DOCS[vendor],lambda v=vendor,k=key:list(api_rows(v,k)))
        else: health[vendor.lower()+'_api']={'status':'skipped','reason':'docs-only or key not configured','source':API_DOCS[vendor]}
    for name,(vendor,url) in SOURCES.items():
        if vendor not in vendors: continue
        if name.endswith('_lifecycle'): run(name,url,lambda n=name,u=url:parse_lifecycle(n,get(u)))
        elif name.endswith('_release_notes'): run(name,url,lambda u=url:get(u),monitor=True)
    # Optional reviewed evidence: dates never inferred from timestamps, model ID suffixes, or unrelated mentions.
    reviewed=load(DATA/'reviewed_evidence.json',[])
    for item in reviewed:
        if item['vendor'] in vendors:
            values={k:v for k,v in item.items() if k in ('vendor','model_id','release_date','release_date_precision','release_type','model_name','identifier_type','version','family')}; merge(store,[values],item['source_url'],today)
    events=[]
    for k,r in store.items():
        before=old.get(k,{})
        delta={f:{'before':before.get(f),'after':r.get(f)} for f in r if f not in ('last_updated','evidence','source_urls') and before.get(f)!=r.get(f)}
        if delta:
            r['last_updated']=today; events.append({'date':today,'vendor':r['vendor'],'model_id':r['model_id'],'changes':delta})
    history=load(DATA/'changes.json',[]); history.extend(events+changed_docs)
    write_json(DATA/'changes.json',history); write_json(DATA/'source_health.json',health)
    ordered=export(store)
    write_vendor_reports(ordered, ROOT / 'reports')
    print(f'{len(ordered)} model records; {len(events)} changed; {len(failures)} source failures')
    return 1 if failures else 0

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('command',choices=['refresh','status','excel','markdown']); p.add_argument('--vendors',nargs='+',choices=['OpenAI','Anthropic','Google'],default=['OpenAI','Anthropic','Google']); p.add_argument('--docs-only',action='store_true'); p.add_argument('--output',default='vendor-model-inventory.xlsx'); a=p.parse_args()
    if a.command=='refresh': return refresh(a.vendors,a.docs_only)
    records=load(DATA/'models.json',[])
    if a.command=='markdown':
        write_vendor_reports(records, ROOT / 'reports'); print('Generated reports/openai.md, reports/anthropic.md, reports/google.md'); return 0
    if a.command=='excel': excel(records,Path(a.output)); return 0
    for vendor in a.vendors: print(vendor, sum(r['vendor']==vendor for r in records))
    print(json.dumps(load(DATA/'source_health.json',{}),indent=2)); return 0

if __name__=='__main__': sys.exit(main())
