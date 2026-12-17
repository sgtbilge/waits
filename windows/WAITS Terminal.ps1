$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Entry = Join-Path $RepoRoot "waits_app.py"

if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 $Entry @args
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python $Entry @args
} else {
    Write-Error "Python 3 not found in PATH."
    exit 1
}
