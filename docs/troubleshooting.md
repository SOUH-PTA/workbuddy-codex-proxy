# 排障

## 代理相关

### `authenticated: false` / token 失效
重新登录：
```bash
python wb_grammar_shim.py --login --no-browser --desensitize
```
浏览器完成授权后，账号会存入 `~/.workbuddy2api/accounts/`。

### `Custom grammar/constrained formats are not supported`
代理不是通过 shim 启动的。请用：
```bash
python wb_grammar_shim.py --desensitize --optimize-context --port 8787
```
或 Windows 下 `wb-proxy.ps1 start`。

### 端口 8787 被占用
换端口：`--port 8788`，同时把 Codex 配置里的 `base_url` 改成 `http://127.0.0.1:8788/v1`。

### 内容被上游拦截（空回复 / 内容违规）
`--desensitize` 会对系统消息里的安全词做零宽字符处理，降低误判。若仍被拦截，可再加 `--optimize-context`。

## Codex 相关

### `wire_api = "chat" is no longer supported`
Codex 0.137+ 已硬编码拒绝 chat wire format。必须用 `wire_api = "responses"`，代理提供 `/v1/responses`。

### `--profile xxx` 报 legacy config 错误
Codex 0.137 使用 `CONFIG_PROFILE_V2`，把 profile 配置写到 `~/.codex/xxx.config.toml`，不要在 `config.toml` 里写 `[profiles.xxx]`。

### `unknown variant 'max'`
模型目录里的 effort 值超范围，只保留 `none|minimal|low|medium|high|xhigh`。

### 桌面端模型列表不刷新
显式指定 `model_catalog_json` 静态目录文件；重启桌面端。

### 桌面端显示需要登录
确认 provider 设了 `requires_openai_auth = false`。首次启动的个人化步骤直接跳过。

## Windows 专项

### PowerShell 报"文件未 digitally signed"
执行策略限制，用 `-ExecutionPolicy Bypass`：
```powershell
powershell -ExecutionPolicy Bypass -File wb-proxy.ps1 start
```

### 中文脚本乱码
PowerShell 5.1 读 UTF-8 无 BOM 文件会乱码。把 `.ps1` 存为 UTF-8 with BOM。

### 代理启动后立刻退出
VBS 启动器直接调 python.exe，不要套 `cmd /c`（嵌套引号会被截断）。

### 开机自启没生效
检查 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 下的 `WorkBuddyCodexProxy` 项，值应为 `wscript.exe "<vbs路径>"`。

## 网络

国内版上游是 `copilot.tencent.com`，国际版是 `www.workbuddy.ai`，两套账号体系不通用。国际版出网可能被 DNS 劫持，需要代理环境。
