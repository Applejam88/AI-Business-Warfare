"""Check traceability and document coverage, without claiming game simulation."""
from pathlib import Path
import json,hashlib,re
ROOT=Path(__file__).resolve().parents[1]
load=lambda f:json.loads((ROOT/f).read_text(encoding='utf-8'))
cards=load('data/cards.json');audit=load('data/rules-audit.json');project=load('data/project.json')
assert audit['version']==project['version']
for f,digest in audit['source_hashes'].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==digest,('Audit needs renewed review after source change',f)
ids={c['id'] for c in cards}
assert {r['id'] for r in audit['card_reviews']}==ids
assert len({c['id'] for c in audit['cases']})==len(audit['cases'])
covered=set()
for c in audit['cases']:
 assert set(c['cards'])<=ids and c['setup'] and c['steps'] and c['expected'] and c['source']
 covered.update(c['cards'])
assert covered==ids,(ids-covered)
text=(ROOT/'html/index.html').read_text(encoding='utf-8')
embedded=json.loads(re.search(r'<script id="project-docs" type="application/json">(.*?)</script>',text,re.S)[1])
assert 'T38' in embedded['audit'] and '三項' in embedded['audit']
assert '完全無牌' in embedded['quick'] and '直到雙方決定' in embedded['quick']
assert '實際結束' in embedded['playtest']
print(f'PASS: {len(ids)} card reviews / {len(audit["cases"])} authored cases; all cards covered and source hashes current.')
print('PASS: audit, quick reference and blank records included in offline HTML.')
print('LIMIT: traceability checks only; not a game engine, real playtest or balance test.')
