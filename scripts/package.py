"""Create a reproducible, path-safe project archive; no identity streams included."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json

ROOT = Path(__file__).resolve().parents[1]
project = json.loads((ROOT/'data/project.json').read_text(encoding='utf-8'))
target = ROOT.parent / f"ai-faction-card-agent-v{project['version']}.zip"
files = [p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'scratch' not in p.parts]
sample = ROOT/'scratch'/f"sample-layout-{project['sample_layout_version']}"
files += [p for p in sample.rglob('*') if p.is_file() and '_working' not in p.parts and '__pycache__' not in p.parts]
for name in project.get('active_batches', []):
    batch = ROOT/'scratch'/name
    files += [p for p in batch.rglob('*') if p.is_file() and '_working' not in p.parts and '__pycache__' not in p.parts]
if project.get('complete_deck_dir'):
    complete = ROOT/'scratch'/project['complete_deck_dir']
    files += [p for p in complete.rglob('*') if p.is_file() and '_working' not in p.parts]
files = sorted(files)
with ZipFile(target, 'w', ZIP_DEFLATED) as archive:
    for item in files:
        archive.write(item, (Path(ROOT.name) / item.relative_to(ROOT)).as_posix())
with ZipFile(target) as archive:
    assert archive.testzip() is None
    assert all(not p.startswith('/') and '..' not in Path(p).parts for p in archive.namelist())
print(f'Created {target.name}: {len(files)} files, {target.stat().st_size} bytes')
