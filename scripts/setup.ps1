<#
.SYNOPSIS
    Installs the skills in this repo into one or more agents' skills folders.

.DESCRIPTION
    Link (default): each skill folder becomes a junction pointing back at this clone, so
    there is one copy on disk. Updating is `git pull`; every linked agent sees it at once.
    Keep the clone where it is: moving or deleting it breaks the links.
    Copy: each skill folder is copied. Re-run to refresh.

    With no parameters in a console, the script asks which agents, skills and method.
    Pass parameters (or run without a console) to skip the questions.
    Idempotent. Never overwrites a real folder that is not a link made by this script.

.PARAMETER Agent
    claude-code  -> ~/.claude/skills
    agents       -> ~/.agents/skills  (Codex and other agents that read the shared folder)
    Defaults to the agents whose home folder already exists.

.PARAMETER Skill
    Skill folder names under skills/. Defaults to all of them.

.PARAMETER Method
    Link (default) or Copy.

.PARAMETER TargetDir
    Install into this folder instead of the agent folders (for an agent not listed above).

.PARAMETER Uninstall
    Remove what this script installed (links, and copies it made) instead of installing.

.EXAMPLE
    ./scripts/setup.ps1
.EXAMPLE
    ./scripts/setup.ps1 -Agent claude-code,agents -Skill raindrop-it -Method Link
.EXAMPLE
    ./scripts/setup.ps1 -WhatIf
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateSet('claude-code', 'agents')]
    [string[]]$Agent,
    [string[]]$Skill,
    [ValidateSet('Link', 'Copy')]
    [string]$Method,
    [string]$TargetDir,
    [switch]$Uninstall
)

$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
$skillsRoot = Join-Path $repoRoot 'skills'
$userHome = [Environment]::GetFolderPath('UserProfile')

# One place that maps an agent to its skills folder. Add new agents here.
$agentTargets = [ordered]@{
    'claude-code' = @{ Home = Join-Path $userHome '.claude'; Skills = Join-Path $userHome '.claude\skills' }
    'agents'      = @{ Home = Join-Path $userHome '.agents'; Skills = Join-Path $userHome '.agents\skills' }
}

function Write-Ok($m)   { Write-Host "[ok] $m" -ForegroundColor Green }
function Write-Warn($m) { Write-Host "[!]  $m" -ForegroundColor Yellow }
function Write-Fail($m) { Write-Host "[x]  $m" -ForegroundColor Red }

function Test-Interactive {
    [Environment]::UserInteractive -and -not [Console]::IsInputRedirected
}

# Asks a numbered question. Returns the chosen items. Enter takes the defaults.
function Read-Choice {
    param([string]$Prompt, [string[]]$Items, [int[]]$DefaultIndex, [switch]$Single)
    Write-Host ''
    Write-Host $Prompt -ForegroundColor Cyan
    for ($i = 0; $i -lt $Items.Count; $i++) {
        $mark = if ($DefaultIndex -contains $i) { '*' } else { ' ' }
        Write-Host ("  {0} {1}. {2}" -f $mark, ($i + 1), $Items[$i])
    }
    $hint = if ($Single) { 'number' } else { 'numbers like 1,3, or a for all' }
    while ($true) {
        $answer = (Read-Host "Choose ($hint; Enter = * defaults)").Trim()
        if (-not $answer) { return @($DefaultIndex | ForEach-Object { $Items[$_] }) }
        if (-not $Single -and $answer -eq 'a') { return $Items }
        $picked = @()
        $valid = $true
        foreach ($part in ($answer -split '[,\s]+' | Where-Object { $_ })) {
            $n = 0
            if ([int]::TryParse($part, [ref]$n) -and $n -ge 1 -and $n -le $Items.Count) { $picked += $Items[$n - 1] } else { $valid = $false }
        }
        if ($valid -and $picked.Count -ge 1 -and (-not $Single -or $picked.Count -eq 1)) { return $picked }
        Write-Warn 'Not a valid choice, try again.'
    }
}

function Test-IsLink($item) { $item.LinkType -in 'Junction', 'SymbolicLink' }

function Get-LinkTarget($item) { @($item.Target)[0] }

