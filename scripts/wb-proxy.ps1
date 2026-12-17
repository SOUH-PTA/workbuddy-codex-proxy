# WorkBuddy -> Codex 本地代理：start / stop / restart / status / login
#
# 用法：
#   powershell -File <repo>\scripts\wb-proxy.ps1 start
#   powershell -File <repo>\scripts\wb-proxy.ps1 status
#   powershell -File <repo>\scripts\wb-proxy.ps1 login
param(
  [Parameter(Position = 0)]
  [ValidateSet('start', 'stop', 'restart', 'status', 'login')]
  [string]$Action = 'status'
)

$ErrorActionPreference = 'Stop'

$ToolsDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Shim     = Join-Path $ToolsDir 'wb_grammar_shim.py'
$Port     = 8787
$BaseUrl  = "http://127.0.0.1:$Port/v1"
$StateDir = Join-Path $env:USERPROFILE '.workbuddy2api'
$LogFile  = Join-Path $StateDir 'codebuddy-proxy.jsonl'
$OutLog   = Join-Path $StateDir 'proxy-stdout.log'
$PidFile  = Join-Path $StateDir 'proxy.pid'

$Python = Join-Path $env:APPDATA 'uv\tools\workbuddy2api\Scripts\python.exe'
if (-not (Test-Path $Python)) {
  $Python = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
}
if (-not $Python) { throw '找不到 Python 解释器；请先执行: uv tool install workbuddy2api' }

New-Item -ItemType Directory -Force $StateDir | Out-Null

function Get-ProxyPid {
  if (Test-Path $PidFile) {
    $stored = (Get-Content $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($stored -match '^\d+$') {
      $p = Get-Process -Id $stored -ErrorAction SilentlyContinue
      if ($p) { return [int]$stored }
    }
  }
  $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
          Select-Object -First 1
  if ($conn) { return $conn.OwningProcess }
  return $null
}

function Get-Health {
  try {
    return (Invoke-WebRequest -Uri "http://127.0.0.1:$Port/health" -UseBasicParsing -TimeoutSec 5).Content
  } catch { return $null }
}

switch ($Action) {

  'start' {
    $existing = Get-ProxyPid
    if ($existing) {
      Write-Host "[proxy] 已在运行 (pid $existing, port $Port)"
      $h = Get-Health; if ($h) { Write-Host "[proxy] $h" }
      exit 0
    }
    # 通过 wscript 完全脱离当前进程，避免调用方退出时带走代理
    $vbs = Join-Path $ToolsDir 'start-wb-proxy-hidden.vbs'
    if (-not (Test-Path $vbs)) { throw "找不到启动器: $vbs" }
    $wsh = New-Object -ComObject WScript.Shell
    $rc = $wsh.Run("wscript.exe `"$vbs`"", 0, $true)
    if ($rc -ne 0) { throw "启动器返回 $rc" }
    Start-Sleep -Seconds 5
    $h = Get-Health
    if ($h) {
      Write-Host "[proxy] 启动成功 (port $Port)"
      Write-Host "[proxy] $h"
    } else {
      Write-Warning "[proxy] 进程已启动但健康检查失败；查看 $OutLog.err"
    }
  }

  'stop' {
    $existing = Get-ProxyPid
    if ($existing) {
      Stop-Process -Id $existing -Force -ErrorAction SilentlyContinue
      Write-Host "[proxy] 已停止 (pid $existing)"
    } else {
      Write-Host "[proxy] 未在运行"
    }
    Remove-Item $PidFile -ErrorAction SilentlyContinue
  }

  'restart' {
    & $MyInvocation.MyCommand.Path stop
    Start-Sleep -Seconds 2
    & $MyInvocation.MyCommand.Path start
  }

  'status' {
    $existing = Get-ProxyPid
    if ($existing) {
      Write-Host "[proxy] 运行中 (pid $existing, port $Port)"
      $h = Get-Health
      if ($h) { Write-Host "[proxy] $h" } else { Write-Warning '[proxy] 健康检查失败' }
      try {
        $m = (Invoke-WebRequest -Uri "http://127.0.0.1:$Port/v1/models" -UseBasicParsing -TimeoutSec 10).Content | ConvertFrom-Json
        Write-Host "[proxy] 可用模型 ($($m.models.Count)): $(($m.models | Select-Object -ExpandProperty id) -join ', ')"
      } catch { Write-Warning '[proxy] 模型列表获取失败' }
    } else {
      Write-Host "[proxy] 未在运行"
    }
  }

  'login' {
    Write-Host '[proxy] 打开登录页面，请在浏览器完成授权…'
    & $Python $Shim --login --no-browser --desensitize --optimize-context --port $Port --log-file $LogFile
  }
}
