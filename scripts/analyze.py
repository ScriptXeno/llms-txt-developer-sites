"""sx-pkg-web analysis. Usage: analyze.py YYYY-MM. Writes out/YYYY-MM/summary.txt, linkrot.csv (ecosystem x kind x tier),
ai.csv (per ecosystem) and handcheck-YYYY-MM.csv (seeded: 30 dead links, 30 llms.txt found, 30 llms.txt not found; fill
`ok` by eye in a browser, pass mark 27 of 30 each; any rule change means a fresh draw with seed + 1).
Link states: alive (2xx after redirects), parked (domain-sale title), gone (DNS or connection failure), error (4xx/5xx),
blocked (robots, 401/403/429/503: reported apart, never counted dead). llms.txt counts only a 200 answer of type Text, so an
HTML page served for every path (a single-page app's fallback) is not a hit."""
import collections, csv, glob, os, random, re, statistics, sys, urllib.parse

csv.field_size_limit(1 << 24)
PARKED = re.compile(r'domain (is )?for sale|buy this domain|this domain (may be|is) for sale|parked (free|domain)|hugedomains|'
                    r'sedo|dan\.com|afternic|domain has expired|website expired|account suspended', re.I)  # same rule as sx-selfhosted

CODE_HOSTS = {'github.com', 'www.github.com', 'gitlab.com', 'bitbucket.org', 'codeberg.org', 'gist.github.com'}
DEAD = ('gone', 'error', 'parked')


def tier(r):
    r = int(r) if str(r).isdigit() else 99999
    return 'top 1,000' if r <= 1000 else 'top 5,000' if r <= 5000 else 'top 15,000'


