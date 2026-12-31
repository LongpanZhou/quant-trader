$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    cargo build --release
    if ($LASTEXITCODE -ne 0) { throw "cargo build failed" }

    $exe = Join-Path $root "target\release\quant-trader.exe"
    $data = Join-Path $root "web\public\data"

    function Export-Window($slug, $config, $window, [string[]]$extra = @()) {
        $dir = Join-Path $data $slug
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        $json = Join-Path $dir "$window.json"
        $cliArgs = @("backtest", "--config", $config, "--json", $json) + $extra
        & $exe @cliArgs
        if ($LASTEXITCODE -ne 0) { throw "backtest failed for $slug/$window" }
    }

    # The core of research/daytrade/futures.py
    Export-Window "nasdaq-leveraged-trend" "research\strategies\nasdaq-leveraged-trend\bot.toml" "10y" @("--days", "3650")

    Write-Host "`nDashboard data written to web/public/data"
} finally {
    Pop-Location
}
