# Local synthetic demo and tests only. Run from PowerShell on Windows x64.
[CmdletBinding()]
param([switch]$Validate, [int]$Port=55574)
$ErrorActionPreference = 'Stop'
$backend = Split-Path $PSScriptRoot
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'Run uv sync --locked in backend first.' }
if ($env:TEST_POSTGRES_URL) { throw 'Use a fresh shell without TEST_POSTGRES_URL for this isolated launcher.' }
if ($Port -lt 1024 -or $Port -gt 65535) { throw 'Choose a local port from 1024 through 65535.' }
Push-Location $backend
$started = $false
try {
    $reports = New-Item -Force -ItemType Directory -Path 'reports'
    $archive = Join-Path $reports.FullName 'pgserver-0.1.4-win64.whl'
    # Extract the native pginstall binaries only. Never import the CPython 3.12 wrapper.
    $url = 'https://files.pythonhosted.org/packages/85/80/f6304274c1740c283bc7317ababceb3c23c8275ce4995f7379e17b49bc6d/pgserver-0.1.4-cp312-cp312-win_amd64.whl'
    $digest = '406e9355334e40754160a33d93f18a848720a38cd0b68da50be2ea272c89ed2d'
    if (!(Test-Path -LiteralPath $archive) -or (Get-FileHash $archive).Hash -ne $digest) {
        curl.exe --fail --silent --show-error --location --output $archive $url
        if ($LASTEXITCODE) { throw 'PostgreSQL download failed.' }
    }
    if ((Get-FileHash $archive).Hash -ne $digest) { throw 'PostgreSQL archive checksum mismatch.' }
    $install = Join-Path $reports.FullName 'pg-native-0.1.4'
    $bin = Join-Path $install 'pgserver\pginstall\bin'
    if (!(Test-Path -LiteralPath "$bin\pg_ctl.exe")) {
        & $python -c "import sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); z.extractall(sys.argv[2],[n for n in z.namelist() if n.startswith('pgserver/pginstall/')])" $archive $install
        if ($LASTEXITCODE) { throw 'Native binary extraction failed.' }
    }
    $scratch = Join-Path $reports.FullName ('local-'+[guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $scratch | Out-Null
    $data = Join-Path $scratch 'data'
    $pwfile = Join-Path $scratch 'bootstrap'
    $pw = [guid]::NewGuid().ToString('N')
    try {
        [IO.File]::WriteAllText($pwfile,$pw)
        & "$bin\initdb.exe" -D $data -U postgres -A scram-sha-256 --pwfile=$pwfile -E UTF8 --locale=C
        if ($LASTEXITCODE) { throw 'Temporary cluster initialization failed.' }
    } finally {
        if (Test-Path -LiteralPath $pwfile) { Remove-Item -LiteralPath $pwfile }
    }
    & "$bin\pg_ctl.exe" -D $data -l "$scratch\server.log" -o "-p $Port -h 127.0.0.1" -w start
    if ($LASTEXITCODE) { throw 'Local PostgreSQL startup failed. Check the port and server.log.' }
    $started = $true
    $env:TEST_POSTGRES_URL = "postgresql+psycopg://postgres:${pw}@127.0.0.1:${Port}/postgres"
    if ($Validate) {
        & $python -m pytest -q --tb=short --show-capture=no --cov --cov-report=json:reports/coverage.json --cov-report=xml:reports/coverage.xml
        if ($LASTEXITCODE) { throw 'Backend checks failed.' }
        & $python scripts/check_coverage.py
        if ($LASTEXITCODE) { throw 'Coverage gate failed.' }
    } else {
        & $python -m pytest tests/local_demo.py -s -q
        if ($LASTEXITCODE) { throw 'Demo ended unsuccessfully.' }
    }
} finally {
    $env:TEST_POSTGRES_URL = $null
    if ($started) { & "$bin\pg_ctl.exe" -D $data -w -m fast stop }
    Pop-Location
}