def main(month):
    rows = {}
    for f in glob.glob(f'crawl/{month}/b*/internal.csv'):
        for r in csv.DictReader(open(f, encoding='utf-8', errors='replace')): rows[r['Address']] = r
    robots = {}
    for f in glob.glob(f'crawl/{month}/b*/robots.csv'):
        for r in csv.DictReader(open(f, encoding='utf-8', errors='replace')): robots[r['host']] = r

    def final(u, hops=0):
        r = rows.get(u)
        if r is None: return None
        c = int(r['Status Code'] or 0)
        if 300 <= c < 400 and r['Redirect URL'] in rows and hops < 5: return final(r['Redirect URL'], hops + 1)
        return r

    def state(u):
        r = final(u)
        if r is None: return 'not crawled'
        c = int(r['Status Code'] or 0)
        if c == 0: return 'blocked' if 'robots' in r['Status'].lower() else 'gone'
        if c in (401, 403, 429, 503): return 'blocked'
        if 300 <= c < 400: return 'redirect off-list'
        if c >= 400: return 'error'
        return 'parked' if PARKED.search(r['Title 1'] or '') else 'alive'

    links = [l.rstrip('\n').split('\t') for l in open(f'work/{month}/links.tsv')]
    os.makedirs(f'out/{month}', exist_ok=True)
    cell = collections.defaultdict(collections.Counter); pkg_dead = collections.defaultdict(bool); pkgs = set()
    code = collections.Counter(); http = collections.Counter(); total = collections.Counter()
    for e, rank, p, k, u in links:
        host = urllib.parse.urlsplit(u).netloc; pkgs.add((e, p)); total[e] += 1
        if host in CODE_HOSTS: code[(e, k)] += 1; continue
        http[e] += u.startswith('http://')
        s = state(u); cell[(e, k, tier(rank))][s] += 1
        if s in DEAD: pkg_dead[(e, p)] = True
    with open(f'out/{month}/linkrot.csv', 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['ecosystem', 'kind', 'tier', 'links', 'dead_share', 'blocked_share', 'parked', 'gone', 'error'])
        for (e, k, t), c in sorted(cell.items()):
            n = sum(c.values())
            if n < 30: continue
            w.writerow([e, k, t, n, f'{sum(c[s] for s in DEAD) / n:.3f}', f'{c["blocked"] / n:.3f}', c['parked'], c['gone'], c['error']])
    L = [f'sx-pkg-web {month}: {len(links)} metadata links of {len(pkgs)} packages (top 15,000 PyPI and npm)']
    for e in ('pypi', 'npm'):
        ce = collections.Counter()
        for (e2, k, t), c in cell.items():
            if e2 == e: ce.update(c)
        n = sum(ce.values()); np_ = sum(1 for (e2, p) in pkgs if e2 == e)
        L.append(f'{e}: {total[e]} links, {sum(v for (e2, k), v in code.items() if e2 == e)} on code hosts (not crawled); of {n} crawled: '
                 f'dead {sum(ce[s] for s in DEAD)} ({100 * sum(ce[s] for s in DEAD) / max(n, 1):.1f}%: parked {ce["parked"]}, gone {ce["gone"]}, '
                 f'error {ce["error"]}), blocked {ce["blocked"]}; plain http links {http[e]}; packages with at least one dead link '
                 f'{sum(1 for (e2, p), v in pkg_dead.items() if e2 == e and v)} of {np_}')
        hp = sum(v for (e2, k), v in code.items() if e2 == e and k == 'homepage')
        L.append(f'{e}: homepage links that point at a code host {hp}')
    hosts = {}
    for e, rank, p, k, u in links:
        s = urllib.parse.urlsplit(u)
        if k in ('homepage', 'docs') and s.netloc not in CODE_HOSTS: hosts.setdefault((s.scheme, s.netloc), set()).add(e)
    with open(f'out/{month}/ai.csv', 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['ecosystem', 'hosts', 'llms_txt', 'llms_full_txt', 'robots_blocks_an_ai_bot', 'robots_lists_sitemap',
                                        'median_html_kb', 'median_response_ms'])
        for e in ('pypi', 'npm', 'both'):
            hs = [h for h, es in hosts.items() if e == 'both' or e in es]
            def txt(sch, h, f):
                r = rows.get(f'{sch}://{h}/{f}'); r = final(f'{sch}://{h}/{f}') if r else None
                return bool(r) and r['Status Code'] == '200' and r['Type'] == 'Text'
            lt = sum(txt(s, h, 'llms.txt') for s, h in hs); lf = sum(txt(s, h, 'llms-full.txt') for s, h in hs)
            ai = sum(1 for s, h in hs if (robots.get(h) or {}).get('ai_bots_blocked'))
            sm = sum(1 for s, h in hs if (robots.get(h) or {}).get('sitemaps'))
            pages = [final(u) for e2, rank, p, k, u in links if (e == 'both' or e2 == e) and k in ('homepage', 'docs') and u in rows]
            ok = [r for r in pages if r and r['Status Code'] == '200' and r['Type'] == 'HTML']
            kb = statistics.median(int(r['Size (Bytes)'] or 0) / 1024 for r in ok) if ok else ''
            ms = statistics.median(int(r['Response Time (ms)'] or 0) for r in ok) if ok else ''
            w.writerow([e, len(hs), lt, lf, ai, sm, f'{kb:.0f}' if kb != '' else '', ms])
            L.append(f'AI readiness ({e}, {len(hs)} homepage/docs hosts): llms.txt {lt}, llms-full.txt {lf}, robots.txt blocks an AI crawler {ai}, robots lists a sitemap {sm}')
    open(f'out/{month}/summary.txt', 'w').write('\n'.join(L) + '\n')
    hc = f'handcheck-{month}.csv'
    if not os.path.exists(hc):
        rnd = random.Random(int(month.replace('-', '')))
        dead = sorted({u for e, r, p, k, u in links if urllib.parse.urlsplit(u).netloc not in CODE_HOSTS and state(u) in DEAD})
        found = sorted(u for u in rows if u.endswith('/llms.txt') and final(u) and final(u)['Status Code'] == '200' and final(u)['Type'] == 'Text')
        miss = sorted(u for u in rows if u.endswith('/llms.txt') and u not in found)
        with open(hc, 'w', newline='') as fh:
            w = csv.writer(fh); w.writerow(['kind', 'url', 'our_state', 'ok'])
            for u in rnd.sample(dead, min(30, len(dead))): w.writerow(['dead link', u, state(u), ''])
            for u in rnd.sample(found, min(30, len(found))): w.writerow(['llms.txt found', u, 'found', ''])
            for u in rnd.sample(miss, min(30, len(miss))): w.writerow(['llms.txt not found', u, state(u), ''])
    print('\n'.join(L))


if __name__ == '__main__':
    assert tier('7') == 'top 1,000' and tier('') == 'top 15,000' and tier(4000) == 'top 5,000'
    main(sys.argv[1])
