# Shared research fetch wrapper.
#
# Exists because: (a) `gh` is not on PATH in this harness's shells (stale env
# inherited from before install), and (b) the GitHub API is only useful at
# authenticated limits. This injects the `gh` token into the environment and
# forwards every argument to tools/gh.js, which handles caching, cross-process
# locking and rate-limit backoff.
#
# Usage:
#   & tools\r.ps1 search-repos "whatsapp order agent" --min-stars 100 --limit 20
#   & tools\r.ps1 readme owner/name
#   & tools\r.ps1 repo owner/name
#   & tools\r.ps1 web https://example.com
#   & tools\r.ps1 hn "swe-bench agents"
#   & tools\r.ps1 rate
$ghExe = Join-Path $env:ProgramFiles 'GitHub CLI\gh.exe'
if (-not (Test-Path $ghExe)) { Write-Error "gh not found at $ghExe"; exit 1 }
$token = & $ghExe auth token 2>$null
if ($LASTEXITCODE -eq 0 -and $token) { $env:GH_TOKEN = $token.Trim() }
else { Write-Warning 'gh token unavailable - running unauthenticated (10 searches/min)' }
& node (Join-Path $PSScriptRoot 'gh.js') @args
