# Facts on the site against their sources, for the Monday check (network,
# slow: not in check.sh). Roadmap: every quote in a "rm-ev" box must be on its
# source word for word (PDFs read with pdftotext). Sample report: no deadline
# past and still shown open; every deadline date written on its source.
# Exit code 1 if anything is off. Pages that build their text with JavaScript
# can miss a quote here: open those in a browser before calling it wrong.
# Born 30 Nov 2026: Festhome had changed 2200 to 2300 and only a hand check saw it.
# Run: python3 tests/sources.py
import datetime, hashlib, html, json, os, re, subprocess, sys, tempfile, unicodedata

ROOT = os.path.join(os.path.dirname(__file__), '..')
CACHE = os.path.join(tempfile.gettempdir(), 'oneciak-sources'); os.makedirs(CACHE, exist_ok=True)
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15'
MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']
MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']

def norm(t):
    t = unicodedata.normalize('NFKC', html.unescape(t))
    for a, b in (('’', "'"), ('‘', "'"), ('“', '"'), ('”', '"'), (' ', ' '), ('‐', '-'), ('‑', '-')):
        t = t.replace(a, b)
    t = re.sub(r'-\s*\n\s*', '', t)
    return re.sub(r'\s+', ' ', t).strip().lower()

def fetch(url):
    f = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest())
    for _ in range(4):
        if os.path.exists(f) and os.path.getsize(f) > 500: break
        subprocess.run(['curl', '-s', '-L', '--max-time', '120', '-A', UA, '-o', f, url])
    if not os.path.exists(f): return ''
    raw = open(f, 'rb').read()
    if raw[:4] == b'%PDF':
        return subprocess.run(['pdftotext', '-layout', f, '-'], capture_output=True, text=True).stdout
    return re.sub(r'<[^>]+>', ' ', raw.decode('utf8', 'ignore'))

bad = 0
# 1. roadmap quotes
rm = open(os.path.join(ROOT, 'roadmap/index.html')).read()
found = 0
for b in re.findall(r'<blockquote class="rm-ev">(.*?)</blockquote>', rm, re.S):
    url = html.unescape(re.search(r'href="([^"]+)"', b).group(1)); page = norm(fetch(url))
    for q in re.findall(r'&ldquo;(.*?)&rdquo;', b):
        if norm(q) in page or norm(q).rstrip('.') in page: found += 1
        else: bad += 1; print('ROADMAP, citazione non trovata:', html.unescape(q)[:100], '\n   fonte', url)
print('roadmap: citazioni trovate parola per parola', found)

# 2. sample report deadlines
h = open(os.path.join(ROOT, 'index.html')).read()
sample = json.loads(re.search(r'var sample = (\{.*?\});\n', h).group(1))
today = datetime.date.today()
def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
dates = 0
for o in walk(sample):
    dl, src = str(o.get('deadline') or ''), o.get('source') or o.get('url')
    if not dl or not src: continue
    name = (o.get('name') or o.get('festival') or '')[:60]
    page = norm(fetch(src))
    for d, mo, y in re.findall(r'\b(\d{1,2}) (' + '|'.join(m.title() for m in MONTHS) + r') (\d{4})', dl):
        n, m = int(d), MONTHS.index(mo.lower()) + 1
        if not re.match(r'(?i)closed', dl) and datetime.date(int(y), m, n) < today:
            bad += 1; print('ESEMPIO, scadenza passata data come aperta:', name, '|', dl)
        forms = [f'{n} {mo.lower()} {y}', f'{n} {mo.lower()}', f'{mo.lower()} {n}', f'{n:02d}.{m:02d}.{y}', f'{n}/{m}/{y}', f'{n:02d}/{m:02d}/{y}', f'{y}-{m:02d}-{n:02d}', f'{n} {MESI[m-1]}']
        if any(x in page for x in forms): dates += 1
        else: bad += 1; print('ESEMPIO, data non trovata sulla fonte:', name, '|', dl[:60], '\n   fonte', src)
print('report di esempio: date trovate sulla fonte', dates)
print('FONTI A POSTO' if not bad else f'{bad} DA GUARDARE (a mano se la pagina usa JavaScript)')
sys.exit(1 if bad else 0)
