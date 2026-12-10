# TF3 Early Start Manager - guarded Windows onedir release build
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$ProjectRoot = $PSScriptRoot
$Spec = Join-Path $ProjectRoot 'TF3 Early Start Manager.spec'
$ReleaseName = 'TF3 Early Start Manager'
$DistDir = Join-Path $ProjectRoot 'dist'
$ReleaseDir = Join-Path $DistDir $ReleaseName
$StageRoot = Join-Path $ProjectRoot ('.release-staging-' + [guid]::NewGuid().ToString('N'))
$StageDist = Join-Path $StageRoot 'dist'
$StageWork = Join-Path $StageRoot 'build'
$StageRelease = Join-Path $StageDist $ReleaseName
$ExpectedExe = Join-Path $StageRelease ($ReleaseName + '.exe')
$BackupDir = $null
$Promoted = $false

function Assert-File([string]$Path, [string]$Description) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "$Description missing: $Path"
    }
}

try {
    Write-Host '=== TF3 Early Start Manager - Release Build ==='
    Assert-File $Spec 'PyInstaller spec'
    Assert-File (Join-Path $ProjectRoot 'main.py') 'Entry point referenced by spec'
    Assert-File (Join-Path $ProjectRoot 'assets\TF3_Early_Start_Manager.ico') 'Application icon'
    Assert-File (Join-Path $ProjectRoot 'assets\tf3_earlystart_mod_cover.png') 'Mod Browser cover'
    Assert-File (Join-Path $ProjectRoot 'languages\en.json') 'English language file'
    Assert-File (Join-Path $ProjectRoot 'requirements.txt') 'Runtime requirements'
    Assert-File (Join-Path $ProjectRoot 'requirements-build.txt') 'Build requirements'

    $PythonCandidates = @(
        (Join-Path $ProjectRoot '.venv\Scripts\python.exe'),
        (Join-Path (Split-Path $ProjectRoot -Parent) '.venv\Scripts\python.exe')
    )
    $Python = $PythonCandidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if (-not $Python) { throw 'No .venv Python interpreter found in project or parent folder.' }

    # Verify the pinned packages using the selected interpreter; do not modify the environment.
    $VerifyCode = @'
import importlib.metadata as md
import pathlib
import re
import sys
root = pathlib.Path(sys.argv[1])
for filename in ('requirements.txt', 'requirements-build.txt'):
    for raw in (root / filename).read_text(encoding='utf-8-sig').splitlines():
        line = raw.split('#', 1)[0].strip()
        if not line:
            continue
        match = re.fullmatch(r'([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+-]+)', line)
        if not match:
            raise SystemExit(f'Cannot verify unpinned requirement in {filename}: {line}')
        package, expected = match.groups()
        try:
            actual = md.version(package)
        except md.PackageNotFoundError:
            raise SystemExit(f'Missing package: {package}=={expected}')
        if actual != expected:
            raise SystemExit(f'Package mismatch: {package}: expected {expected}, found {actual}')
        print(f'OK: {package}=={actual}')
'@
    & $Python -c $VerifyCode $ProjectRoot
    if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed. Install the pinned requirements in the selected .venv.' }

    New-Item -ItemType Directory -Path $StageRoot -Force | Out-Null
    Write-Host "Python: $Python"
    Write-Host "Building in isolated staging directory: $StageRoot"
    Push-Location $ProjectRoot
    try {
        & $Python -m PyInstaller --noconfirm --clean --distpath $StageDist --workpath $StageWork $Spec
        if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE." }
    }
    finally { Pop-Location }

    Assert-File $ExpectedExe 'Built executable'
    if (-not (Test-Path -LiteralPath (Join-Path $StageRelease '_internal') -PathType Container)) {
        throw 'Onedir _internal directory missing from build.'
    }
    if (-not (Test-Path -LiteralPath (Join-Path $StageRelease '_internal\languages\en.json') -PathType Leaf)) {
        throw 'Bundled English language file missing.'
    }
    if (-not (Test-Path -LiteralPath (Join-Path $StageRelease '_internal\assets\TF3_Early_Start_Manager.ico') -PathType Leaf)) {
        throw 'Bundled application icon missing.'
    }
    if (-not (Test-Path -LiteralPath (Join-Path $StageRelease '_internal\assets\tf3_earlystart_mod_cover.png') -PathType Leaf)) {
        throw 'Bundled Mod Browser cover missing.'
    }

    # Keep the previous release as a timestamped backup. Never delete it before promotion.
    New-Item -ItemType Directory -Path $DistDir -Force | Out-Null
    if (Test-Path -LiteralPath $ReleaseDir) {
        $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
        $BackupDir = Join-Path $DistDir ($ReleaseName + '.backup-' + $stamp + '-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
        Move-Item -LiteralPath $ReleaseDir -Destination $BackupDir -ErrorAction Stop
        Write-Host "Previous release preserved: $BackupDir"
    }
    try {
        Move-Item -LiteralPath $StageRelease -Destination $ReleaseDir -ErrorAction Stop
        $Promoted = $true
    }
    catch {
        if ($BackupDir -and (Test-Path -LiteralPath $BackupDir) -and -not (Test-Path -LiteralPath $ReleaseDir)) {
            Move-Item -LiteralPath $BackupDir -Destination $ReleaseDir -ErrorAction Stop
        }
        throw
    }

    Write-Host 'BUILD SUCCESSFUL (static packaging checks passed; GUI launch not tested).'
    Write-Host "Release: $ReleaseDir"
    Write-Host "Executable: $(Join-Path $ReleaseDir ($ReleaseName + '.exe'))"
    if ($BackupDir) { Write-Host "Previous release backup: $BackupDir" }
}
finally {
    if (Test-Path -LiteralPath $StageRoot) {
        Remove-Item -LiteralPath $StageRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}
