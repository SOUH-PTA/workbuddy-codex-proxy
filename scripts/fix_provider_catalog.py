"""Fix the WorkBuddy provider's model catalog in cc-switch and refresh codex's.

cc-switch regenerates `~/.codex/cc-switch-model-catalog.json` from the *current*
provider whenever it starts or switches. Codex only accepts the effort levels
none|minimal|low|medium|high|xhigh, so `max` must be filtered out of the
provider catalog too — otherwise switching to WorkBuddy in the GUI breaks codex.
"""
import json
import os
import shutil
import sqlite3
import time
import urllib.request

HOME = os.path.expanduser('~')
DB = os.path.join(HOME, '.cc-switch', 'cc-switch.db')
CATALOG = os.path.join(HOME, '.codex', 'cc-switch-model-catalog.json')
ALLOWED = {'none', 'minimal', 'low', 'medium', 'high', 'xhigh'}

stamp = time.strftime('%Y%m%d-%H%M%S')

# ------------------------------------------------------------------ db fix
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row

rows = c.execute(
    "select id, name, settings_config from providers "
    "where app_type='codex' and name like '%WorkBuddy%'"
).fetchall()

for r in rows:
    sc = json.loads(r['settings_config'])
    models = sc.get('modelCatalog', {}).get('models', [])
    changed = 0
    for m in models:
        levels = m.get('supportedReasoningLevels') or []
        kept = [lv for lv in levels if lv.get('effort') in ALLOWED]
        if kept != levels:
            m['supportedReasoningLevels'] = kept or [
                {'effort': 'high', 'description': 'high'}]
            changed += 1
    if changed:
        shutil.copy2(DB, DB + f'.bak-{stamp}')
        c.execute('update providers set settings_config=? where id=?',
                  (json.dumps(sc, ensure_ascii=False), r['id']))
        print(f'{r["name"]}: filtered {changed} models')
c.commit()
c.close()

# -------------------------------------------------- rebuild the codex catalog
with urllib.request.urlopen('http://127.0.0.1:8787/v1/models', timeout=30) as resp:
    remote = json.loads(resp.read().decode('utf-8'))

shutil.copy2(CATALOG, CATALOG + f'.bak-{stamp}')
cat = json.load(open(CATALOG, encoding='utf-8'))
models = cat.get('models', [])

template = next((m for m in models if m.get('slug') == 'kimi-k2.6'), None)
if template is None:
    raise SystemExit('kimi template missing from catalog')

import copy
existing = {m.get('slug') for m in models}
added = 0
for m in remote.get('models', []):
    mid = m.get('id')
    if not mid or mid == 'auto' or mid in existing:
        continue
    e = copy.deepcopy(template)
    e['slug'] = mid
    e['display_name'] = m.get('display_name') or mid
    e['description'] = f"WorkBuddy 内置模型 · {m.get('display_name') or mid}"
    ctx = m.get('context_window') or 256000
    e['context_window'] = ctx
    e['max_context_window'] = ctx
    levels = [lv for lv in (m.get('supported_reasoning_levels') or [])
              if lv.get('effort') in ALLOWED]
    if levels:
        e['supported_reasoning_levels'] = levels
    models.append(e)
    existing.add(mid)
    added += 1

cat['models'] = models
with open(CATALOG, 'w', encoding='utf-8') as f:
    json.dump(cat, f, ensure_ascii=False, indent=2)

print(f'codex catalog: added {added}, total {len(models)}')
print('slugs:', [m.get('slug') for m in models])
