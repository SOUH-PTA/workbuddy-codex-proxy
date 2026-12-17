# WorkBuddy 本地代理：把 WorkBuddy 模型接入 Codex Desktop / CLI

> 一个完全在本机运行的协议转换代理：把你 **WorkBuddy 桌面账号**里的内置模型（GLM-5.3 / Kimi-K3 / DeepSeek-V4 / Hy4 / MiniMax-M4 等）通过 OpenAI 兼容接口暴露给 Codex Desktop 和 Codex CLI。
>
> 不申请额外 API Key、不上传凭据、不修改 WorkBuddy 客户端文件。调用仍然消耗你自己的 WorkBuddy 积分。

---

## 它能做什么

- ✅ Codex Desktop（桌面端）和 Codex CLI 直接选用 WorkBuddy 内置模型
- ✅ 提供三种协议：`/v1/chat/completions`、`/v1/responses`、`/v1/messages`
- ✅ 自带 `apply_patch` grammar 兼容层（解决 Codex lark grammar 被上游拒绝的问题）
- ✅ 上下文压缩 + 安全词脱敏，降低误拦截率、节省 token
- ✅ 账号登录态独立存放，不碰 WorkBuddy 桌面端自己的凭据文件

## 为什么需要它

WorkBuddy 桌面账号里的模型锁在它自己的 GUI 里，没有对外 API。而申请独立 API Key 又是另一套计费体系。这个代理在本机做一层协议翻译，让 Codex 直接复用你已经充值的账号。

## 架构

```
Codex Desktop / CLI
      │  Responses API (wire_api = "responses")
      ▼
本地代理 127.0.0.1:8787  (workbuddy2api + grammar shim)
      │  Chat Completions（带脱敏 / 上下文压缩 / 工具翻译）
      ▼
WorkBuddy 上游 (copilot.tencent.com / www.workbuddy.ai)
```

## 快速开始

### 1. 安装代理

需要 Python 3.10+ 和 [uv](https://docs.astral.sh/uv/)。

```bash
uv tool install workbuddy2api
```

### 2. 放入兼容补丁

把 `scripts/wb_grammar_shim.py` 放到任意目录，它负责把 Codex 的 lark grammar 工具降级为 text 格式。

### 3. 登录 WorkBuddy 账号

```bash
python scripts/wb_grammar_shim.py --login --no-browser --desensitize
# 浏览器打开它打印的 URL，登录后自动把账号存入 ~/.workbuddy2api/accounts/
```

### 4. 启动代理

```bash
python scripts/wb_grammar_shim.py --desensitize --optimize-context --port 8787
# 看到 "CodeBuddy proxy listening on http://127.0.0.1:8787" 即成功
curl http://127.0.0.1:8787/health      # {"authenticated": true, ...}
curl http://127.0.0.1:8787/v1/models   # 查看可用模型
```

Windows 用户可直接用 `scripts/wb-proxy.ps1 start`（后台启动，含 start/stop/status/restart/login）。

### 5. 接入 Codex CLI

在 `~/.codex/config.toml` 加：

```toml
model = "glm-5.3"
model_provider = "workbuddy"

[model_providers.workbuddy]
name = "WorkBuddy (local proxy)"
base_url = "http://127.0.0.1:8787/v1"
wire_api = "responses"
requires_openai_auth = true
```

然后 `codex "你的任务"` 即可。

### 6. 接入 Codex Desktop

桌面端和 CLI 读同一份 `~/.codex/config.toml`，配好步骤 5 后桌面端自动生效。

如果桌面端启动时模型列表不刷新，可额外指定静态目录（见 `docs/desktop.md`）。

## 切换模型

编辑配置里的 `model`，可选值以 `/v1/models` 为准，常见有：

```
auto, hy4std, hy4flash, minimax-m4, deepseek-v4-pro,
deepseek-v4.1-flash, glm-5.4, glm-5.3, glm-5.3-flash,
glm-5.2, kimi-k3.1-pro, kimi-k3-1, space-bunny, step-5
```

## 目录说明

```
scripts/
  wb_grammar_shim.py        # 核心：grammar 降级补丁 + 代理启动入口
  wb-proxy.ps1              # Windows 后台管理脚本
  start-wb-proxy-hidden.vbs # Windows 开机自启（可选）
  setup_desktop.py          # 生成桌面端独立 CODEX_HOME 配置
  smoke_proxy.py            # 三协议冒烟测试
  register_ccswitch_provider.py  # 可选：注册到 cc-switch GUI
docs/
  desktop.md                # 桌面端专项说明
  troubleshooting.md        # 常见问题
```

## 隐私与安全

- 凭据只存在本机 `~/.workbuddy2api/accounts/`，不上传云端
- 代理默认只监听 `127.0.0.1`
- 上游调用照常走 WorkBuddy 官方服务，消耗你自己的积分
- 本仓库**不含任何 API Key / 账号凭据 / 桌面端安装包**

## 已知限制

- 依赖 WorkBuddy 非官方接口，上游协议变更可能导致失效
- 国际版（workbuddy.ai）和国内版是两套账号体系，凭据不通用
- Codex 0.137+ 已移除 `wire_api = "chat"`，必须用 `responses`
- 请仅用于个人本机自用，不要转售或规避计费

## License

MIT —— 详见 [LICENSE](LICENSE)。

本项目本身不含 WorkBuddy 客户端，WorkBuddy 是腾讯的闭源商业软件；本项目只是本机上的一层协议转换。使用前请自行评估与 WorkBuddy 服务条款的兼容性。
