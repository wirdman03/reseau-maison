$ErrorActionPreference = 'Stop'
$Source = Split-Path -Parent $PSScriptRoot
if (!$env:RESEAU_BUILD_ROOT) { $env:RESEAU_BUILD_ROOT = Join-Path $env:LOCALAPPDATA 'ReseauMaisonBuild' }
python "$Source/build.py"
if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed' }
python "$Source/script/prepare_runtime.py" --platform win
if ($LASTEXITCODE -ne 0) { throw 'Runtime preparation failed' }
python "$Source/script/prepare_build.py"
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
Push-Location $env:RESEAU_BUILD_ROOT
try {
  npm test
  if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
  npx electron-builder --win nsis zip --x64 --publish never
  if ($LASTEXITCODE -ne 0) { throw 'Packaging failed' }
} finally { Pop-Location }
