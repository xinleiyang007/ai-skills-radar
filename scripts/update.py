"""Refresh public Skills.sh snapshot. Fail closed; never execute remote skill code."""
import datetime as dt
import os
import json
import re
import urllib.request
import urllib.parse
from pathlib import Path
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'data/snapshot.json'
BASE = 'https://www.skills.sh'
VALUE = r'\d[\d,]*(?:\.\d+)?[KMB]?'
class Anchors(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active = None
        self.result = []
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.active = (dict(attrs).get('href', ''), [])
    def handle_data(self, data):
        if self.active and data.strip(): self.active[1].append(data.strip())
    def handle_endtag(self, tag):
        if tag == 'a' and self.active:
            self.result.append((self.active[0], ' '.join(self.active[1])))
            self.active = None

def fetch(path):
    req = urllib.request.Request(BASE+path, headers={'User-Agent':'AI-Skills-Radar/0.3 (public leaderboard snapshot; 6-hour interval)', 'Accept':'text/html'})
    with urllib.request.urlopen(req, timeout=25) as r:
        if urllib.parse.urlparse(r.url).hostname not in ('www.skills.sh','skills.sh'):
            raise ValueError('Unexpected redirect')
        raw = r.read(12_000_000).decode('utf-8')
    parser = Anchors(); parser.feed(raw); return parser.result

def identity(href):
    u = urllib.parse.urlparse(urllib.parse.urljoin(BASE, href))
    if u.scheme!='https' or u.hostname not in ('www.skills.sh','skills.sh'): return None
    parts = u.path.strip('/').split('/')
    if len(parts) not in (2,3) or not all(re.fullmatch(r'[A-Za-z0-9_.-]+',p) and p not in ('.','..') for p in parts): return None
    return '/'.join(parts[:-1]), parts[-1]

def collect(old):
    token = os.environ.get('VERCEL_OIDC_TOKEN')
    if token:
        return collect_api(old, token)
    public, audits = fetch('/'), fetch('/audits')
    rows, audit_rows = {}, {}
    for href, text in public:
        key = identity(href)
        if not key: continue
        source,name = key
        m = re.match(r'^\s*(\d+)\s+',text)
        val = re.search(r'\s('+VALUE+r')\s*$',text)
        if m and val and source in text and name in text and 1<=int(m[1])<=100:
            rows[int(m[1])] = (source,name,val[1])
    for href,text in audits:
        key=identity(href)
        if not key: continue
        source,name=key
        m=re.match(r'^\s*(\d+)\s+',text)
        if m and source in text and name in text and 1<=int(m[1])<=100:
            risk=re.search(r'(Critical|High Risk|Med Risk|Low Risk|Pending|Safe)\s*$',text)
            audit_rows[int(m[1])] = (source,name,risk[1] if risk else '未核对')
    # Never infer a hidden rank from a different source unless the visible ranks agree.
    if len(rows)!=100 and (len(audit_rows)!=100 or len(rows)<10 or any(audit_rows.get(k,())[:2]!=v[:2] for k,v in rows.items())):
        raise ValueError('Public and audit rankings incomplete or inconsistent')
    repo_cache={}; previous={(x['source'],x['name']):x for x in old['skills']}; result=[]
    for rank in range(1,101):
        if rank in rows:
            source,name,_ = rows[rank]
            audited = audit_rows.get(rank, ())
            risk = audited[2] if audited[:2] == (source,name) else '未核对'
        else:
            source,name,risk=audit_rows[rank]
        if rank in rows: value=rows[rank][2]
        else:
            if source not in repo_cache:
                repo_cache[source]={}
                for href,text in fetch('/'+source):
                    ident=identity(href); val=re.search(r'\s('+VALUE+r')\s*$',text)
                    if ident and ident[0]==source and val: repo_cache[source][ident[1]]=val[1]
            value=repo_cache[source].get(name)
            if not value: raise ValueError('Missing install count for folded rank')
        result.append(dict(rank=rank,name=name,source=source,installs=value,category=previous.get((source,name),{}).get('category','待分类'),risk=risk,url='https://skills.sh/'+source+'/'+name))
    if len({(s['source'],s['name']) for s in result})!=100: raise ValueError('Duplicate skills')
    return result

def collect_api(old, token):
    # Short-lived Vercel OIDC token must come from an authorized runtime.
    req=urllib.request.Request(BASE+'/api/v1/skills?view=all-time&page=0&per_page=100',headers={'Authorization':'Bearer '+token,'Accept':'application/json'})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as r:
        if urllib.parse.urlparse(r.url).hostname not in ('skills.sh','www.skills.sh'):
            raise ValueError('Unexpected redirect')
        payload=json.loads(r.read(8_000_000))
    rows=payload['data']; result=[]; previous={(x['source'],x['name']):x for x in old['skills']+old.get('archive100',[])}
    if len(rows)!=100: raise ValueError('Incomplete API leaderboard')
    for rank,item in enumerate(rows,1):
        source=item['source']; name=item['slug']; count=item['installs']
        if type(count) is not int or count<0 or identity(item['url'])!=(source,name): raise ValueError('Invalid item')
        result.append(dict(rank=rank,name=name,source=source,installs=str(count),category=previous.get((source,name),{}).get('category','待分类'),risk='未核对',url='https://skills.sh/'+source+'/'+name))
    if len({(x['source'],x['name']) for x in result})!=100 or any(int(a['installs'])<int(b['installs']) for a,b in zip(result,result[1:])): raise ValueError('Invalid leaderboard order')
    return result

def save(data):
    tmp=PATH.with_suffix('.tmp'); tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); tmp.replace(PATH)

def main():
    data=json.loads(PATH.read_text(encoding='utf-8'))
    now=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    try:
        skills=collect(data)
    except Exception as err:
        data['status']={'state':'error','attempt':now,'message':'采集未完成，保留上一份有效快照。错误类型：'+type(err).__name__}
        save(data); print('Update failed:',type(err).__name__); return 1
    data['skills']=skills; data['snapshot']=now; data['coverage']='complete'
    data['status']={'state':'ok','attempt':now,'message':'完整100名已采集。安装量保留来源精度；审计未核对则明确标注。'}
    day=now[:10]
    archive=ROOT/'data/history';archive.mkdir(exist_ok=True)
    (archive/(day+'.json')).write_text(json.dumps({'snapshot':now,'skills':skills},ensure_ascii=False,indent=2)+'\n')
    data['history']=[x for x in data['history'] if x['date']!=day]+[{'date':day,'first':skills[0]['name'],'installs':skills[0]['installs']}]
    data['history']=data['history'][-365:];save(data);print('Updated 100 skills');return 0

if __name__=='__main__': raise SystemExit(main())
