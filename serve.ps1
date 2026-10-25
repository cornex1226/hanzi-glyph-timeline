# 汉字字形演变 · 证据链时间轴 —— 本地预览启动器
#
# 由 serve.bat 调用；也可以直接在 PowerShell 里跑：
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\serve.ps1
#
# 它做四件事：
#   1. 找一个可用的 Python 3（本机是 C:\Python314\python.exe，找不到就退回 PATH 里的 python / py）
#   2. 从 8000 往上找一个没被占用的端口（避免「Address already in use」导致窗口一闪而过）
#   3. 先把服务真正拉起来、端口能连上了，再打开浏览器（原来是先开浏览器，必然白屏一次）
#   4. 保持窗口显示访问日志；关窗口即停止服务
#
# 环境变量 HANZI_NO_BROWSER=1 可只起服务、不开浏览器（自动化验证用）。

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$root = if ($PSScriptRoot) { $PSScriptRoot } else { (Split-Path -Parent $MyInvocation.MyCommand.Path) }
Set-Location -LiteralPath $root

function Find-Python {
    $cands = @('C:\Python314\python.exe', 'C:\Python313\python.exe', 'C:\Python312\python.exe')
    foreach ($v in '313', '312', '311', '310') {
        $cands += (Join-Path $env:LOCALAPPDATA ('Programs\Python\Python{0}\python.exe' -f $v))
    }
    foreach ($c in $cands) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    foreach ($n in 'python.exe', 'py.exe') {
        $cmd = Get-Command $n -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    return $null
}

function Test-PortBusy([int]$p) {
    $c = New-Object System.Net.Sockets.TcpClient
    try { $c.Connect('127.0.0.1', $p); return $true }
    catch { return $false }
    finally { try { $c.Close() } catch { } }
}

$py = Find-Python
if (-not $py) {
    Write-Host ''
    Write-Host '  [错误] 没找到 Python 3。' -ForegroundColor Red
    Write-Host '  请安装 Python 3（安装时勾选 "Add python.exe to PATH"），'
    Write-Host '  或者把 serve.ps1 里 Find-Python 第一行的路径改成你自己的 python.exe。'
    Write-Host ''
    Read-Host '按回车退出'
    exit 1
}

$port = 0
foreach ($p in 8000..8020) {
    if (-not (Test-PortBusy $p)) { $port = $p; break }
}
if ($port -eq 0) { $port = 8000 }

$url = 'http://127.0.0.1:{0}/' -f $port
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'

Write-Host ''
Write-Host '  汉字字形演变 · 证据链时间轴 ── 本地预览'
Write-Host ('  目录  ： ' + $root)
Write-Host ('  地址  ： ' + $url)
Write-Host ('  Python： ' + $py)
Write-Host '  关闭本窗口即可停止服务。'
Write-Host ''

$srvArgs = @('-m', 'http.server', "$port", '--bind', '127.0.0.1', '--directory', $root)
$proc = Start-Process -FilePath $py -ArgumentList $srvArgs -NoNewWindow -PassThru

$ready = $false
for ($i = 0; $i -lt 60; $i++) {
    if (Test-PortBusy $port) { $ready = $true; break }
    Start-Sleep -Milliseconds 300
}

if ($ready) {
    Write-Host ('  [就绪] 在浏览器打开： ' + $url) -ForegroundColor Green
    Write-Host '  （下面这些是访问日志，关窗口即停止服务）'
    Write-Host ''
    if ($env:HANZI_NO_BROWSER -ne '1') {
        try { Start-Process -FilePath $url } catch { }
    }
} else {
    Write-Host '  [错误] 服务没能在 18 秒内起来，请把上面的报错发我。' -ForegroundColor Red
}

Wait-Process -Id $proc.Id -ErrorAction SilentlyContinue
