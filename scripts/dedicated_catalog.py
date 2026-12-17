"""Give the workbuddy profile its own model catalog file.

cc-switch rebuilds ~/.codex/cc-switch-model-catalog.json from whichever
provider it considers current, so a shared file cannot hold the WorkBuddy
models. The CONFIG_PROFILE_V2 layer can override `model_catalog_json`, so the
workbuddy profile points at a dedicated file that nothing else rewrites.
"""
import copy
import json
import os
import shutil
import time
import urllib.request

HOME = os.path.expanduser('~')
CODEX = os.path.join(HOME, '.codex')
SHARED = os.path.join(CODEX, 'cc-switch-model-catalog.json')
DEDICATED = os.path.join(CODEX, 'workbuddy-model-catalog.json')
PROFILE = os.path.join(CODEX, 'workbuddy.config.toml')

ALLOWED = {'none', 'minimal', 'low', 'medium', 'high', 'xhigh'}
stamp = time.strftime('%Y%m%d-%H%M%S')

# template: a known-good entry (codex requires base_instructions)
template_src = json.load(open(SHARED, encoding='utf-8'))
template = next((m for m in template_src['models'] if m.get('slug') == 'kimi-k2.6'), None)
if template is None:
    raise SystemExit('kimi template missing')

with urllib.request.urlopen('http://127.0.0.1:8787/v1/models', timeout=30) as r:
    remote = json.loads(r.read().decode('utf-8'))

models = []
seen = set()
for m in remote.get('models', []):
    mid = m.get('id')
    if not mid or mid == 'auto' or mid in seen:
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
    seen.add(mid)

out = {'models': models}
if os.path.exists(DEDICATED):
    shutil.copy2(DEDICATED, DEDICATED + f'.bak-{stamp}')
with open(DEDICATED, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(f'dedicated catalog: {len(models)} models -> {DEDICATED}')

# ---------------------------------------------------- point the profile at it
text = open(PROFILE, encoding='utf-8').read()
line = f"model_catalog_json = '{DEDICATED}'"
if 'model_catalog_json' in text:
    text = '\n'.join(
        (line if l.strip().startswith('model_catalog_json') else l)
        for l in text.splitlines()
    ) + '\n'
else:
    text = text.rstrip('\n') + '\n' + line + '\n'
with open(PROFILE, 'w', encoding='utf-8') as f:
    f.write(text)
print('\n=== workbuddy.config.toml ===')
print(text)
