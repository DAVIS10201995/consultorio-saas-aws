# Empaqueta la app para Elastic Beanstalk: dist\paas-<version>.zip
# Uso (desde la carpeta paas): powershell -ExecutionPolicy Bypass -File empaquetar.ps1
$version = (Select-String -Path "$PSScriptRoot\application.py" -Pattern '^VERSION = "(.+)"').Matches[0].Groups[1].Value
$dist = Join-Path $PSScriptRoot "dist"
New-Item -ItemType Directory -Force -Path $dist | Out-Null
$zip = Join-Path $dist "paas-$version.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "$PSScriptRoot\application.py", "$PSScriptRoot\requirements.txt", "$PSScriptRoot\Procfile" -DestinationPath $zip
Write-Host "Paquete listo: $zip"
