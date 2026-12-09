"""Build the self-contained review HTML and Markdown catalogs (stdlib only)."""
from pathlib import Path
import html
import json
import re

ROOT = Path(__file__).resolve().parents[1]
TYPE = {"event": "事件卡", "attack": "攻擊卡", "defense": "防禦卡", "role": "角色卡"}

def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def write(path, value):
    (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / path).write_text(value, encoding="utf-8")

def inline(text):
    text = html.escape(text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", text)

def markdown(text):
    """Small deterministic renderer for our authored Markdown, not arbitrary HTML."""
    lines = text.splitlines()
    out, i = [], 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            body = '<div class="table-wrap"><table><thead><tr>'
            body += ''.join(f'<th>{inline(c)}</th>' for c in rows[0]) + '</tr></thead><tbody>'
            body += ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in row) + '</tr>' for row in rows[1:])
            out.append(body + '</tbody></table></div>')
            continue
        heading = re.match(r"^(#{1,4})\s+(.+)$", line)
        if heading:
            n = min(len(heading[1]) + 1, 5)
            out.append(f'<h{n}>{inline(heading[2])}</h{n}>')
        elif line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append('<li>' + inline(lines[i].strip()[2:]) + '</li>')
                i += 1
            out.append('<ul>' + ''.join(items) + '</ul>')
            continue
        elif re.match(r"^\d+\. ", line):
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i].strip()):
                items.append('<li>' + inline(re.sub(r"^\d+\. ", "", lines[i].strip())) + '</li>')
                i += 1
            out.append('<ol>' + ''.join(items) + '</ol>')
            continue
        else:
            out.append('<p>' + inline(line) + '</p>')
        i += 1
    return '\n'.join(out)

def main():
    project = read_json('data/project.json')
    cards = read_json('data/cards.json')
    sources = read_json('data/sources.json')
    lookup = {s['id']: s for s in sources}
    shared = [c for c in cards if c['type'] != 'role']
    roles = [c for c in cards if c['type'] == 'role']
    catalog = ['# 共用牌清單與說明書', '', f"版本 {project['version']}；數值及卡片設計仍依審閱紀錄處理。每種 3 張，共 72 張。售價只在自己回合末處理超額手牌時取得。", '', '| 編號 | 卡名 | 類別 | 張數 | 售價 | 效果摘要 |', '|---|---|---|---|---|---|']
    for c in shared:
        catalog.append(f"| {c['id']} | {c['name']} | {TYPE[c['type']]} | {c['copies']} | {c['sale']} | {c['effect']} |")
    for c in shared:
        catalog += ['', f"## {c['id']} {c['name']}", '', f"類別：{TYPE[c['type']]}；數量：{c['copies']}；售價：{c['sale']}；強度級距：{c['strength']}/4（設計標記，非已驗證強弱）。", '', f"時機：{c['timing']}。", '', f"目標：{c['target']}。成本：{c['cost']}。", '', c['effect'], '', f"結算：{c['resolution']}", '', f"防禦：{c['defense']}。", '', '來源：' + ('；'.join(f"[{sid} {lookup[sid]['title']}]({lookup[sid]['url']})" for sid in c['sources']) if c['sources'] else '通用虛構情境，沒有指向真實公司。'), '', f"插畫構想：{c['art']}", '', f"試玩觀察：{c['risk']}"]
    write('notes/02-card-catalog.md', '\n'.join(catalog) + '\n')
    role_doc = ['# 模型候選與角色技能', '', '主動技能依各卡時機於自己的主要行動前或後使用；本回合或整局遊戲已結束時不能使用。暫停回合不能使用主動技能，刷新紀錄不代表解除暫停。', '', '四個陣營各兩個候選，共 8 張角色卡，均待使用者挑選。先用有官方發布資料的 2024～2025 歷史知名模型建立第一批；不是最新模型或 API 在役清單，可在審閱時替換。技能為原創遊戲機制，不是模型效能排名。', '', '| 編號 | 陣營 | 模型候選 | 技能 | 類型 |', '|---|---|---|---|---|']
    for c in roles:
        role_doc.append(f"| {c['id']} | {c['faction']} | {c['name']} | {c['skill_name']} | {'主動' if c['skill_type'] == 'active' else '被動'} |")
    for c in roles:
        role_doc += ['', f"## {c['id']} {c['name']}／{c['faction']}", '', f"技能：{c['skill_name']}（{'主動' if c['skill_type'] == 'active' else '被動'}）。", '', f"時機：{c['timing']}。成本：{c['cost']}。", '', c['effect'], '', f"結算：{c['resolution']}", '', f"靈感界線：{c['basis']}", '', '官方發布：' + '；'.join(f"[{lookup[sid]['title']}]({lookup[sid]['url']})" for sid in c['sources']), '', f"造型構想：{c['art']}", '', f"試玩觀察：{c['risk']}"]
    write('notes/03-roles.md', '\n'.join(role_doc) + '\n')
    if not (ROOT / 'notes/checks.json').exists():
        checks = {'project': project['slug'], 'version': project['review_version'], 'updated_at': None, 'sections': {key: {'status': 'pending', 'comment': ''} for key in ['rules', 'compensation', 'roles']}, 'items': {c['id']: {'status': 'pending', 'comment': ''} for c in cards}}
        write('notes/checks.json', json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
    docs = {}
    for key, filename in [('rules', '01-rules.md'), ('catalog', '02-card-catalog.md'), ('roles', '03-roles.md'), ('rights', '04-rights-and-sources.md'), ('visual', '05-visual-and-print.md'), ('review', '06-review.md'), ('playtest', '07-playtest.md'), ('production', '10-production-plan.md'), ('audit', '13-rules-audit.md'), ('quick', '14-quick-reference.md')]:
        docs[key] = markdown((ROOT / 'notes' / filename).read_text(encoding='utf-8'))
    payload = {'project': project, 'cards': cards, 'sources': sources, 'checks': read_json('notes/checks.json')}
    import base64, io
    from PIL import Image
    def uri(path):
        buf=io.BytesIO()
        Image.open(path).convert('RGB').save(buf,format='JPEG',quality=95,subsampling=0,optimize=True)
        return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode('ascii')
    sample=ROOT/'scratch/sample-layout-v3'
    production=read_json('data/production.json')
    fronts={item['id']:uri(ROOT/item['front_path']) for item in production['items']}
    assert len(fronts)==32
    payload['art']={'fronts':fronts,'backs':{key:uri(sample/f'{key}-back.png') for key in ['role','shared']}}
    safe_json = json.dumps(payload, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    docs_json = json.dumps(docs, ensure_ascii=False).replace('<', '\\u003c')
    template = (ROOT / 'html/app.template.html').read_text(encoding='utf-8')
    write('html/index.html', template.replace('@@DATA@@', safe_json).replace('@@DOCS@@', docs_json).replace('@@VERSION@@', project['version']))
    print(f"Built: {len(cards)} designs / {sum(c['copies'] for c in cards)} physical cards; self-contained html/index.html")

if __name__ == '__main__':
    main()
