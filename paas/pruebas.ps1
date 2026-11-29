# Pruebas de la app PaaS: salud, caso de referencia (para comparar v1 y v2) y entradas inválidas.
# Uso: powershell -ExecutionPolicy Bypass -File paas\pruebas.ps1 [-Base http://localhost:8081]
param([string]$Base = "http://localhost:8081")

function Llamar([string]$Metodo, [string]$Ruta, $Cuerpo) {
    $p = @{ Method = $Metodo; Uri = "$Base$Ruta"; ContentType = "application/json"; UseBasicParsing = $true }
    if ($null -ne $Cuerpo) { $p.Body = ($Cuerpo | ConvertTo-Json -Compress) }
    try {
        $r = Invoke-WebRequest @p
        return [pscustomobject]@{ Estado = [int]$r.StatusCode; Datos = ($r.Content | ConvertFrom-Json) }
    } catch {
        $resp = $_.Exception.Response
        if ($resp) { return [pscustomobject]@{ Estado = [int]$resp.StatusCode; Datos = $null } }
        throw
    }
}

$r = Llamar "GET" "/health" $null
Write-Host "GET /health -> $($r.Estado) $($r.Datos | ConvertTo-Json -Compress)"

# Caso de referencia: corona, no urgente, recibida el miércoles 3 de marzo de 2027.
# v1 (lunes a viernes) -> 2027-03-10   |   v2 (también sábados) -> 2027-03-09
$r = Llamar "POST" "/api/calcular" @{ tipo = "corona"; recepcion = "2027-03-03"; urgente = $false }
Write-Host "Caso de referencia -> $($r.Estado)  entrega=$($r.Datos.entrega)  version=$($r.Datos.version)"

$invalidos = @(
    @{ tipo = "implante"; recepcion = "2027-03-03"; urgente = $false },
    @{ tipo = "corona"; recepcion = "03/03/2027"; urgente = $false },
    @{ tipo = "corona"; recepcion = "2020-01-01"; urgente = $false },
    @{ tipo = "puente"; recepcion = "2027-03-03"; urgente = $true }
)
foreach ($c in $invalidos) {
    $r = Llamar "POST" "/api/calcular" $c
    Write-Host "Invalido $($c | ConvertTo-Json -Compress) -> $($r.Estado) (esperado 400)"
}
