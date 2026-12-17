"""Migrate the workbuddy provider to codex 0.137's CONFIG_PROFILE_V2 layout.

Codex 0.137 rejects legacy `[profiles.<name>]` tables. `--profile <name>`
now loads `$CODEX_HOME/<name>.config.toml` layered over the base config.toml.
"""
import os
import shutil
import time

HOME = os.path.expanduser('~')
CODEX_HOME = os.path.join(HOME, '.codex')
CONFIG = os.path.join(CODEX_HOME, 'config.toml')
PROFILE = os.path.join(CODEX_HOME, 'workbuddy.config.toml')

BASE_URL = 'http://127.0.0.1:8787/v1'
DEFAULT_MODEL = 'glm-5.3'

stamp = time.strftime('%Y%m%d-%H%M%S')

# ---------------------------------------------------- 1. clean the base config
text = open(CONFIG, encoding='utf-8').read()
shutil.copy2(CONFIG, CONFIG + f'.bak-{stamp}')

legacy_profile = f'''[profiles.workbuddy]
model = "{DEFAULT_MODEL}"
model_provider = "workbuddy"
'''
if legacy_profile in text:
    text = text.replace(legacy_profile, '')
    print('config: removed legacy [profiles.workbuddy]')

# also drop any stray bare `profile = "workbuddy"` selector
for line in list(text.splitlines()):
    if line.strip().startswith('profile ') and 'workbuddy' in line:
        text = text.replace(line + '\n', '')
        print('config: removed legacy profile selector')

# keep the provider table (it belongs in the base config so it is reusable)
if '[model_providers.workbuddy]' not in text:
    block = f'''[model_providers.workbuddy]
name = "WorkBuddy (via local proxy)"
base_url = "{BASE_URL}"
wire_api = "responses"
requires_openai_auth = true
'''
    marker = '[model_providers]\n'
    idx = text.index(marker) + len(marker)
    text = text[:idx] + block + text[idx:]
    print('config: inserted [model_providers.workbuddy]')

with open(CONFIG, 'w', encoding='utf-8') as f:
    f.write(text)

# ---------------------------------------------------- 2. write the profile file
profile = f'''# Codex CONFIG_PROFILE_V2 layer: activate with `--profile workbuddy`
# Requires the local workbuddy2api proxy on {BASE_URL}
model = "{DEFAULT_MODEL}"
model_provider = "workbuddy"
model_reasoning_effort = "high"
'''
if os.path.exists(PROFILE):
    shutil.copy2(PROFILE, PROFILE + f'.bak-{stamp}')
with open(PROFILE, 'w', encoding='utf-8') as f:
    f.write(profile)
print('wrote', PROFILE)

print('\n=== config.toml ===')
print(text)
print('=== workbuddy.config.toml ===')
print(profile)
