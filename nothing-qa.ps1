<#
.SYNOPSIS
  Nothing QA - Windows 11 helper for mobile-agent-testers (Android APK cloud testing).
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 setup
  powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 test-apk -ApkUrl "https://example.com/app.apk" -AppId "com.example.app"
  powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 test-apk -ApkPath "apks/myapp.apk" -AppId "com.example.myapp"
  powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 collect -RunId 123456789
  powershell -ExecutionPolicy Bypass -File .\nothing-qa.ps1 dashboard -RunId 123456789
#>
param(
  [Parameter(Position = 0)]
  [ValidateSet("setup", "test-apk", "test-demo", "test-robot", "test-crm", "collect", "dashboard", "status", "help")]
  [string]$Command = "help",

  [string]$ApkUrl = "",
  [string]$ApkPath = "",
  [string]$SourceRepo = "",
  [string]$AppDir = ".",
  [string]$AppId = "com.example.app",
  [string]$Personas = "anna,malik",
  [string]$Brief = "AGENT_BRIEF.md",
  [string]$BugReport = "",
  [string]$Model = "openrouter/free",
  [string]$LlmBaseUrl = "https://openrouter.ai/api",
  [switch]$AllowPaid,
  [string]$MapMode = "none",
  [switch]$RecordVideo,
  [switch]$ReplayPath,
  [string]$RunId = "",
  [string]$Suite = "01-auth-rbac"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RepoRoot

function Ensure-ToolsOnPath {
  $gitDir = Join-Path $env:LOCALAPPDATA "Programs\Git"
  $ghDir  = Join-Path $env:LOCALAPPDATA "Programs\gh"
  $prepend = @()
  if (Test-Path "$gitDir\cmd") { $prepend += "$gitDir\cmd" }
  if (Test-Path "$gitDir\bin") { $prepend += "$gitDir\bin" }
  if (Test-Path "$ghDir\bin")  { $prepend += "$ghDir\bin" }
  if ($prepend.Count -gt 0) {
    $env:Path = ($prepend -join ";") + ";" + $env:Path
  }
}

function Get-GitBash {
  $candidates = @(
    (Join-Path $env:LOCALAPPDATA "Programs\Git\bin\bash.exe"),
    "$env:ProgramFiles\Git\bin\bash.exe"
  )
  foreach ($c in $candidates) {
    if (Test-Path $c) { return $c }
  }
  throw "Git Bash not found. Install Git for Windows or check $env:LOCALAPPDATA\Programs\Git."
}

function Assert-FreeModel {
  if ($AllowPaid) { return }
  if (-not $LlmBaseUrl) {
    throw "FREE_ONLY guardrail: -LlmBaseUrl is required (e.g. https://openrouter.ai/api). Never fall back to paid Anthropic models."
  }
  if ($LlmBaseUrl -match "openrouter\.ai" -and $Model -ne "openrouter/free" -and -not $Model.EndsWith(":free")) {
    throw "FREE_ONLY guardrail: OpenRouter model '$Model' is not a :free model. Use 'openrouter/free' or '<model>:free'."
  }
  if ($LlmBaseUrl -match "workers\.dev" -and -not $Model.StartsWith("@cf/")) {
    throw "FREE_ONLY guardrail: Workers AI model '$Model' must start with '@cf/'."
  }
}

Ensure-ToolsOnPath

switch ($Command) {
  "help" {
    Get-Help $MyInvocation.MyCommand.Path -Detailed
    exit 0
  }

  "setup" {
    if (-not (Test-Path ".git")) {
      Write-Host "Initializing git repository on branch 'main'..."
      git init -b main
    }
    gh auth status *> $null
    if ($LASTEXITCODE -ne 0) {
      Write-Host "GitHub CLI is not authenticated. Starting 'gh auth login'..."
      gh auth login
    }
    & powershell -ExecutionPolicy Bypass -File ".\setup.ps1"
    exit $LASTEXITCODE
  }

  "test-crm" {
    if ($Suite -ne "robot") { Assert-FreeModel }
    $repoVis = gh repo view --json visibility -q .visibility
    if ($repoVis -eq "PUBLIC" -and (Test-Path "apks/nothing-media-crm.apk")) {
      throw "SECURITY BLOCK: Refusing to run with apks/nothing-media-crm.apk in a PUBLIC repo. Use a private repo or CRM_APK_URL secret."
    }
    Write-Host "Triggering Nothing Media CRM QA suite '$Suite' (persona: $Personas, model: $Model)..."
    & gh workflow run crm-apk-test.yml `
      -f "suite=$Suite" `
      -f "persona=$Personas" `
      -f "model=$Model" `
      -f "llm_base_url=$LlmBaseUrl"
    exit $LASTEXITCODE
  }

  "test-robot" {
    Write-Host "Triggering Robot Screen Mapper demo (map=robot, `$0 cost, no AI model) on GitHub Actions..."
    & gh workflow run agent-testers.yml `
      -f "android_personas=$Personas" `
      -f "ios_personas=none" `
      -f "map=robot"
    exit $LASTEXITCODE
  }

  "test-demo" {
    Assert-FreeModel
    Write-Host "Triggering demo Android AI run ($Personas) with $Model via $LlmBaseUrl..."
    $argsList = @(
      "workflow", "run", "agent-testers.yml",
      "-f", "android_personas=$Personas",
      "-f", "ios_personas=none",
      "-f", "model=$Model"
    )
    if ($LlmBaseUrl) { $argsList += @("-f", "llm_base_url=$LlmBaseUrl") }
    if ($RecordVideo) { $argsList += @("-f", "record_video=true") }
    if ($ReplayPath) { $argsList += @("-f", "replay_path=true") }
    & gh @argsList
    exit $LASTEXITCODE
  }

  "test-apk" {
    if ($MapMode -ne "robot") { Assert-FreeModel }
    $argsList = @(
      "workflow", "run", "agent-testers.yml",
      "-f", "android_personas=$Personas",
      "-f", "ios_personas=none",
      "-f", "app_id=$AppId",
      "-f", "brief=$Brief",
      "-f", "model=$Model",
      "-f", "map=$MapMode"
    )
    if ($LlmBaseUrl) { $argsList += @("-f", "llm_base_url=$LlmBaseUrl") }
    if ($BugReport)  { $argsList += @("-f", "bug_report=$BugReport") }
    if ($RecordVideo) { $argsList += @("-f", "record_video=true") }
    if ($ReplayPath)  { $argsList += @("-f", "replay_path=true") }

    if ($ApkUrl) {
      $argsList += @(
        "-f", "app_dir=.",
        "-f", "android_build=curl -fsSL '$ApkUrl' -o app.apk",
        "-f", "apk_path=app.apk"
      )
    } elseif ($ApkPath) {
      $normPath = $ApkPath -replace "\\", "/"
      $argsList += @(
        "-f", "app_dir=.",
        "-f", "android_build=cp '$normPath' app.apk",
        "-f", "apk_path=app.apk"
      )
    } elseif ($SourceRepo) {
      $argsList += @(
        "-f", "source_repo=$SourceRepo",
        "-f", "app_dir=$AppDir"
      )
    } else {
      throw "Provide -ApkUrl, -ApkPath (committed in repo), or -SourceRepo."
    }

    Write-Host "Triggering Nothing QA Android cloud run..."
    & gh @argsList
    if ($LASTEXITCODE -eq 0) {
      Write-Host "Run queued. Watch progress with: .\nothing-qa.ps1 status"
    }
    exit $LASTEXITCODE
  }

  "status" {
    if ($RunId) {
      gh run view $RunId
    } else {
      gh run list --workflow=agent-testers.yml --limit 10
    }
    exit $LASTEXITCODE
  }

  "collect" {
    if (-not $RunId) { throw "Provide -RunId <github_actions_run_id>" }
    $bash = Get-GitBash
    $env:PYTHONUTF8 = "1"
    Write-Host "Collecting and decrypting run $RunId via Git Bash..."
    & $bash "scripts/collect.sh" $RunId
    if ($LASTEXITCODE -eq 0 -and -not (Test-Path "runs/$RunId/SUMMARY.md")) {
      python "scripts/summarize.py" "runs/$RunId" | Out-File -FilePath "runs/$RunId/SUMMARY.md" -Encoding utf8
    }
    exit $LASTEXITCODE
  }

  "dashboard" {
    if ($RunId) {
      python "scripts/dashboard.py" "runs/$RunId"
    } else {
      python "scripts/dashboard.py" --demo
    }
    exit $LASTEXITCODE
  }
}
