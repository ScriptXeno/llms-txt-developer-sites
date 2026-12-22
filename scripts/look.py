import json,subprocess,re,csv,collections as C,urllib.parse as U,os,sys
from concurrent.futures import ThreadPoolExecutor
import rep
UA='ScriptXeno-research/1.0 (+https://scriptxeno.github.io/about/)'
os.makedirs('work/llms',exist_ok=True)
def get(i,u):
    p=f'work/llms/{i}.txt'
    o=subprocess.run(['curl','-sL','-m','30','--max-filesize','20000000','--compressed','-A',UA,'-o',p,'-w','%{http_code}\t%{content_type}\t%{url_effective}',u],capture_output=True,text=True).stdout.split('\t')
    t=open(p,encoding='utf-8',errors='replace').read() if os.path.exists(p) else ''
    first=next((l.strip() for l in t.splitlines() if l.strip()),'')
    return dict(url=u,code=o[0],type=o[1] if len(o)>1 else '',final=o[2] if len(o)>2 else '',bytes=len(t.encode()),h1=bool(re.match(r'^\ufeff?#\s',first)),quote=bool(re.search(r'^>\s',t,re.M)),h2=len(re.findall(r'^##\s',t,re.M)),links=len(re.findall(r'\]\(',t)),md=len(re.findall(r'\]\([^)]*\.mdx?[)#?]',t)),html='<html' in t[:2000].lower(),first=first[:90],head=t[:600])
us=[f'{s}://{h}/llms.txt' for (s,h),d in rep.hosts.items() if d['y']=='found']
with ThreadPoolExecutor(8) as ex: R=list(ex.map(lambda a:get(*a),enumerate(us)))
json.dump(R,open('out/2026-12/llms.json','w'))
def dl(u):
    r=[]
    for m in('-I','-s'):
        r.append(subprocess.run(['curl','-sL','-m','30','-A',UA,'-o','/dev/null','-w','%{http_code} %{exitcode}',u]+([m] if m=='-I' else []),capture_output=True,text=True).stdout)
    return u,r
D=list(rep.dead)
with ThreadPoolExecutor(6) as ex: S=dict(ex.map(dl,D))
json.dump(S,open('out/2026-12/dead-retest.json','w'))
print('dead second test',C.Counter(v[1] for v in S.values()).most_common(20))
ok=[r for r in R if r['code']=='200' and not r['html']]
print(len(R),'ok',len(ok),C.Counter(r['code'] for r in R),'h1',sum(r['h1'] for r in ok),'h1+links',sum(r['h1'] and r['links']>0 for r in ok),'nolinks',sum(r['links']==0 for r in ok),'mdlinks',sum(r['md']>0 for r in ok),'quote',sum(r['quote'] for r in ok))
b=sorted(r['bytes'] for r in ok);n=len(b);print('bytes',b[0],b[n//4],b[n//2],b[3*n//4],b[-1],'over 100KB',sum(x>1e5 for x in b))
l=sorted(r['links'] for r in ok);print('links med',l[n//2],l[3*n//4],l[-1])
print('final host moved',sum(U.urlsplit(r['url']).netloc.removeprefix('www.')!=U.urlsplit(r['final']).netloc.removeprefix('www.') for r in ok),'distinct final',len({r['final'] for r in ok}))
for r in ok:
    if not r['h1']: print('NOH1',r['url'],r['bytes'],repr(r['first'][:70]))
