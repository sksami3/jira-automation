<#
  Cleanup helper: removes generated PDF reports and any logo files from the
  `reports` folder. Run this locally before committing/pushing to ensure
  generated binaries and branding images are not accidentally committed.

  Usage (PowerShell):
    .\scripts\clean_reports.ps1

  The script is defensive: it resolves paths relative to the script file,
  tolerates missing directories, and will not fail the session on non-fatal
  errors.
#>

Set-StrictMode -Version Latest

# Determine script directory in a robust way (works when dot-sourced or executed)
$scriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Definition }

# Repo root (parent of scripts/)
$repoRootInfo = Resolve-Path -Path (Join-Path $scriptDir "..") -ErrorAction SilentlyContinue
if ($repoRootInfo) { $repoRoot = $repoRootInfo.ProviderPath } else { $repoRoot = (Join-Path $scriptDir "..") }

$reportsDir = Join-Path $repoRoot "reports"
$reportsOutput = Join-Path $reportsDir "output"

Write-Host "Repo root: $repoRoot"

# Remove PDFs in reports/output
if (Test-Path -Path $reportsOutput) {
    $pdfs = Get-ChildItem -Path $reportsOutput -Filter *.pdf -File -ErrorAction SilentlyContinue
    if ($pdfs) {
        Write-Host "Deleting PDF files from: $reportsOutput"
        $pdfs | ForEach-Object {
            try {
                Remove-Item -LiteralPath $_.FullName -Force -ErrorAction Stop
                Write-Host "  Removed: $($_.Name)"
            } catch {
                Write-Warning "  Failed to remove $($_.FullName): $_"
            }
        }
    } else {
        Write-Host "No PDF files found in $reportsOutput"
    }
} else {
    Write-Host "No reports/output directory found at: $reportsOutput"
}

# Remove common logo files in reports/ (match *logo*.png) and specific candidates
if (Test-Path -Path $reportsDir) {
    $logoPatterns = @('*logo*.png', 'org_logo.png', '*.png')
    # Search only for named candidates first to avoid deleting unrelated images
    $candidates = @()
    foreach ($p in @('org_logo.png','logo.png')) {
        $path = Join-Path $reportsDir $p
        if (Test-Path $path) { $candidates += (Get-Item $path -ErrorAction SilentlyContinue) }
    }

    # Also include any file matching *logo*.png
    $logoMatches = Get-ChildItem -Path $reportsDir -Include '*logo*.png' -File -ErrorAction SilentlyContinue
    if ($logoMatches) { $candidates += $logoMatches }

    if ($candidates.Count -gt 0) {
        Write-Host "Deleting logo files from: $reportsDir"
        $candidates | Select-Object -Unique | ForEach-Object {
            try {
                Remove-Item -LiteralPath $_.FullName -Force -ErrorAction Stop
                Write-Host "  Removed: $($_.Name)"
            } catch {
                Write-Warning "  Failed to remove $($_.FullName): $_"
            }
        }
    } else {
        Write-Host "No logo files found in $reportsDir"
    }
} else {
    Write-Host "No reports directory found at: $reportsDir"
}

Write-Host "Cleanup complete."