import io,contextlib,subprocess,random,json,collections as C,urllib.parse as U,threading
from concurrent.futures import ThreadPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import dd
rep,H=dd.rep,dd.H
UA='ScriptXeno-research/1.0 (+https://scriptxeno.github.io/about/)'
T={}
for l in open('work/2026-12/links.tsv'):
    e,rank,p,k,u=l.rstrip('\n').split('\t');s=U.urlsplit(u);x=H.get(s.netloc.removeprefix('www.'))
    if not x or k not in('homepage','docs') or x['y']!='no' or x['fam'] in('npmjs.com','pypi.org'): continue
    seg=s.path.strip('/').split('/')[0]
    if seg and '.' not in seg and not seg.startswith(('~','@')): T.setdefault((s.netloc,f'{s.scheme}://{s.netloc}/{seg}/llms.txt'),set()).add((e,p))
    if x['fam']=='own domain': T.setdefault((s.netloc,f'{s.scheme}://{s.netloc}/docs/llms.txt'),set())
per=C.Counter();J=[]
for (h,u) in sorted(T):
    per[h]+=1
    if per[h]<=6 or h.endswith('github.io'): J.append((h,u))
random.Random(1).shuffle(J);print('requests',len(J))
def t(a):
    h,u=a;o=subprocess.run(['curl','-sL','-m','25','--max-filesize','20000000','-A',UA,'-w','\n%{http_code} %{content_type}',u],capture_output=True).stdout.decode('utf-8','replace')
    b,_,m=o.rpartition('\n');f=b.lstrip('\ufeff \n\r')[:300].lower()
    return h,u,m[:3],m[:3]=='200' and len(b)>20 and not f.startswith('<') and '<html' not in f and not f.startswith('user-agent')
with ThreadPoolExecutor(12) as ex: R=list(ex.map(t,J))
json.dump(R,open('out/2026-12/sub.json','w'))
print(C.Counter(r[2] for r in R));ok=[r for r in R if r[3]]
hs={r[0].removeprefix('www.') for r in ok};print('files',len(ok),'sites',len(hs),C.Counter(H[h]['fam'] for h in hs))
gp=[r for r in R if r[0].endswith('github.io')];print('github.io projects',len(gp),'found',sum(r[3] for r in gp),C.Counter(r[2] for r in gp))
for r in ok[:60]: print(r[1])
