# Windows: put Python 3.12 and Node 24 into .jagajalur\env (conda-forge, no admin),
# make sure PostgreSQL with PostGIS is installed (conda-forge has no PostGIS for
# Windows, so the official installers are used), then run tools\jagajalur.py.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Here = Split-Path -Parent $PSScriptRoot
$JJ = Join-Path $Here '.jagajalur'
$EnvDir = Join-Path $JJ 'env'
$MM = Join-Path $JJ 'Library\bin\micromamba.exe'
New-Item -ItemType Directory -Force -Path $JJ, (Join-Path $JJ 'logs') | Out-Null

function Say($m) { Write-Host "  ..    $m" }
function Fail($m) { Write-Host "`n  STOP  $m`n" -ForegroundColor Red; exit 1 }

if (-not (Test-Path $MM)) {
  Say 'mengunduh micromamba 2.10.0 (win-64)'
  $tmp = Join-Path $JJ 'micromamba.tar.bz2'
  try { Invoke-WebRequest -UseBasicParsing -Uri 'https://conda.anaconda.org/conda-forge/win-64/micromamba-2.10.0-0.tar.bz2' -OutFile $tmp }
  catch { Fail 'Gagal mengunduh micromamba. Periksa koneksi internet.' }
  $sha = (Get-FileHash -Algorithm SHA256 $tmp).Hash.ToLower()
  if ($sha -ne '6283f25f8142606d86e81a43c7103b5d4f1d5c2027e3f9d7326eff23b33930d8') { Remove-Item $tmp; Fail 'Checksum micromamba tidak cocok.' }
  & tar.exe -xf $tmp -C $JJ 'Library/bin/micromamba.exe'
  if ($LASTEXITCODE -ne 0) { Fail 'Gagal mengekstrak micromamba (tar.exe tidak ada? butuh Windows 10 1803 atau lebih baru).' }
  Remove-Item $tmp
}

$Spec = 'python=3.12 nodejs=24'
$SpecFile = Join-Path $JJ 'env.spec'
$current = if (Test-Path $SpecFile) { (Get-Content $SpecFile -Raw).Trim() } else { '' }
if (-not (Test-Path (Join-Path $EnvDir 'python.exe')) -or -not (Test-Path (Join-Path $EnvDir 'node.exe')) -or $current -ne $Spec) {
  Say 'memasang Python dan Node ke folder ini (sekali, 1-5 menit)'
  if (Test-Path $EnvDir) { Remove-Item -Recurse -Force $EnvDir }
  $env:MAMBA_ROOT_PREFIX = Join-Path $JJ 'mamba'
  & $MM create -y -q -p $EnvDir -c conda-forge --override-channels 'python=3.12' 'nodejs=24'
  if ($LASTEXITCODE -ne 0) { Fail 'Gagal memasang alat. Periksa koneksi internet, lalu jalankan lagi.' }
  & $MM clean -a -y -q | Out-Null
  Set-Content -Path $SpecFile -Value $Spec
}

# PostgreSQL with PostGIS: the starter runs its own database cluster with these
# binaries on a free port, so the installed Windows service and its password are
# never used.
function Find-PgWithPostgis {
  $root = Join-Path $env:ProgramFiles 'PostgreSQL'
  if (-not (Test-Path $root)) { return $null }
  foreach ($v in (Get-ChildItem $root -Directory | Sort-Object { [int]($_.Name -replace '\D','0') } -Descending)) {
    if ((Test-Path (Join-Path $v.FullName 'bin\pg_ctl.exe')) -and (Test-Path (Join-Path $v.FullName 'share\extension\postgis.control'))) { return $v }
  }
  return $null
}
function Find-Pg {
  $root = Join-Path $env:ProgramFiles 'PostgreSQL'
  if (-not (Test-Path $root)) { return $null }
  return Get-ChildItem $root -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'bin\pg_ctl.exe') } |
    Sort-Object { [int]($_.Name -replace '\D','0') } -Descending | Select-Object -First 1
}

if (-not (Find-PgWithPostgis)) {
  $pg = Find-Pg
  if (-not $pg) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
      Fail "PostgreSQL belum ada dan winget tidak tersedia. Pasang PostgreSQL 17 dari https://www.postgresql.org/download/windows/ lalu jalankan lagi."
    }
    Say 'memasang PostgreSQL 17 lewat winget (Windows meminta izin admin)'
    & winget install -e --id PostgreSQL.PostgreSQL.17 --silent --accept-source-agreements --accept-package-agreements
    $pg = Find-Pg
    if (-not $pg) { Fail 'PostgreSQL belum terpasang. Pasang dari https://www.postgresql.org/download/windows/ lalu jalankan lagi.' }
  }
  $major = [int]($pg.Name -replace '\D','')
  $bundle = @{
    18 = 'https://ftp.postgresql.org/pub/postgis/pg18/v3.6.2/win64/postgis-bundle-pg18x64-setup-3.6.2-1.exe';
    17 = 'https://ftp.postgresql.org/pub/postgis/pg17/v3.6.2/win64/postgis-bundle-pg17x64-setup-3.6.2-1.exe';
    16 = 'https://ftp.postgresql.org/pub/postgis/pg16/v3.6.1/win64/postgis-bundle-pg16x64-setup-3.6.1-1.exe'
  }[$major]
  if (-not $bundle) { Fail "PostgreSQL $major belum didukung untuk PostGIS otomatis. Pasang PostgreSQL 17, lalu jalankan lagi." }
  Say "mengunduh installer PostGIS untuk PostgreSQL $major"
  $exe = Join-Path $JJ 'postgis-setup.exe'
  try { Invoke-WebRequest -UseBasicParsing -Uri $bundle -OutFile $exe }
  catch { Fail "Gagal mengunduh PostGIS. Pasang manual: Application Stack Builder > PostgreSQL $major > Spatial Extensions > PostGIS." }
  Write-Host ''
  Write-Host '  Installer PostGIS akan terbuka. Klik Next/I Agree sampai selesai (boleh hapus centang' -ForegroundColor Yellow
  Write-Host '  "Create spatial database"). Starter menunggu sampai installer ditutup.' -ForegroundColor Yellow
  Start-Process -FilePath $exe -Wait
  Remove-Item $exe -ErrorAction SilentlyContinue
  if (-not (Find-PgWithPostgis)) { Fail 'PostGIS belum terpasang. Jalankan START-JAGAJALUR.bat lagi, atau pasang lewat Application Stack Builder.' }
}

& (Join-Path $EnvDir 'python.exe') (Join-Path $Here 'tools\jagajalur.py') @args
exit $LASTEXITCODE
