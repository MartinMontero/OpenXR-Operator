[CmdletBinding()]
param(
    [string]$GodotPath = $env:MAGIC_LANTERN_GODOT,
    [switch]$NoBrowser
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$State = Join-Path $Root ".magic-lantern"
$Logs = Join-Path $State "logs"
New-Item -ItemType Directory -Force -Path $Logs | Out-Null

function Stop-Launch([string]$Message) {
    Write-Host "ERROR: $Message" -ForegroundColor Red
    exit 1
}
function Find-Command([string]$Name) {
    return Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
}
function Test-Port([int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $pending = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
        if (-not $pending.AsyncWaitHandle.WaitOne(500)) { return $false }
        $client.EndConnect($pending)
        return $client.Connected
    } catch { return $false } finally { $client.Close() }
}
function Get-StatusCode([string]$Url) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 2
        return [int]$response.StatusCode
    } catch [System.Net.WebException] {
        if ($_.Exception.Response -ne $null) {
            return [int]$_.Exception.Response.StatusCode
        }
        return 0
    }
}
function Show-Url([string]$Url) {
    Write-Host ""
    Write-Host "Magic Lantern Stage Studio is ready. Open this private URL:"
    Write-Host $Url
    Write-Host "Describe a change, click Start task, then read and Approve or Reject each card."
    if (-not $NoBrowser) {
        Start-Process $Url
    }
}

$Uv = Find-Command "uv.exe"
if ($null -eq $Uv) { $Uv = Find-Command "uv" }
if ($null -eq $Uv) {
    Stop-Launch "uv is not installed. Install it from https://docs.astral.sh/uv/getting-started/installation/ and run this launcher again."
}
$Ollama = Find-Command "ollama.exe"
if ($null -eq $Ollama) { $Ollama = Find-Command "ollama" }
if ($null -eq $Ollama) {
    Stop-Launch "Ollama is not installed. Install it from https://ollama.com/download and run this launcher again."
}
if (-not $GodotPath) {
    foreach ($name in @("godot.exe", "godot", "godot4")) {
        $found = Find-Command $name
        if ($null -ne $found) { $GodotPath = $found.Source; break }
    }
}
if (-not $GodotPath -or -not (Test-Path -LiteralPath $GodotPath -PathType Leaf)) {
    Stop-Launch "Godot 4.7.1 was not found. Install it from https://godotengine.org/download/archive/4.7.1-stable/ or pass -GodotPath 'C:\path\to\Godot.exe'."
}
$GodotPath = (Resolve-Path -LiteralPath $GodotPath).Path
$GodotVersion = (& $GodotPath --version 2>$null | Select-Object -First 1)
if ("$GodotVersion" -notmatch "^4\.7\.1(?:\.|\s|$)") {
    Stop-Launch "Godot 4.7.1 is required; this executable reported '$GodotVersion'. Install 4.7.1 from https://godotengine.org/download/archive/4.7.1-stable/."
}

$env:UV_CACHE_DIR = Join-Path $State "uv-cache"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $State "uv-python"
Push-Location $Root
try {
    & $Uv.Source sync --frozen --project operator
    if ($LASTEXITCODE -ne 0) {
        Stop-Launch "The locked Python dependencies could not be installed. No system packages were changed. Check the messages above and your network connection."
    }
} finally { Pop-Location }

