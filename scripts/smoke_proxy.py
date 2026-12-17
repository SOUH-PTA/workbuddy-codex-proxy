"""Smoke-test the local workbuddy2api proxy across all three protocols."""
import json
import sys
import urllib.error
import urllib.request

BASE = 'http://127.0.0.1:8787'


def post(path, payload, timeout=90):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')
    except Exception as e:
        return None, f'{type(e).__name__}: {e}'


def get(path, timeout=60):
    try:
        with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')
    except Exception as e:
        return None, f'{type(e).__name__}: {e}'


print('=== 1) GET /health ===')
s, b = get('/health')
print(s, b[:400])

print('\n=== 2) POST /v1/chat/completions (glm-5.3) ===')
s, b = post('/v1/chat/completions', {
    'model': 'glm-5.3',
    'messages': [{'role': 'user', 'content': '只回复两个字：成功'}],
    'stream': False,
})
print('status', s)
try:
    j = json.loads(b)
    print('model:', j.get('model'))
    print('content:', repr(j['choices'][0]['message']['content'])[:300])
    print('usage:', j.get('usage'))
except Exception:
    print(b[:800])

print('\n=== 3) POST /v1/responses (codex wire format, glm-5.3) ===')
s, b = post('/v1/responses', {
    'model': 'glm-5.3',
    'input': '只回复两个字：成功',
    'stream': False,
})
print('status', s)
try:
    j = json.loads(b)
    print('model:', j.get('model'))
    txt = ''
    for item in j.get('output', []):
        for c in item.get('content', []):
            txt += c.get('text', '')
    print('output text:', repr(txt)[:300])
    print('usage:', j.get('usage'))
except Exception:
    print(b[:800])

print('\n=== 4) POST /v1/responses with tools (function call) ===')
s, b = post('/v1/responses', {
    'model': 'glm-5.3',
    'input': '北京今天天气怎么样？用 get_weather 工具查询。',
    'tools': [{
        'type': 'function',
        'name': 'get_weather',
        'description': '查询某个城市���天气',
        'parameters': {
            'type': 'object',
            'properties': {'city': {'type': 'string'}},
            'required': ['city'],
        },
    }],
    'stream': False,
})
print('status', s)
try:
    j = json.loads(b)
    for item in j.get('output', []):
        print('  output type:', item.get('type'),
              '| name:', item.get('name'),
              '| args:', str(item.get('arguments'))[:120],
              '| text:', str(item.get('content'))[:120])
except Exception:
    print(b[:800])
