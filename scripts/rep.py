import csv,glob,collections as C,urllib.parse as U,json,os
import analyze as A
csv.field_size_limit(1<<24)
M='2026-12'
rows={};robots={}
for f in glob.glob(f'crawl/{M}/b*/internal.csv'):
    for r in csv.DictReader(open(f,encoding='utf-8',errors='replace')): rows[r['Address']]=r
for f in glob.glob(f'crawl/{M}/b*/robots.csv'):
    for r in csv.DictReader(open(f,encoding='utf-8',errors='replace')): robots[r['host']]=r
def final(u,h=0):
    r=rows.get(u)
    if not r: return None
    c=int(r['Status Code'] or 0)
    if 300<=c<400 and r['Redirect URL'] in rows and h<5: return final(r['Redirect URL'],h+1)
    return r
def cls(u):
    r=final(u)
    if not r: return 'nocrawl'
    c=r['Status Code'] or '0'
    if c=='0': return 'robots' if 'robots' in r['Status'].lower() else 'noanswer'
    if c=='200': return '200 '+r['Type']
    return c
hosts={}
for l in open(f'work/{M}/links.tsv'):
    e,rank,p,k,u=l.rstrip('\n').split('\t');s=U.urlsplit(u)
    if k in('homepage','docs') and s.netloc not in A.CODE_HOSTS:
        d=hosts.setdefault((s.scheme,s.netloc),{'e':set(),'r':99999,'p':[]});d['e'].add(e);d['r']=min(d['r'],int(rank) if rank.isdigit() else 99999);d['p'].append((int(rank) if rank.isdigit() else 99999,e,p))
print(len(hosts),'scheme+hosts',len({h for _,h in hosts}),'hosts')
def fam(h):
    for s in('readthedocs.io','rtfd.org','rtfd.io','readthedocs.org','github.io','gitlab.io','vercel.app','netlify.app','pages.dev','js.org','npmjs.com','pypi.org'):
        if h.endswith(s): return s
    return 'own domain'
c=C.Counter();ff=C.defaultdict(C.Counter);tt=C.defaultdict(C.Counter);full=C.Counter()
for (s,h),d in hosts.items():
    x=cls(f'{s}://{h}/llms.txt');y='found' if x=='200 Text' else 'blocked' if x in('robots','401','403','429','503') else 'noanswer' if x in('noanswer','nocrawl') else 'no'
    c[x]+=1;ff[fam(h)][y]+=1
    for e in d['e']: tt[(e,A.tier(d['r']))][y]+=1
    d['y']=y; f=cls(f'{s}://{h}/llms-full.txt')=='200 Text'; full[(y,f)]+=1
print(c.most_common());print('full',full)
for k,v in ff.items(): print(k,dict(v))
for k,v in sorted(tt.items()): print(k,dict(v),'share of answered %.1f'%(100*v['found']/max(1,v['found']+v['no'])))
top=sorted(((d['p'] and min(d['p'])),h) for (s,h),d in hosts.items() if d['y']=='found')
for e in('pypi','npm'): print(e,[(q[0],q[2],h) for q,h in sorted((min(x for x in d['p'] if x[1]==e),h) for (s,h),d in hosts.items() if d['y']=='found' and e in d['e'])][:30])
b=C.Counter();
for (s,h) in hosts:
    v=(robots.get(h) or {}).get('ai_bots_blocked')
    if v: 
        for x in v.replace(';',',').replace(' ',',').split(','):
            if x: b[x]+=1
print('robots',b.most_common(25), len(robots)); 
both=sum(1 for (s,h),d in hosts.items() if d['y']=='found' and (robots.get(h) or {}).get('ai_bots_blocked'));print('found+blocks',both)
dead=C.defaultdict(list);dc=C.Counter();dh=C.Counter()
for l in open(f'work/{M}/links.tsv'):
    e,rank,p,k,u=l.rstrip('\n').split('\t');h=U.urlsplit(u).netloc
    if h in A.CODE_HOSTS: continue
    x=cls(u)
    if x in('noanswer',) or (x.isdigit() and int(x)>=400 and x not in('401','403','429','503')): dead[u].append((e,int(rank or 99999),p,k));dc[x]+=1;dh[fam(h)]+=1
print('dead urls',len(dead),dc.most_common(),dh.most_common())
json.dump(dead,open(f'out/{M}/dead.json','w'))
