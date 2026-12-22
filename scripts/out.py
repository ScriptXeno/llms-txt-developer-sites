import io,contextlib,json,csv,collections as C
with contextlib.redirect_stdout(io.StringIO()):
    import dd
H,A=dd.H,dd.A;R=json.load(open('out/2026-12/sub.json'))
sub=C.defaultdict(list)
for h,u,c,ok in R:
    if ok: sub[h.removeprefix('www.')].append(u)
def st(k,x): return 'root' if x['y']=='found' else 'folder' if k in sub else {'no':'no','blocked':'refused','noanswer':'no answer'}[x['y']]
for k,x in H.items(): x['s']=st(k,x)
own=lambda x:x['fam']=='own domain'
def g(n,f):
    v=C.Counter(x['s'] for x in H.values() if f(x));a=v['root']+v['folder']+v['no'];print(f"{n}: any {v['root']+v['folder']}/{a}={100*(v['root']+v['folder'])/a:.1f}% root {100*v['root']/a:.1f}% {dict(v)}")
g('all',lambda x:1);g('own',own);g('js.org',lambda x:x['fam']=='js.org')
for e in('npm','pypi'):
    g(e,lambda x:own(x) and e in x['e'])
    for t in('top 1,000','top 5,000','top 15,000'): g(e+' '+t,lambda x:own(x) and e in x['e'] and A.tier(min(q[0] for q in x['p'] if q[1]==e))==t)
g('both ecos',lambda x:own(x) and len(x['e'])==2)
w=csv.writer(open('out/2026-12/sites.csv','w',newline=''));w.writerow(['site','ecosystems','best_package_rank','host_type','llms_txt','folder_urls','llms_full_txt_at_root','robots_blocks_an_ai_bot'])
for k,x in sorted(H.items()): w.writerow([k,'+'.join(sorted(x['e'])),x['r'],x['fam'],x['s'],' '.join(sub.get(k,[])),int(x['full']),int(x['ai'])])
w=csv.writer(open('out/2026-12/github-pages-projects.csv','w',newline=''));w.writerow(['url','status','llms_txt'])
for h,u,c,ok in sorted(R):
    if h.endswith('github.io'): w.writerow([u,c,int(ok)])
for n in('eslint.org','tailwindcss.com','pnpm.io','playwright.dev','numpy.org','pandas.pydata.org','fastapi.tiangolo.com','huggingface.co','lodash.com','docs.astral.sh','babel.dev','typescriptlang.org','axios-http.com','jestjs.io','scikit-learn.org','docs.sqlalchemy.org','rxjs.dev'): print(n,H[n]['s'],sub.get(n))
