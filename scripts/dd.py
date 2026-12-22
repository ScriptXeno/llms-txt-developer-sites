import io,contextlib,collections as C,csv,json
with contextlib.redirect_stdout(io.StringIO()):
    import fin
rep,A=fin.rep,fin.A
H={}
rank={'found':3,'no':2,'blocked':1,'noanswer':0}
for (s,h),d in rep.hosts.items():
    k=h.removeprefix('www.')
    x=H.setdefault(k,{'y':'noanswer','e':set(),'r':99999,'fam':rep.fam(h),'full':False,'ai':False,'p':[]})
    if rank[d['y']]>rank[x['y']]: x['y']=d['y']
    x['e']|=d['e'];x['r']=min(x['r'],d['r']);x['p']+=d['p']
    x['full']|=d['y']=='found' and rep.cls(f'{s}://{h}/llms-full.txt')=='200 Text'
    x['ai']|=bool((rep.robots.get(h) or {}).get('ai_bots_blocked'))
def sh(v): return f"{v['found']}/{v['found']+v['no']}={100*v['found']/max(1,v['found']+v['no']):.1f}% {dict(v)}"
print('sites',len(H),sh(C.Counter(x['y'] for x in H.values())))
def g(f): return sh(C.Counter(x['y'] for x in H.values() if f(x)))
own=lambda x:x['fam']=='own domain'
print('own',g(own));print('github.io',g(lambda x:x['fam']=='github.io'));print('rtd',g(lambda x:x['fam'].startswith(('readthedocs','rtfd'))));print('js.org',g(lambda x:x['fam']=='js.org'))
for e in('npm','pypi'):
    print(e,'own',g(lambda x:own(x) and e in x['e']))
    for t in('top 1,000','top 5,000','top 15,000'): print(e,t,g(lambda x:own(x) and e in x['e'] and A.tier(min([q[0] for q in x['p'] if q[1]==e]))==t))
F=[x for x in H.values() if own(x) and x['y']=='found'];print('own found full',sum(x['full'] for x in F),'blocks ai',sum(x['ai'] for x in F))
a=[x for x in H.values() if own(x)];print('own',len(a),'blocks ai',sum(x['ai'] for x in a),'answered',sum(x['y'] in('found','no') for x in a))
seen={}
for r in fin.V: seen.setdefault(r['final'],r)
V=list(seen.values());n=len(V);b=sorted(r['bytes'] for r in V)
print('distinct files',n,'h1',sum(r['h1'] for r in V),'links',sum(r['links']>0 for r in V),'h2',sum(r['h2']>0 for r in V),'quote',sum(r['quote'] for r in V),'md',sum(r['md']>0 for r in V),'bytes q',b[n//4],b[n//2],b[3*n//4],b[-1],'>100k',sum(x>1e5 for x in b))
fams=C.Counter('.'.join(k.split('.')[-2:]) for k,x in H.items() if own(x) and x['y']=='found');print(len(fams),fams.most_common(8))
w=csv.writer(open('out/2026-12/llms-sites.csv','w',newline=''));w.writerow(['site','ecosystems','best_package_rank','host_type','llms_txt','llms_full_txt','robots_blocks_an_ai_bot'])
for k,x in sorted(H.items()): w.writerow([k,'+'.join(sorted(x['e'])),x['r'],x['fam'],x['y'],int(x['full']),int(x['ai'])])
w=csv.writer(open('out/2026-12/files.csv','w',newline=''));w.writerow(['url','bytes','has_h1','has_summary_quote','h2_sections','links','markdown_links'])
for r in V: w.writerow([r['final'],r['bytes'],int(r['h1']),int(r['quote']),r['h2'],r['links'],r['md']])
gen=set()
print('own-domain sites w/ both npm+pypi',g(lambda x:own(x) and len(x['e'])==2))
print('cat',fin.cat)
