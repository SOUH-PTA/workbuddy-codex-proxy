' WorkBuddy -> Codex 本地代理：开机自启（隐藏窗口）
' 与 DSH 自身的 VBS 自启同一套路：wscript + HKCU\...\Run，无服务、无计划任务
'
' 注意：直接调 python.exe，不要再套 cmd /c —— 嵌套引号会被 cmd 截断，
' 导致命令只跑到一半就退出（表现为「启动后没反应」）。
Option Explicit

Dim sh, fso, here, python, shim, cmd, logDir
Set sh  = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

here = fso.GetParentFolderName(WScript.ScriptFullName)

python = sh.ExpandEnvironmentStrings("%APPDATA%\uv\tools\workbuddy2api\Scripts\python.exe")
shim   = fso.BuildPath(here, "wb_grammar_shim.py")
logDir = sh.ExpandEnvironmentStrings("%USERPROFILE%\.workbuddy2api")

If Not fso.FileExists(python) Then
  WScript.Quit 1
End If
If Not fso.FileExists(shim) Then
  WScript.Quit 1
End If
If Not fso.FolderExists(logDir) Then
  fso.CreateFolder(logDir)
End If

cmd = """" & python & """ """ & shim & """ --desensitize --optimize-context --port 8787 " & _
      "--log-file """ & logDir & "\codebuddy-proxy.jsonl"""

sh.CurrentDirectory = here
sh.Run cmd, 0, False
