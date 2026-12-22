import json,csv,collections as C,urllib.parse as U,io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import rep
import analyze as A
R=json.load(open('out/2026-12/llms.json'));S=json.load(open('out/2026-12/dead-retest.json'))
good={};bad=[]
for r in R:
    f=r['first'].lower()
    if r['code'] in('403','000'): good[r['url']]=None   # found by the crawl, not re-read
    elif r['html'] or r['bytes']==0 or f.startswith('user-agent'): bad.append((r['url'],r['bytes'],r['first'][:40]))
    else: good[r['url']]=r
print('not real',bad)
ff=C.defaultdict(C.Counter);tt=C.defaultdict(C.Counter);tot=C.Counter()
for (s,h),d in rep.hosts.items():
    u=f'{s}://{h}/llms.txt';y=d['y']
    if y=='found' and u not in good: y='no'
    d['y']=y;tot[y]+=1;ff[rep.fam(h)][y]+=1
    if rep.fam(h)=='own domain':
        for e in d['e']: tt[(e,A.tier(d['r']))][y]+=1;tt[(e,'all')][y]+=1
def sh(v): return f"{v['found']}/{v['found']+v['no']} = {100*v['found']/max(1,v['found']+v['no']):.1f}%"
print(tot,sh(tot))
for k,v in ff.items(): print(k,sh(v),dict(v))
print('own domain tiers');[print(k,sh(v)) for k,v in sorted(tt.items())]
V=[r for r in good.values() if r];n=len(V);print('read',n,'distinct',len({r['final'] for r in V}))
print('h1',sum(r['h1'] for r in V),'links',sum(r['links']>0 for r in V),'h2',sum(r['h2']>0 for r in V),'quote',sum(r['quote'] for r in V),'md',sum(r['md']>0 for r in V))
b=sorted(r['bytes'] for r in V);print('bytes',b[n//4],b[n//2],b[3*n//4],b[-1],sum(x>1e5 for x in b),sum(x>4e5 for x in b))
for r in sorted(V,key=lambda r:-r['bytes'])[:8]: print(r['bytes'],r['links'],r['final'])
txt=C.Counter()
for i,r in enumerate(R):
    try: t=open(f'work/llms/{i}.txt',encoding='utf-8',errors='replace').read().lower()
    except OSError: continue
    if r['url'] in good:
        for k in('mintlify','gitbook','docusaurus','vitepress','fumadocs','mkdocs','sphinx','fern','readme.com','yoast','llms-full.txt','fetch the complete documentation index','use this file to discover'): txt[k]+=k in t
print(txt)
full=sum(1 for (s,h),d in rep.hosts.items() if d['y']=='found' and rep.cls(f'{s}://{h}/llms-full.txt')=='200 Text');print('with full',full)
bl=C.Counter();
for (s,h),d in rep.hosts.items():
    v=(rep.robots.get(h) or {}).get('ai_bots_blocked')
    bl[(rep.fam(h)=='own domain',d['y'],bool(v))]+=1
print(bl)
print({k:v for k,v in rep.robots.items() if v.get('ai_bots_blocked')} and [ (k,v['ai_bots_blocked'][:80]) for k,v in rep.robots.items() if v.get('ai_bots_blocked')][:12])
# dead twice
twice={u for u,v in S.items() if not v[1].startswith(('200','403'))}
cat=C.Counter()
for u in twice:
    c,x=S[u][1].split(); cat['404' if c=='404' else 'dns' if x=='6' else 'timeout' if x=='28' else 'cert' if x=='60' else 'refused/tls' if c=='000' else c]+=1
print('dead twice urls',len(twice),cat)
L=[l.rstrip('\n').split('\t') for l in open('work/2026-12/links.tsv')]
q=C.defaultdict(C.Counter);pk=C.defaultdict(set);kd=C.defaultdict(C.Counter);tp=[]
for e,rank,p,k,u in L:
    h=U.urlsplit(u).netloc
    q[e]['links']+=1
    if h in A.CODE_HOSTS: q[e]['code']+=1;continue
    x=rep.cls(u);st='dead' if u in twice else 'unk' if x in('robots','401','403','429','503') else 'ok'
    q[e][st]+=1;kd[(e,k)][st]+=1
    if st=='dead': pk[e].add(p);tp.append((int(rank or 99999),e,p,k,u,S[u][1]))
for e in q: print(e,dict(q[e]),'dead of answered %.1f%%'%(100*q[e]['dead']/(q[e]['dead']+q[e]['ok'])),'pkgs',len(pk[e]))
for k,v in sorted(kd.items()): print(k,dict(v),'%.1f'%(100*v['dead']/max(1,v['dead']+v['ok'])))
for t in sorted(tp)[:45]: print(*t)
