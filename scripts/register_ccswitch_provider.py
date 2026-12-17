"""Register the local workbuddy2api proxy as a cc-switch codex provider.

Idempotent: re-running updates the existing WorkBuddy provider instead of
creating a duplicate. Backs up the database first.
"""
import json
import os
import shutil
import sqlite3
import sys
import time
import urllib.request

PROVIDER_NAME = 'WorkBuddy (本地代理)'
BASE_URL = 'http://127.0.0.1:8787/v1'
DEFAULT_MODEL = 'glm-5.3'

DB = os.path.expanduser('~') + r'\.cc-switch\cc-switch.db'

# ---------------------------------------------------------------- catalog
with urllib.request.urlopen('http://127.0.0.1:8787/v1/models', timeout=30) as r:
    catalog = json.loads(r.read().decode('utf-8'))

models = []
for m in catalog.get('models', []):
    mid = m.get('id')
    if not mid or mid == 'auto':
        continue
    ctx = m.get('context_window') or 256000
    entry = {
        'model': mid,
        'displayName': m.get('display_name') or mid,
        'contextWindow': ctx,
    }
    levels = m.get('supported_reasoning_levels') or []
    if levels:
        entry['supportedReasoningLevels'] = [
            {'effort': lv.get('effort'), 'description': lv.get('description', '')}
            for lv in levels if lv.get('effort')
        ]
    models.append(entry)

print(f'catalog: {len(models)} models')

# ---------------------------------------------------------------- config
config = f'''model_provider = "workbuddy"
model = "{DEFAULT_MODEL}"
model_reasoning_effort = "high"
disable_response_storage = true

[model_providers]
[model_providers.workbuddy]
name = "WorkBuddy (via local proxy)"
base_url = "{BASE_URL}"
wire_api = "responses"
requires_openai_auth = true
'''

settings_config = {
    'auth': {'OPENAI_API_KEY': 'workbuddy-local-proxy'},
    'config': config,
    'modelCatalog': {'models': models},
}

meta = {
    'commonConfigEnabled': True,
    'endpointAutoSelect': False,
    'apiFormat': 'openai_responses',
    'localProxy': True,
    'proxyEndpoint': BASE_URL,
}

website = 'https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Model'

# ---------------------------------------------------------------- db
backup = DB + f'.bak-{time.strftime("%Y%m%d-%H%M%S")}'
shutil.copy2(DB, backup)
print('backup:', backup)

c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row
now_ms = int(time.time() * 1000)

row = c.execute(
    "select id from providers where app_type='codex' and name=?", (PROVIDER_NAME,)
).fetchone()

if row:
    pid = row['id']
    print('updating existing provider', pid)
    c.execute(
        "update providers set settings_config=?, website_url=?, meta=?, icon=?, icon_color=?, notes=? where id=?",
        (json.dumps(settings_config, ensure_ascii=False), website, json.dumps(meta, ensure_ascii=False),
         'workbuddy', '#00A67E', '本地代理 http://127.0.0.1:8787/v1', pid),
    )
else:
    pid = 'wb-' + os.urandom(8).hex()
    print('creating provider', pid)
    c.execute(
        "insert into providers (id,app_type,name,settings_config,website_url,category,created_at,"
        "sort_index,notes,icon,icon_color,meta,is_current,in_failover_queue,cost_multiplier,"
        "limit_daily_usd,limit_monthly_usd,provider_type) values (?,?,?,?,?,?,?,?,?,?,?,?,0,0,'1.0',null,null,null)",
        (pid, 'codex', PROVIDER_NAME, json.dumps(settings_config, ensure_ascii=False), website,
         'local', now_ms, 99, '本地代理 http://127.0.0.1:8787/v1', 'workbuddy', '#00A67E',
         json.dumps(meta, ensure_ascii=False)),
    )

# endpoint row
ep = c.execute("select id from provider_endpoints where provider_id=? and app_type='codex'", (pid,)).fetchone()
if ep:
    c.execute("update provider_endpoints set url=? where id=?", (BASE_URL, ep['id']))
else:
    c.execute("insert into provider_endpoints (id,provider_id,app_type,url,added_at) values (?,?,?,?,?)",
              (int(now_ms) % 10_000_000 + 100, pid, 'codex', BASE_URL, now_ms))

c.commit()

print('\n=== providers after ===')
for r in c.execute("select id,name,is_current,category from providers where app_type='codex'"):
    print(' ', dict(r))

c.close()
print('\nOK. Restart CC Switch / open Codex again to load the new provider.')
