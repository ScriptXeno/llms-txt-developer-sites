"""sx-pkg-web frame. Usage: frame.py YYYY-MM. Reads the package metadata the two health studies cached (that month's
wave cache when it exists, else the baseline) and writes:
  work/YYYY-MM/links.tsv   ecosystem, rank, package, kind, url (one row per link in the metadata)
  work/YYYY-MM/bNN         URLs to crawl, 2,000 a batch: every non-code-host link, plus /llms.txt and /llms-full.txt on
                           every homepage and docs host."""
import glob, json, os, re, sys, urllib.parse

CODE_HOSTS = {'github.com', 'www.github.com', 'gitlab.com', 'bitbucket.org', 'codeberg.org', 'gist.github.com'}


def kind_of(key):
    k = key.lower()
    for kind, pat in (('docs', r'doc|manual|guide|tutorial|reference|api'), ('changelog', r'change|release|history|news|what'),
                      ('issues', r'issue|bug|tracker|support'), ('repo', r'source|repo|code|git|download'),
                      ('homepage', r'home|website|web|url|site|project'), ('funding', r'fund|sponsor|donat|tidelift')):
        if re.search(pat, k): return kind
    return 'other'


def norm(u):
    if not isinstance(u, str): return None
    u = u.strip()
    u = re.sub(r'^git\+', '', u); u = re.sub(r'^git://', 'https://', u)
    u = re.sub(r'^(ssh://)?git@([^:/]+)[:/]', r'https://\2/', u)
    m = re.match(r'^(github|gitlab|bitbucket):([\w.-]+/[\w.-]+)$', u)
    if m: u = f'https://{m[1]}.{"org" if m[1] == "bitbucket" else "com"}/{m[2]}'
    if re.match(r'^[\w.-]+/[\w.-]+$', u): u = 'https://github.com/' + u  # npm shorthand "user/repo"
    if not re.match(r'^https?://[^/\s]+', u): return None
    p = urllib.parse.urlsplit(u)
    path = re.sub(r'\.git$', '', p.path) if p.netloc.lower() in CODE_HOSTS else p.path
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), path, p.query, ''))


def cache(study, month):
    w = f'../{study}/waves/{month}/cache'
    return w if os.path.isdir(w) else f'../{study}/cache'


def links(month):
    out = []
    c = cache('sx-pypi-health', month)
    rank = {r['project'].lower(): i + 1 for i, r in enumerate(json.load(open(f'{c}/top.json'))['rows'])}
    for f in glob.glob(f'{c}/json/*.json'):
        d = json.load(open(f)); info = d.get('info') or {}; name = (info.get('name') or os.path.basename(f)[:-5]).lower()
        for key, u in (info.get('project_urls') or {}).items():
            u = norm(u)
            if u: out.append(('pypi', rank.get(name, ''), name, kind_of(key), u))
    c = cache('sx-npm-health', month)
    rank = {r['name']: i + 1 for i, r in enumerate(json.load(open(f'{c}/top.json'))['rows'])}
    for f in glob.glob(f'{c}/latest/*.json'):
        m = json.load(open(f)); name = os.path.basename(f)[:-5].replace('__', '/')
        for kind, key in (('homepage', 'homepage'), ('repo', 'repo'), ('issues', 'bugs')):
            u = norm(m.get(key))
            if u: out.append(('npm', rank.get(name, ''), name, kind, u))
    return out


if __name__ == '__main__':
    assert norm('git+https://github.com/a/b.git') == 'https://github.com/a/b'
    assert norm('git@github.com:a/b.git') == 'https://github.com/a/b'
    assert norm('github:a/b') == 'https://github.com/a/b' and norm('a/b') == 'https://github.com/a/b'
    assert norm('https://Docs.Example.org/x#y') == 'https://docs.example.org/x' and norm('mailto:x@y') is None
    assert kind_of('Documentation') == 'docs' and kind_of('Bug Tracker') == 'issues' and kind_of('Homepage') == 'homepage'
    month = sys.argv[1]; d = f'work/{month}'
    if os.path.isdir(d): raise SystemExit(0)
    rows = links(month)
    if len(rows) < 10000: raise SystemExit(f'only {len(rows)} links read')
    crawl = {u for e, r, p, k, u in rows if urllib.parse.urlsplit(u).netloc not in CODE_HOSTS}
    hosts = {urllib.parse.urlsplit(u)[:2] for e, r, p, k, u in rows if k in ('homepage', 'docs') and urllib.parse.urlsplit(u).netloc not in CODE_HOSTS}
    crawl |= {f'{s}://{h}/{f}' for s, h in hosts for f in ('llms.txt', 'llms-full.txt')}
    os.makedirs(d)
    with open(f'{d}/links.tsv', 'w') as fh:
        for r in rows: fh.write('\t'.join(map(str, r)) + '\n')
    urls = sorted(crawl)
    for i in range(0, len(urls), 2000): open(f'{d}/b{i // 2000:03d}', 'w').write('\n'.join(urls[i:i + 2000]) + '\n')
    print(len(rows), 'links,', len(urls), 'URLs to crawl,', len(hosts), 'homepage/docs hosts')