$TokenPath = Join-Path $State "ui-token"
if ($env:MAGIC_LANTERN_UI_TOKEN) {
    $UiToken = $env:MAGIC_LANTERN_UI_TOKEN
} elseif (Test-Path -LiteralPath $TokenPath) {
    $UiToken = (Get-Content -LiteralPath $TokenPath -Raw).Trim()
} else {
    $UiToken = [Guid]::NewGuid().ToString("N") + [Guid]::NewGuid().ToString("N")
    [IO.File]::WriteAllText($TokenPath, $UiToken + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
}
if ($UiToken.Length -lt 16) { Stop-Launch "MAGIC_LANTERN_UI_TOKEN must contain at least 16 characters." }
$UiBase = "http://127.0.0.1:5000"
$UiUrl = $UiBase + "/?token=" + [Uri]::EscapeDataString($UiToken)
$StatusUrl = $UiBase + "/status?token=" + [Uri]::EscapeDataString($UiToken)
if ((Get-StatusCode $StatusUrl) -eq 200) {
    Write-Host "Reusing the running operator UI; no duplicate processes started."
    Show-Url $UiUrl
    exit 0
}
if (Test-Port 5000) {
    Stop-Launch "Port 5000 is already in use, but it did not accept this project's UI token. Stop the other local UI/service or use its original MAGIC_LANTERN_UI_TOKEN."
}

$OllamaUrl = "http://127.0.0.1:11434"
$Model = if ($env:MAGIC_LANTERN_MODEL) { $env:MAGIC_LANTERN_MODEL } else { "qwen2.5vl:7b" }
$PullModel = ($Model -split "@sha256:")[0]
function Get-OllamaTags {
    try {
        $response = Invoke-RestMethod -Uri "$OllamaUrl/api/tags" -TimeoutSec 3
        return ,@($response.models)
    }
    catch { return $null }
}
$Tags = Get-OllamaTags
if ($null -eq $Tags) {
    Write-Host "Starting Ollama with project-local model storage..."
    $env:OLLAMA_MODELS = Join-Path $State "ollama-models"
    $env:OLLAMA_HOST = "127.0.0.1:11434"
    $process = Start-Process -FilePath $Ollama.Source -ArgumentList @("serve") `
        -WorkingDirectory $Root -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $Logs "ollama.out.log") `
        -RedirectStandardError (Join-Path $Logs "ollama.err.log")
    [IO.File]::WriteAllText((Join-Path $State "ollama.pid"), "$($process.Id)")
    for ($i = 0; $i -lt 60 -and $null -eq $Tags; $i++) {
        Start-Sleep -Seconds 1
        $Tags = Get-OllamaTags
    }
    if ($null -eq $Tags) { Stop-Launch "Ollama did not start. See .magic-lantern\logs\ollama.err.log. Install help: https://ollama.com/download." }
}
$ModelName = if ($PullModel.Contains(":")) { $PullModel } else { "$PullModel`:latest" }
$Digest = if ($Model -match "@sha256:([0-9a-fA-F]{64})") { $Matches[1].ToLower() } else { $null }
$Available = $false
foreach ($entry in $Tags) {
    if ($Digest) {
        if ("$($entry.digest)".ToLower().StartsWith($Digest)) { $Available = $true }
    } elseif ($entry.name -eq $ModelName -or $entry.model -eq $ModelName) { $Available = $true }
}
if (-not $Available) {
    if (-not $env:OLLAMA_MODELS) {
        Stop-Launch "The running Ollama does not contain $Model. To avoid writing outside this project, close Ollama and rerun this launcher, or install the model with 'ollama pull $PullModel'."
    }
    Write-Host "Downloading $PullModel into this project (first run can take a while)..."
    & $Ollama.Source pull $PullModel
    if ($LASTEXITCODE -ne 0) { Stop-Launch "Ollama could not download $PullModel. See https://ollama.com/library/qwen2.5vl and the messages above." }
}

$ManagedData = Join-Path $State "godot-appdata"
$RelativeToken = "Godot\app_userdata\Magic Lantern Demo Project\magic_lantern.token"
$ManagedEngineToken = Join-Path $ManagedData $RelativeToken
$DefaultEngineToken = Join-Path $env:APPDATA $RelativeToken
$EngineToken = $null
function Test-EngineToken([string]$Candidate) {
    $ErrorActionPreference = "Continue"
    & $Uv.Source run --frozen --project operator python -c "from pathlib import Path; import sys; from magic_lantern.godot_driver import GodotDriver,read_token; d=GodotDriver(); d.connect(token=read_token(Path(sys.argv[1]))); d.close()" $Candidate 2>$null | Out-Null
    return $LASTEXITCODE -eq 0
}
if (Test-Port 9099) {
    foreach ($candidate in @($ManagedEngineToken, $DefaultEngineToken)) {
        if ((Test-Path -LiteralPath $candidate) -and ((Get-Content -LiteralPath $candidate -Raw).Trim() -match "^[0-9a-fA-F]{64}$")) {
            if (Test-EngineToken $candidate) {
                $EngineToken = $candidate
                break
            }
        }
    }
    if (-not $EngineToken) {
        Stop-Launch "Something is listening on Godot's port 9099, but its demo token was not found. Close that process or start demo_project with --magic-lantern-harness, then rerun."
    }
    Write-Host "Reusing the running Godot demo."
} else {
    Write-Host "Starting the Godot demo..."
    $oldAppData = $env:APPDATA
    $oldLocalAppData = $env:LOCALAPPDATA
    try {
        $env:APPDATA = $ManagedData
        $env:LOCALAPPDATA = Join-Path $State "godot-local"
        $process = Start-Process -FilePath $GodotPath -ArgumentList @(
            "--path", ('"{0}"' -f (Join-Path $Root "demo_project")),
            "--audio-driver", "Dummy",
            "--log-file", ('"{0}"' -f (Join-Path $Logs "godot.log")),
            "--magic-lantern-harness"
        ) -WorkingDirectory $Root -PassThru `
            -RedirectStandardOutput (Join-Path $Logs "godot.out.log") `
            -RedirectStandardError (Join-Path $Logs "godot.err.log")
        [IO.File]::WriteAllText((Join-Path $State "godot.pid"), "$($process.Id)")
    } finally {
        $env:APPDATA = $oldAppData
        $env:LOCALAPPDATA = $oldLocalAppData
    }
    for ($i = 0; $i -lt 120; $i++) {
        if ((Test-Path -LiteralPath $ManagedEngineToken) -and (Test-Port 9099)) {
            $EngineToken = $ManagedEngineToken
            break
        }
        if ($process.HasExited) { break }
        Start-Sleep -Seconds 1
    }
    if (-not $EngineToken) {
        Stop-Launch "The Godot demo did not become ready. See .magic-lantern\logs\godot.err.log. Godot 4.7.1: https://godotengine.org/download/archive/4.7.1-stable/."
    }
}

$env:MAGIC_LANTERN_UI_TOKEN = $UiToken
$UiArgs = @(
    "run", "--frozen", "--project", "operator", "magic-lantern", "ui",
    "--project", "demo_project", "--token-file", ('"{0}"' -f $EngineToken),
    "--model", $Model, "--model-host", $OllamaUrl
)
$UiProcess = Start-Process -FilePath $Uv.Source -ArgumentList $UiArgs `
    -WorkingDirectory $Root -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $Logs "ui.out.log") `
    -RedirectStandardError (Join-Path $Logs "ui.err.log")
[IO.File]::WriteAllText((Join-Path $State "ui.pid"), "$($UiProcess.Id)")
for ($i = 0; $i -lt 90; $i++) {
    if ((Get-StatusCode $StatusUrl) -eq 200) {
        Show-Url $UiUrl
        exit 0
    }
    if ($UiProcess.HasExited) { break }
    Start-Sleep -Seconds 1
}
Write-Host "The operator UI did not start. Recent details:"
if (Test-Path -LiteralPath (Join-Path $Logs "ui.err.log")) {
    Get-Content -LiteralPath (Join-Path $Logs "ui.err.log") -Tail 12
}
Stop-Launch "The UI could not connect to Godot and Ollama. Confirm the demo is running and $Model is available, then rerun. Logs are inside .magic-lantern\logs."