# --- Discover skills -------------------------------------------------------------
if (-not (Test-Path $skillsRoot)) { Write-Fail "No skills folder at $skillsRoot. Run this from the ai-skills-lib clone."; exit 1 }
$available = @(Get-ChildItem $skillsRoot -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') } | ForEach-Object { $_.Name })
if (-not $available) { Write-Fail "No skills (folders with a SKILL.md) under $skillsRoot."; exit 1 }

$interactive = (Test-Interactive) -and -not $PSBoundParameters.Count

# --- Resolve choices -------------------------------------------------------------
$targets = [ordered]@{}   # label -> skills folder
if ($TargetDir) {
    $targets['custom'] = $TargetDir
} else {
    $labels = @($agentTargets.Keys)
    if (-not $Agent) {
        $detected = @($labels | Where-Object { Test-Path $agentTargets[$_].Home })
        if ($interactive) {
            $defaults = @(for ($i = 0; $i -lt $labels.Count; $i++) { if ($labels[$i] -in $detected) { $i } })
            $display = $labels | ForEach-Object { "{0}  ({1})" -f $_, $agentTargets[$_].Skills }
            $picked = Read-Choice 'Install for which agents?' $display $defaults
            $Agent = @($picked | ForEach-Object { ($_ -split '\s+')[0] })
        } else {
            $Agent = $detected
        }
    }
    if (-not $Agent) { Write-Fail 'No agent selected or detected. Pass -Agent or -TargetDir.'; exit 1 }
    foreach ($a in $Agent) { $targets[$a] = $agentTargets[$a].Skills }
}

if (-not $Skill) {
    $Skill = if ($interactive -and $available.Count -gt 1) {
        Read-Choice 'Install which skills?' $available (0..($available.Count - 1))
    } else { $available }
}
$unknown = @($Skill | Where-Object { $_ -notin $available })
if ($unknown) { Write-Fail "Unknown skill(s): $($unknown -join ', '). Available: $($available -join ', ')."; exit 1 }

if (-not $Uninstall -and -not $Method) {
    $Method = if ($interactive) {
        $choice = Read-Choice 'Install method?' @('Link  (one copy on disk, update with git pull)', 'Copy  (independent copies, re-run to refresh)') @(0) -Single
        ($choice[0] -split '\s+')[0]
    } else { 'Link' }
}

# --- Warn about plugin duplicates ------------------------------------------------
$pluginRecord = Join-Path $userHome '.claude\plugins\installed_plugins.json'
if (-not $Uninstall -and (Test-Path $pluginRecord) -and ($targets.Keys -contains 'claude-code') -and
    (Select-String -Path $pluginRecord -Pattern 'ai-skills-lib|raindrop-it|bookmark-hyperalabs' -Quiet)) {
    Write-Warn 'These skills look installed as a Claude Code plugin too. Linking them as well shows each skill twice. Uninstall one of the two.'
}

# --- Install or uninstall --------------------------------------------------------
$failures = 0
foreach ($label in $targets.Keys) {
    $dir = $targets[$label]
    Write-Host ''
    Write-Host "$label -> $dir" -ForegroundColor Cyan
    if (-not $Uninstall -and -not (Test-Path $dir)) {
        if ($PSCmdlet.ShouldProcess($dir, 'Create skills folder')) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    }

    foreach ($name in $Skill) {
        $source = (Resolve-Path (Join-Path $skillsRoot $name)).Path
        $dest = Join-Path $dir $name
        $existing = Get-Item $dest -Force -ErrorAction SilentlyContinue

        if ($Uninstall) {
            if (-not $existing) { Write-Ok "$name not installed"; continue }
            if (Test-IsLink $existing) {
                if ($PSCmdlet.ShouldProcess($dest, 'Remove link')) { [IO.Directory]::Delete($dest) }
                Write-Ok "$name link removed"
            } elseif (Test-Path (Join-Path $dest '.ai-skills-lib-copy')) {
                if ($PSCmdlet.ShouldProcess($dest, 'Remove copy')) { Remove-Item $dest -Recurse -Force }
                Write-Ok "$name copy removed"
            } else {
                Write-Warn "$name is a real folder this script did not make: leaving it. Delete $dest yourself to remove it."
            }
            continue
        }

        if ($existing) {
            if (Test-IsLink $existing) {
                if ($Method -eq 'Link' -and (Get-LinkTarget $existing) -eq $source) { Write-Ok "$name already linked"; continue }
                if ($PSCmdlet.ShouldProcess($dest, 'Replace existing link')) { [IO.Directory]::Delete($dest) }
            } elseif ($Method -eq 'Copy' -and (Test-Path (Join-Path $dest '.ai-skills-lib-copy'))) {
                if ($PSCmdlet.ShouldProcess($dest, 'Refresh copy')) { Remove-Item $dest -Recurse -Force }
            } else {
                Write-Warn "$name exists at $dest and was not made by this script: leaving it alone."
                $failures++
                continue
            }
        }

        if ($Method -eq 'Link') {
            if ($PSCmdlet.ShouldProcess($dest, "Link to $source")) {
                New-Item -ItemType Junction -Path $dest -Target $source | Out-Null
            }
            Write-Ok "$name linked"
        } else {
            if ($PSCmdlet.ShouldProcess($dest, "Copy from $source")) {
                Copy-Item $source $dest -Recurse
                # Marker so a later run knows this copy is ours to refresh.
                Set-Content -Path (Join-Path $dest '.ai-skills-lib-copy') -Value 'Installed by scripts/setup.ps1. Safe to refresh.'
            }
            Write-Ok "$name copied"
        }
    }
}

# --- Verify ----------------------------------------------------------------------
if (-not $Uninstall -and -not $WhatIfPreference) {
    Write-Host ''
    Write-Host 'Verifying...' -ForegroundColor Cyan
    foreach ($label in $targets.Keys) {
        foreach ($name in $Skill) {
            $file = Join-Path (Join-Path $targets[$label] $name) 'SKILL.md'
            if (Test-Path $file) { Write-Ok "$label/$name" } else { Write-Fail "$label/$name missing SKILL.md at $file"; $failures++ }
        }
    }
}

Write-Host ''
if ($failures) { Write-Fail "Finished with $failures problem(s). See above."; exit 1 }
if ($Uninstall) { Write-Host 'Done.' -ForegroundColor Green }
elseif ($WhatIfPreference) { Write-Host 'Dry run only: nothing changed.' -ForegroundColor Yellow }
else { Write-Host 'Done. Start a new agent session so it picks the skills up.' -ForegroundColor Green }
