# Rebuilds the skit setup on a Windows PC in one go.
# Run in PowerShell:
#   powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/sqlclass00-pixel/youtube-agent-skill/claude/trusting-faraday-8sdhin/skills/yt-skit/setup_windows.ps1 | iex"
#
# What it does: installs Python 3.12 and ffmpeg if missing, downloads the skit scripts and every
# episode into C:\Clipping\skits, asks for the Kling and Zernio keys and saves them in C:\Clipping
# (never in the repo), saves the Zernio account ids, and makes a free test video. It spends nothing.

$ErrorActionPreference = "Stop"
$Root   = "C:\Clipping"
$Skits  = Join-Path $Root "skits"
$Branch = "ai-skit-series"
$Zip    = "https://codeload.github.com/sqlclass00-pixel/youtube-agent-skill/zip/refs/heads/$Branch"

function Step($t) { Write-Host ""; Write-Host "== $t" -ForegroundColor Cyan }
function Have($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function RefreshPath {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "User")
}
function AskKey($label) {
    $s = Read-Host "$label (paste it, then Enter; leave empty to skip)" -AsSecureString
    [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)).Trim()
}

Step "1/6 Python 3.12"
$pyOk = $false
if (Have "py") { try { & py -3.12 --version *> $null; $pyOk = ($LASTEXITCODE -eq 0) } catch { $pyOk = $false } }
if (-not $pyOk) {
    if (-not (Have "winget")) { throw "winget is missing. Install 'App Installer' from the Microsoft Store, then run this again." }
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    RefreshPath
}
& py -3.12 --version
if ($LASTEXITCODE -ne 0) { throw "Python 3.12 did not install. Close PowerShell, open it again and rerun this." }

Step "2/6 ffmpeg"
if (-not (Have "ffmpeg")) {
    winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
    RefreshPath
}
if (-not (Have "ffmpeg")) { throw "ffmpeg installed but Windows can't see it yet. Close PowerShell, open it again and rerun this." }
Write-Host "ffmpeg found"

Step "3/6 Skit scripts and episodes -> $Skits"
New-Item -ItemType Directory -Force -Path $Root | Out-Null
if (Test-Path (Join-Path $Skits "series.json")) {
    Write-Host "already there - leaving your files as they are"
} else {
    $tmp = Join-Path $env:TEMP "yt-skit-download"
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    Invoke-WebRequest $Zip -OutFile (Join-Path $tmp "repo.zip") -UseBasicParsing
    Expand-Archive (Join-Path $tmp "repo.zip") -DestinationPath $tmp -Force
    $src = Get-ChildItem $tmp -Directory | Select-Object -First 1
    Copy-Item (Join-Path $src.FullName "skills\yt-skit") $Skits -Recurse
    Remove-Item $tmp -Recurse -Force
    Write-Host ("copied " + (Get-ChildItem (Join-Path $Skits "episodes")).Count + " episodes")
}

Step "4/6 API keys (saved in $Root, never uploaded)"
$kEnv = Join-Path $Root "kling.env"
if (Test-Path $kEnv) { Write-Host "kling.env already there" } else {
    $k = AskKey "Kling API key"
    if ($k) { Set-Content $kEnv "KLING_API_KEY=$k" -Encoding ASCII; Write-Host "saved kling.env" }
    else { Write-Host "skipped - add it later in $kEnv as KLING_API_KEY=..." -ForegroundColor Yellow }
}
$zEnv = Join-Path $Root "zernio.env"
if (Test-Path $zEnv) { Write-Host "zernio.env already there" } else {
    $z = AskKey "Zernio API key"
    if ($z) { Set-Content $zEnv "ZERNIO_API_KEY=$z" -Encoding ASCII; Write-Host "saved zernio.env" }
    else { Write-Host "skipped - add it later in $zEnv as ZERNIO_API_KEY=..." -ForegroundColor Yellow }
}

Step "5/6 This month's Kling spend (the old ledger was lost)"
Set-Location $Skits
$ledger = Join-Path $Skits "ledger.csv"
if (Test-Path $ledger) { Write-Host "ledger.csv already there" } else {
    $spent = Read-Host "Dollars already spent on Kling this month, from Kling's billing page (Enter for 0)"
    if (-not $spent) { $spent = "0" }
    $spent = [double]($spent -replace '[^0-9.]', '')
    $now = Get-Date -Format "yyyy-MM-ddTHH:mm:ss"
    Set-Content $ledger "date,episode,task_id,usd,note`r`n$now,before-rebuild,manual,$($spent.ToString('F3', [Globalization.CultureInfo]::InvariantCulture)),spent before the laptop rebuild" -Encoding ASCII
    Write-Host ("ledger starts at `${0:N2} for this month" -f $spent)
}
& py -3.12 make_episode.py --spent

Step "6/6 Zernio accounts and a free test video"
if (Test-Path $zEnv) { & py -3.12 post_episode.py --accounts }
$testDir = Join-Path $Skits "out\bingo006"
if (Test-Path $testDir) { Write-Host "out\bingo006 already exists - skipping the test so it isn't overwritten" } else {
    & py -3.12 make_episode.py episodes\ep006.json --dry-run
    if ($LASTEXITCODE -ne 0) { throw "the test video failed - paste the error above to Claude" }
    Remove-Item $testDir -Recurse -Force   # the test video isn't a real episode
    Write-Host "test video worked"
}

Write-Host ""
Write-Host "Done. Your skit folder is $Skits" -ForegroundColor Green
Write-Host "Next, from that folder:  py -3.12 make_episode.py episodes\ep006.json --yes"
