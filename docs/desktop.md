# 使用说明

## Codex Desktop 专项配置

Codex Desktop 与 CLI 默认共用 `~/.codex/config.toml`（Windows 为 `%USERPROFILE%\.codex\config.toml`）。按 README 配好 provider 后，桌面端通常自动生效。

### 独立的桌面端配置（可选）

如果你希望桌面端使用独立配置、与 CLI / cc-switch 隔离：

1. 用 `scripts/setup_desktop.py` 生成独立的 `CODEX_HOME`（修改脚本顶部的路径变量指向你的目录）
2. 启动时设置环境变量：

```bat
set CODEX_HOME=C:\path\to\your\codex-home
set CODEX_ELECTRON_USER_DATA_PATH=C:\path\to\your\app-data
set CODEX_APP_SERVER_FORCE_CLI=1
ChatGPT.exe --user-data-dir=C:\path\to\your\app-data
```

把路径换成你自己的目录；`setup_desktop.py` 会帮你生成这些配置。

其中 `--user-data-dir` 参数用于隔离 Electron 用户数据，避免写入 C 盘默认位置。

### 静态模型目录

桌面端偶尔不会刷新模型列表。可在 `config.toml` 里显式指定：

```toml
model_catalog_json = '/绝对路径/model_catalog.json'
```

目录文件可从代理的 `/v1/models` 生成，条目需包含 `base_instructions` 等字段（可复用已有有效条目作为模板，只改 `slug` / `display_name` / `context_window`）。

**注意**：effort 值必须是 `none|minimal|low|medium|high|xhigh` 之一，WorkBuddy 目录里的 `max` 需要过滤掉。

### apply_patch 兼容性

Codex 0.137+ 只支持 `apply_patch_tool_type = "freeform"`，会发出 lark grammar 格式的自定义工具；而 WorkBuddy 上游只接受 text 格式。本项目通过 `wb_grammar_shim.py` 在代理侧自动降级处理，**无需修改桌面端或 Codex 本体**。

不要直接运行 `workbuddy2api --serve`，必须通过 shim（或 `wb-proxy.ps1`）启动，否则 grammar 工具会被上游拒绝。

## Codex CLI 的 profile 用法

Codex 0.137 使用 `CONFIG_PROFILE_V2`：`--profile name` 会加载 `~/.codex/name.config.toml` 叠加到基础配置上。旧的 `[profiles.name]` 表已被废弃，会报错。

示例 `workbuddy.config.toml`：

```toml
model = "glm-5.3"
model_provider = "workbuddy"
```

用法：`codex --profile workbuddy "任务"`

## 与 cc-switch 共存

cc-switch 会在启动时按「当前 provider」重建 `~/.codex/cc-switch-model-catalog.json`，可能覆盖 WorkBuddy 模型目录。解决办法：给 workbuddy profile 配独立的 `model_catalog_json` 文件，cc-switch 不会碰它。

## 开机自启（Windows）

用 `start-wb-proxy-hidden.vbs` + `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 注册，无服务、无计划任务。

**注意**：启动器直接调用 python.exe，不要再套 `cmd /c` —— 嵌套引号会被 cmd 截断，导致命令只执行一半就退出。
