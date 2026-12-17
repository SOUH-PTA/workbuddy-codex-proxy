"""Rebuild the codex model catalog with WorkBuddy models.

Codex 0.137 validates catalog entries strictly (base_instructions required),
so each WorkBuddy entry is cloned from the known-good Kimi entry and only
model-specific fields are overridden.
"""
import copy
import json
import os
import shutil
import time
import urllib.request

HOME = os.path.expanduser('~')
CATALOG = os.path.join(HOME, '.codex', 'cc-switch-model-catalog.json')
BASE_URL = 'http://127.0.0.1:8787/v1'

stamp = time.strftime('%Y%m%d-%H%M%S')
shutil.copy2(CATALOG, CATALOG + f'.bak-{stamp}')

with urllib.request.urlopen('http://127.0.0.1:8787/v1/models', timeout=30) as r:
    remote = json.loads(r.read().decode('utf-8'))

cat = json.load(open(CATALOG, encoding='utf-8'))
models = cat.get('models', [])

template = next((m for m in models if m.get('slug') == 'kimi-k2.6'), None)
if template is None:
    raise SystemExit('no template entry found in catalog')

# drop the earlier hand-built WorkBuddy entries
models = [m for m in models if not str(m.get('slug', '')).startswith((
    'hy4', 'minimax', 'deepseek', 'glm-', 'kimi-k3', 'kimi-k2.8',
    'space-bunny', 'step-5', 'mimo-'))]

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
    levels = m.get('supported_reasoning_levels') or []
    # codex only accepts these effort levels
    allowed = {'none', 'minimal', 'low', 'medium', 'high', 'xhigh'}
    levels = [lv for lv in levels if lv.get('effort') in allowed]
    if levels:
        e['supported_reasoning_levels'] = levels
        default = m.get('default_reasoning_level')
        if default not in allowed:
            default = 'high'
        e['default_reasoning_level'] = default
    models.append(e)
    existing.add(mid)
    added += 1

cat['models'] = models
with open(CATALOG, 'w', encoding='utf-8') as f:
    json.dump(cat, f, ensure_ascii=False, indent=2)

print(f'catalog: added {added} WorkBuddy models, total {len(models)}')
print('slugs:', [m.get('slug') for m in models])
