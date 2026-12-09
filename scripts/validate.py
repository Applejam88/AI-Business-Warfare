"""Meaningful consistency checks for the deck, review records and offline artifact."""
from pathlib import Path
from collections import Counter
import json
import re
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]

def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.remote = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag in ('script', 'img', 'iframe', 'link'):
            value = attrs.get('src', attrs.get('href', ''))
            if value.startswith(('http:', 'https:', '//')):
                self.remote.append(value)

def main():
    cards, sources, project = load('data/cards.json'), load('data/sources.json'), load('data/project.json')
    assert len(cards) == 32 and len({c['id'] for c in cards}) == 32
    expected = {'event': 12, 'attack': 8, 'defense': 4, 'role': 8}
    assert Counter(c['type'] for c in cards) == expected
    assert sum(c['copies'] for c in cards if c['type'] != 'role') == 72
    assert sum(c['copies'] for c in cards) == 80
    ids = {s['id'] for s in sources}
    assert len(ids) == len(sources)
    for c in cards:
        assert c.get('card_body', '').strip() and c.get('card_text', '').strip(), (c['id'], 'Missing on-card effect')
        assert all(isinstance(c.get(k), str) and c[k].strip() for k in ['id', 'name', 'effect', 'timing', 'target', 'resolution', 'defense', 'art', 'risk', 'status'])
        assert c['status'] in ('pending', 'approved', 'revise')
        assert set(c['sources']) <= ids
        assert c['origin'] == 'fiction' or c['sources']
        assert c['cost'] >= 0
        if c['type'] == 'role':
            assert c['copies'] == 1 and c['sale'] is None and c['faction'] in project['factions']
            assert c['skill_type'] in ('active', 'passive')
        else:
            assert c['copies'] == 3 and c['sale'] in project['sale_values'] and 1 <= c['strength'] <= 4
    assert Counter(c['faction'] for c in cards if c['type'] == 'role') == {f: 2 for f in project['factions']}
    for n in project['players']:
        sizes = [n // 4 + (i < n % 4) for i in range(4)]
        assert sum(sizes) == n and max(sizes) - min(sizes) <= 1 and max(sizes) <= 2
        bonus = [project['solo_bonus'] if n in project['solo_bonus_players'] and size == 1 else 0 for size in sizes]
        assert n not in (4, 8) or not any(bonus)
    checks = load('notes/checks.json')
    production = load('data/production.json')
    assert production['version'] == project['version']
    assert {x['id'] for x in production['items'] if x['on_card']} == {c['id'] for c in cards}
    assert checks['project'] == project['slug'] and checks['version'] == project['review_version']
    assert set(checks['items']) == {c['id'] for c in cards}
    assert set(checks['sections']) == {'rules', 'compensation', 'roles'}
    assert all(r['status'] in ('pending', 'approved', 'revise') for r in list(checks['items'].values()) + list(checks['sections'].values()))
    source = (ROOT / 'html/index.html').read_text(encoding='utf-8')
    assert '@@DATA@@' not in source and '@@DOCS@@' not in source
    parser = Parser()
    parser.feed(source)
    assert len(parser.ids) == len(set(parser.ids)), 'Duplicate HTML IDs'
    assert not parser.remote, 'Offline artifact has remote dependencies'
    assert not re.search(r'\bfetch\s*\(', source)
    embedded = re.search(r'<script id="project-data" type="application/json">(.*?)</script>', source, re.S)
    assert json.loads(embedded[1])['cards'] == cards
    assert 'grid-template-columns:repeat(3,63mm)' in source and 'height:88mm' in source
    for c in cards:
        catalog = ROOT / 'notes' / ('03-roles.md' if c['type'] == 'role' else '02-card-catalog.md')
        assert c['id'] in catalog.read_text(encoding='utf-8')
    if project['stage'] == 'content_review':
        assert not list((ROOT / 'png').glob('*.png')), 'Stage 1 must not claim final art'
    print('PASS: 32 unique designs, 72 shared + 8 roles, complete sources and review IDs.')
    print('PASS: 4–8 player allocation / solo bonus, role counts, sale tiers and costs.')
    print('PASS: standalone offline HTML, unique IDs, embedded data matches source, print dimensions.')
    print('LIMIT: no human playtest, art approval, commercial clearance or physical print check yet.')

if __name__ == '__main__':
    main()
