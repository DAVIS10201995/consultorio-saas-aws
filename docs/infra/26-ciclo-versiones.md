# #26 Ciclo v1 → v2 → v1 en Elastic Beanstalk (P09)

Responsable: Persona B (David preparó y desplegó la v2). Entorno: `consultorio-paas-env` (ver `25-eb.md`).

## Qué cambia entre versiones

| Versión | Regla | Caso de referencia (corona, no urgente, recibida el 2027-03-03) |
|---|---|---|
| `v1.0.0` | El laboratorio trabaja de lunes a viernes | `entrega=2027-03-10` |
| `v2.0.0` | También trabaja sábados | `entrega=2027-03-09` |

En cada versión se corre la misma prueba: `paas\pruebas.ps1`.

## 1. v1 → v2 (ya desplegada por David)

Se reconstruye con la consola:

1. **Elastic Beanstalk** > `consultorio-paas-env` > **Events**: anotar la hora de *Environment update is starting* y la de *Environment update completed successfully* de la v2. 📸 `26-1-eventos-v2.png`
2. **Health** en Ok con `v2.0.0` como *Running version*. 📸 `26-2-salud-v2.png`
3. Prueba sobre la v2 (2026-11-29): `/health` 200, referencia `2027-03-09` con `v2.0.0`, cuatro inválidos en 400. 📸 `26-3-pruebas-v2.png`
4. **Logs** > **Request logs** > **Last 100 Lines** > **Download**: guardar el archivo y capturar las líneas del despliegue. 📸 `26-4-logs-v2.png`

## 2. v2 → v1, regreso medido

El regreso a la versión anterior es lo que mide el tiempo de recuperación.

**a. Dejar corriendo la medición** en una ventana de PowerShell, desde la raíz del repositorio. Consulta la app cada 2 segundos y guarda hora, estado y versión:

```powershell
$u = "http://consultorio-paas-env.eba-gjkxq5iy.us-east-2.elasticbeanstalk.com/api/calcular"; $b = '{"tipo":"corona","recepcion":"2027-03-03","urgente":false}'; & { while ($true) { $t = Get-Date -Format "HH:mm:ss"; try { $r = Invoke-RestMethod -Method Post -Uri $u -Body $b -ContentType "application/json" -TimeoutSec 5; "$t OK $($r.version) $($r.entrega)" } catch { "$t FALLA $($_.Exception.Message)" }; Start-Sleep 2 } } | Tee-Object -FilePath medicion-v2-a-v1.txt
```

Debe ir mostrando `OK v2.0.0 2027-03-09`.

**b. Desplegar la v1.** **Elastic Beanstalk** > aplicación `consultorio-paas` > **Application versions** > marcar `v1.0.0` > **Actions** > **Deploy** > entorno `consultorio-paas-env` > **Deploy**. Anotar la hora del clic.

**c. Esperar** a que la medición muestre `OK v1.0.0 2027-03-10` varias veces seguidas y a que **Health** vuelva a Ok. Detener la medición con **Ctrl+C**.

**d. Evidencias**
- 📸 `26-5-medicion.png`: el cambio de `v2.0.0` a `v1.0.0` en la medición, con las fallas si las hubo. El archivo `medicion-v2-a-v1.txt` queda en la raíz del repositorio; no se sube.
- 📸 `26-6-eventos-v1.png`: **Events** del regreso.
- Prueba completa sobre la v1: `paas\pruebas.ps1`. 📸 `26-7-pruebas-v1.png`
- **Logs** > **Request logs** > **Last 100 Lines**. 📸 `26-8-logs-v1.png`
- Revisar que el grupo de seguridad siga con el puerto 80 solo a nuestra IP (ver `25-eb.md`, paso 6).

En instancia única, EB despliega *all at once*: reemplaza la app en la única instancia, así que puede haber segundos sin servicio. Eso es lo que se mide.

## Resultado (para la matriz P09)

| Paso | Inicio | Fin | Tiempo | Fallas vistas por el usuario | Prueba |
|---|---|---|---|---|---|
| v1 → v2 | 17:05:16 | 17:06:14 | 58 s (EB: 53 s) | No medido en vivo (se reconstruye de Events) | ✅ referencia `2027-03-09`, `v2.0.0` |
| v2 → v1 | 17:13:58 | 17:14:19 | 21 s (EB: 17 s) | **Ninguna**: 90 de 90 respuestas en 200 (medición de Persona A, ver abajo) | ✅ referencia `2027-03-10`, `v1.0.0` |

Horas del 2026-11-29, UTC-6, tomadas de **Events** del entorno. Detalle del regreso a v1:

| Hora | Evento |
|---|---|
| 17:13:58 | `Environment update is starting` (clic en Deploy) |
| 17:14:02 | `Deploying new version to instance(s)`, política *All at Once* en 1 instancia |
| 17:14:05 | Arranca la app con el `Procfile` |
| 17:14:13 | `Instance deployment completed successfully` |
| 17:14:19 | `Environment update completed successfully` |
| 17:15:25 | Salud de vuelta en Ok |

El cambio a v2 (17:05) incluyó además una actualización de configuración del entorno (`Updating environment ... configuration settings`), por eso tardó más. Un cambio de configuración puede rehacer el grupo de seguridad: se revisó que el puerto 80 siguiera limitado a nuestra IP.

### Medición en vivo del regreso a v1

Persona A corrió `pruebas\disponibilidad.ps1` contra el entorno de EB durante el regreso (commit `c9f7cb5`, archivo `pruebas/resultados/disponibilidad-20261129-171343.csv`):

- De 17:13:44 a 17:16:45: **90 consultas, 90 respuestas 200, 0 fallas.** Cubre todo el despliegue (17:13:58 a 17:14:19).
- La única señal del cambio: la consulta que terminó a las 17:14:13 tardó **4 segundos** (las demás, ~115 ms). Coincide con el arranque de la v1 por el `Procfile` (17:14:05) y el fin del despliegue en la instancia (17:14:13).

La medición propia de Persona B (`medicion-v2-a-v1.txt`) empezó a las 17:16:46, después del cambio; solo confirma la v1 estable (30 de 30 `OK v1.0.0`).

El cambio v1 → v2 de las 17:05 no tuvo medición en vivo: el archivo `disponibilidad-20261129-165709.csv` termina a las 16:57.

**Conclusión P09:** con una sola instancia y la política *All at Once*, el regreso a la versión anterior tomó 21 s según EB y el usuario no vio errores, solo una respuesta lenta de 4 s.

**Tiempo de recuperación** = desde el clic en **Deploy** de la v1 hasta la primera respuesta `OK v1.0.0` de la medición.
