"""Build data/world-universities.json: every university and research institute on Wikidata that has coordinates,
and data/links.json: the libraries and archives Wikidata records as part of each of them.

    python3 tools/world_universities.py [out]
    python3 tools/world_universities.py --links data/world-universities.json data/universities.json data/links.json

Places are instances of "university" (Q3918) or "research institute" (Q31855), or any of their subclasses. Wikidata is CC0.
Runs weekly in GitHub Actions (.github/workflows/world-universities.yml).
"""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date

# Closed, or no longer a place you can visit, though Wikidata does not say so yet (Om, 2026-12-10). Same list in all four walls.
CLOSED = {'Q7433553',    # Science Gallery Dublin, closed 2022
          'Q124618436'}  # Science Gallery Atlanta, now pop-ups only, no gallery

UA = {'User-Agent': 'wall-of-universities-data/1.0 (open data project)', 'Accept': 'application/sparql-results+json'}
ROOTS = ['Q3918', 'Q31855']  # university, research institute
# Matched against the Wikidata class label; order matters, first match wins. Mirrors NAMED in app.js.
KINDS = [('open', r'open university|distance'),
         ('research', r'research|laborator|observator|academy of sciences'),
         ('medicine', r'medic|health|nursing|pharma|dental|veterinar'),
         ('agri', r'agricult|forestr|horticult|fisher'),
         ('tech', r'technolog|technical|polytechn|engineering'),
         ('law', r'\blaw\b'),
         ('arts', r'\barts?\b|music|conservat|design|film|drama|theatre|architect'),
         ('religious', r'theolog|seminar|divinity|islamic|catholic|pontific|christian|bible|religious|buddhis'),
         ('public', r'public|state university|national university|federal|central university'),
         ('private', r'private')]
# Libraries (Q7075) and archives (Q166118) that are part of, or run by, a university.
LINK_ROOTS = {'Q7075': 'libraries', 'Q166118': 'archives'}


def sparql(query, tries=6):
    for attempt in range(tries):
        try:
            body = urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql', urllib.parse.urlencode({'query': query}).encode(), UA), timeout=120).read()
            return json.loads(body)['results']['bindings']
        except urllib.error.HTTPError as error:
            if error.code in (400, 500):  # 500 is usually a query timeout: the caller splits the batch
                raise
            print('retry', error, file=sys.stderr)
        except Exception as error:  # 429s, resets and client timeouts: back off
            print('retry', error, file=sys.stderr)
        time.sleep(10 * (attempt + 1))
    raise SystemExit('Wikidata did not answer')


def qid(uri):
    return uri.rsplit('/', 1)[1]


def kind_of(label):
    for kind, pattern in KINDS:
        if re.search(pattern, label or '', re.I):
            return kind
    return 'university'


def fetch(batch, classes, seen):
    """One query for a batch of classes; on a server timeout, split the batch in two and try each half."""
    try:
        rows = sparql(f'''SELECT ?a ?aLabel ?c ?coord ?countryLabel WHERE {{ VALUES ?c {{ {' '.join('wd:' + c for c in batch)} }}
          ?a wdt:P31 ?c ; wdt:P625 ?coord . FILTER NOT EXISTS {{ ?a wdt:P576|wdt:P3999 [] }} OPTIONAL {{ ?a wdt:P17 ?country }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fr,es,de,it,pt,ru,ja,zh,hi". }} }}''')
    except urllib.error.HTTPError:
        if len(batch) == 1:
            print('gave up on', batch[0], file=sys.stderr); return
        half = len(batch) // 2
        fetch(batch[:half], classes, seen); fetch(batch[half:], classes, seen); return
    for b in rows:
        point = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', b['coord']['value'])
        key = qid(b['a']['value'])
        name = b.get('aLabel', {}).get('value', key)
        if not point or key in seen or key in CLOSED or re.fullmatch(r'Q\d+', name):
            continue
        # 3 decimals is about 100 m, plenty for a world map, and keeps the file small.
        seen[key] = [name, round(float(point[2]), 3), round(float(point[1]), 3), b.get('countryLabel', {}).get('value', ''), key, kind_of(classes.get(qid(b['c']['value']), ''))]
    time.sleep(0.5)


def links(qids, out):
    """{university QID: [[QID, name, wall], ...]} for libraries and archives recorded as its part or run by it."""
    # The library and archive class trees, fetched once: a P279* path inside each batch query made the first run crawl.
    kinds = {}
    for root, wall in LINK_ROOTS.items():
        for b in sparql(f'SELECT ?c WHERE {{ ?c wdt:P279* wd:{root} }}'):
            kinds.setdefault(qid(b['c']['value']), wall)
    found = {}
    for i in range(0, len(qids), 300):
        try:
            rows = sparql(f'''SELECT DISTINCT ?u ?x ?c ?xLabel WHERE {{ VALUES ?u {{ {' '.join('wd:' + q for q in qids[i:i + 300])} }}
              {{ ?x wdt:P361|wdt:P749|wdt:P127|wdt:P137 ?u }} UNION {{ ?u wdt:P355|wdt:P527|wdt:P1830 ?x }}
              ?x wdt:P31 ?c . SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul". }} }}''')
        except urllib.error.HTTPError as error:
            print('links batch failed', i, error, file=sys.stderr); continue
        for b in rows:
            u, x, name, wall = qid(b['u']['value']), qid(b['x']['value']), b.get('xLabel', {}).get('value', ''), kinds.get(qid(b['c']['value']))
            if wall and not re.fullmatch(r'Q\d+', name) and [x, name, wall] not in found.setdefault(u, []):
                found[u].append([x, name, wall])
        time.sleep(0.3)
    found = {u: v for u, v in found.items() if v}
    json.dump({'source': 'Wikidata (CC0)', 'retrieved': date.today().isoformat(), 'links': found}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(sum(map(len, found.values())), 'libraries and archives linked to', len(found), 'places')


def link_only(world, wall, links_out):
    """Second step of the weekly job, after photos.py has given the hand-picked places their QIDs."""
    q = {w[4] for w in json.load(open(world))['universities']} | {a['wikidata'] for a in json.load(open(wall))['universities'] if a.get('wikidata')}
    links(sorted(q), links_out)


def main(out):
    seen = {}
    for root in ROOTS:
        classes = {qid(b['c']['value']): b.get('cLabel', {}).get('value', '') for b in sparql(
            f'SELECT ?c ?cLabel WHERE {{ ?c wdt:P279* wd:{root} . SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}')}
        # Specific classes first, so a place that is both "technical university" and "university" gets the more useful kind;
        # the root class itself holds the most items, so it gets a query of its own at the end.
        rest = [c for c in classes if c != root]
        for i in range(0, len(rest), 40):
            fetch(rest[i:i + 40], classes, seen)
        fetch([root], classes, seen)
    assert len(seen) > 5000, f'only {len(seen)} places: refusing to overwrite'
    json.dump({'source': 'Wikidata (CC0)', 'retrieved': date.today().isoformat(), 'count': len(seen), 'fields': ['name', 'lat', 'lon', 'country', 'wikidata', 'kind'],
               'universities': sorted(seen.values())}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(seen), 'universities and research institutes')


if __name__ == '__main__':
    assert [kind_of(x) for x in ('open university', 'research institute', 'medical university', 'technical university', 'public university', 'university')] == ['open', 'research', 'medicine', 'tech', 'public', 'university']
    if sys.argv[1:2] == ['--links']:
        link_only(*sys.argv[2:5])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else 'data/world-universities.json')
