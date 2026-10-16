# IA locale (Windows): Claude Code in its own app window, on the local LM Studio model or on Claude.
# 1. makes sure LM Studio serves the model with a 64k context and one slot (a JIT load uses 8k and fails);
# 2. starts CloudCLI (web UI for Claude Code, @cloudcli-ai/cloudcli) on 127.0.0.1 only. Its model picker
#    (patched, local-ai/patch-cloudcli.mjs) lists "Local" first, then the Claude models: a Local turn runs with
#    the env of local-ai/settings.json (LM Studio, no Anthropic tokens), the others with the user's Claude account;
# 3. opens it in an Edge app window (no tabs or address bar) with its own profile.
# Workspaces: every local drive (WORKSPACES_ROOTS). Run by the Start-menu shortcut "IA locale" (install-windows.bat).
$studio = Join-Path $HOME 'claude-studio'
$data = Join-Path $HOME '.ia-locale'
$port = 3210
$lms = Join-Path $HOME '.lmstudio\bin\lms.exe'

$settings = Get-Content (Join-Path $studio 'local-ai\settings.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$localEnv = [ordered]@{}
foreach ($e in $settings.'claudeCode.environmentVariables') { $localEnv[$e.name] = $e.value -replace '^~', $HOME }
$model = $localEnv.ANTHROPIC_MODEL

# 1. Model: loaded with the context Claude Code needs (its system prompt alone is ~30k tokens)
& $lms server start *> $null
$loaded = (& $lms ps --json 2>$null | ConvertFrom-Json) | ForEach-Object { $_ } |
    Where-Object { $_.modelKey -eq $model -and $_.contextLength -ge 65536 -and $_.parallel -eq 1 }
if (-not $loaded) {
    & $lms unload $model *> $null
    & $lms load $model -c 65536 --parallel 1 -y *> $null
}

# 2. CloudCLI, localhost only (its default HOST is 0.0.0.0, i.e. the whole network)
$listening = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
if (-not $listening) {
    New-Item -ItemType Directory (Join-Path $data 'cloudcli') -Force | Out-Null
    # any folder on any local drive can be a workspace (upstream allows only one root: needs the patch)
    node (Join-Path $studio 'local-ai\patch-cloudcli.mjs') *> (Join-Path $data 'cloudcli\patch.log')
    $env:WORKSPACES_ROOTS = (Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Free } | ForEach-Object { $_.Root }) -join ';'
    $env:HOST = '127.0.0.1'
    $env:SERVER_PORT = "$port"
    $env:DATABASE_PATH = Join-Path $data 'cloudcli\auth.db'
    $env:CLAUDE_CLI_PATH = (Get-Command claude).Source
    $env:IA_LOCALE_LOCAL_ENV = $localEnv | ConvertTo-Json -Compress  # applied to Local turns only (patch 4)
    $cloudcli = Join-Path $env:APPDATA 'npm\cloudcli.cmd'
    # cmd does the redirection, so this script exits instead of staying attached to the server's output
    $log = Join-Path $data 'cloudcli\server.log'
    Start-Process cmd.exe -ArgumentList '/c', "`"`"$cloudcli`" start > `"$log`" 2>&1`"" -WindowStyle Hidden
    for ($i = 0; $i -lt 60 -and -not (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue); $i++) {
        Start-Sleep -Milliseconds 500
    }
}

# 3. App window
$edge = Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'
Start-Process $edge -ArgumentList "--app=http://127.0.0.1:$port", "--user-data-dir=$(Join-Path $data 'window')", '--no-first-run'
