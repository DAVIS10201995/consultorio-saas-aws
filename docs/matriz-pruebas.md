# #31 Matriz de pruebas P01 a P11

Entorno: AWS us-east-2. SaaS en `https://d2jl6a8fvk3fdl.cloudfront.net`; app PaaS en `consultorio-paas-env` (Elastic Beanstalk). Todos los usuarios y datos son ficticios.

P01 a P04: Persona A. P05 a P11: Persona B. El detalle de cada prueba está en la guía indicada.

| Prueba | Identidad | Acción / recurso | Resultado esperado | Resultado obtenido | Evidencia |
|---|---|---|---|---|---|
| **P01** Flujo de citas y bitácora | `dentista1@sonrisa.test` (capturista y dentista, Sonrisa) | Crea una cita (`POST /api/citas`) y la pasa por confirmada → en atención → completada | 201 al crear y 200 en cada cambio, dentro de Sonrisa | ✅ 201 y 200 en los tres cambios | `pruebas\bitacora.ps1` |
| P01 | `lector@sonrisa.test` (lector, Sonrisa) | Historial de la cita desde DynamoDB (`GET /api/citas/{id}/historial`) | 200 con los eventos en orden | ✅ 200, 4 eventos en orden, fechas con microsegundos | `bitacora.ps1` |
| **P02** RBAC dentro de la organización | `lector@sonrisa.test` | Consulta un paciente propio (`GET /api/pacientes/{id}`) | 200 | ✅ 200 | `pruebas\aislamiento.ps1` |
| P02 | `lector@sonrisa.test` | Intenta modificarlo (`PUT /api/pacientes/{id}`) | 403 y sin cambios | ✅ 403, nombre sin cambios | `aislamiento.ps1` |
| **P03** Aislamiento entre organizaciones | `capturista@norte.test` (capturista, Norte) | Consulta un paciente de Sonrisa por id | 404, sin revelar que existe | ✅ 404 | `aislamiento.ps1` |
| P03 | `capturista@norte.test` | Intenta modificar ese paciente | 404 | ✅ 404 | `aislamiento.ps1` |
| P03 | `capturista@norte.test` | Lo busca por nombre en su listado | 0 resultados | ✅ 0 | `aislamiento.ps1` |
| P03 | `capturista@norte.test` | Historial de una cita de Sonrisa | 404 | ✅ 404 | `bitacora.ps1` |
| **P04** Autenticación, validación y límite | Sin sesión | `GET /api/pacientes` sin token | 401 | ✅ 401 | `aislamiento.ps1` |
| P04 | `capturista@sonrisa.test` | Crea un paciente con nombre vacío | 422 y nada guardado | ✅ 422 | `aislamiento.ps1` |
| P04 | Sin sesión (correo inexistente) | 6 inicios de sesión fallidos seguidos | 401 ×5 y 429 en el sexto | ✅ 401 ×5 y 429 | `pruebas\endurecimiento.ps1` |
| **P05** Frontend privado con OAC y HTTPS | Cualquiera en Internet | `index.html` directo en S3 | 403 | ✅ 403 | `17-s3-directo.png` (`docs/infra/17-cdn.md`) |
| P05 | Cualquiera en Internet | El mismo archivo por CloudFront | 200 con HSTS y CSP | ✅ 200 con `strict-transport-security` y `content-security-policy` | `17-cloudfront.png` |
| P05 | Cualquiera en Internet | `http://` a CloudFront | 301 a `https://` | ✅ 301 | `17-http.png` |
| **P06** RDS con TLS y origen restringido | `consultorio_app` desde la EC2 | Conexión con `sslmode=disable` | Rechazada (`no encryption`) | ✅ Rechazada | `15-sin-tls.png` (`docs/infra/15-16-18-datos.md`) |
| P06 | `consultorio_app` desde la EC2 | Conexión con `verify-full` | `ssl = t`, TLS 1.2 o 1.3 | ✅ TLS activo | `15-con-tls.png` |
| P06 | Computadora en Internet | `Test-NetConnection` al puerto 5432 | Sin conexión | ✅ `TcpTestSucceeded: False` | `15-desde-fuera.png` |
| **P07** DAC en PostgreSQL | `consultorio_app` | `SELECT` en `prueba_dac` con GRANT | Permitido | ✅ Permitido | `21-2-app-lee.png` (`docs/infra/21-dac.md`) |
| P07 | `consultorio_app` | `SELECT` tras `REVOKE` | Denegado | ✅ `permission denied for table` | `21-4-app-denegada.png` |
| P07 | `consultorio_app` | `CREATE TABLE` en `public` | Denegado | ✅ `permission denied for schema public` | `21-4-app-denegada.png` |
| P07 | `consultorio_app` | `DROP TABLE prueba_dac` | Denegado | ✅ `must be owner` | `21-4-app-denegada.png` |
| P07 | `consultorio_app` | `SELECT` tras volver a dar GRANT | Permitido | ✅ Permitido | `21-5-grant.png` |
| **P08** DynamoDB con permisos mínimos | Rol de la EC2 `consultorio-ec2-api` | `PutItem` condicional y `Query` | Permitidos | ✅ `PUT OK` y elemento devuelto | `16-dynamodb.png` (`docs/infra/15-16-18-datos.md`) |
| P08 | Rol de la EC2 | `DeleteItem` | Denegado explícitamente | ✅ `AccessDeniedException ... explicit deny` | `16-dynamodb.png` |
| P08 | Rol de la EC2 | `Scan` | Denegado | ✅ Denegado | `16-dynamodb.png` |
| **P09** Ciclo de versiones en EB | Persona B (consola) | Despliegue v1 → v2 | Referencia `2027-03-09` con `v2.0.0` | ✅ En 58 s según EB | `26-1-eventos-v2.png`, `26-3-pruebas-v2.png` (`docs/infra/26-ciclo-versiones.md`) |
| P09 | Persona B (consola) | Regreso v2 → v1 con medición en vivo | Referencia `2027-03-10` con `v1.0.0`, sin caída | ✅ 21 s según EB; 90 de 90 respuestas en 200, una lenta de 4 s | `26-6-eventos-v1.png`, `pruebas/resultados/disponibilidad-20261129-171343.csv` |
| **P10** Rastro de una solicitud web | Usuario por CloudFront | Inicio de sesión, listado de pacientes y cierre de sesión | Cada petición aparece en el registro de nginx con su identificador y sin secretos | ✅ Líneas con IP del usuario, ruta, estado (401, 200, 204), tiempo y `req_id`; sin tokens ni contraseñas | `10-nginx-log.png` |
| P10 Rastro en CloudTrail | Persona B (rol `AccountFullAccessRole` vía Builder ID) | Agregar y quitar una regla del grupo de seguridad de la EC2 | Ambos eventos con identidad, hora y regla | ✅ `AuthorizeSecurityGroupIngress` y `RevokeSecurityGroupIngress`, misma regla, 58 s de diferencia | `19-cloudtrail-agregar.png`, `19-cloudtrail-quitar.png` (`docs/infra/19-dns-cloudtrail.md`) |
| **P11** Respaldo y restauración | Persona B (consola) y `consultorio_app` | Snapshot de RDS restaurado en instancia temporal | Mismas filas y huellas `md5` en `citas` y `pacientes` | ✅ 153 citas y 121 pacientes, huellas idénticas | `22-1-original.png`, `22-4-restaurada-compara.png` (`docs/infra/22-respaldos.md`) |
| P11 | Persona B (consola) | PITR de DynamoDB en tabla temporal | Mismos elementos | ✅ Mismos `PK`, `SK` y atributos | `22-6-original.png`, `22-8-restaurada-compara.png` |

## Pruebas complementarias (Persona B)

| Identidad | Acción / recurso | Resultado esperado | Resultado obtenido | Evidencia |
|---|---|---|---|---|
| Rol de la EC2 | Subir a `pg_dump/` del bucket de respaldos; listar y descargar | Subir sí; listar y descargar no | ✅ | `18-respaldos.png` |
| Celular con datos móviles | `/health` de la app de EB | Sin respuesta (puerto 80 solo a nuestra IP) | ✅ | `25-6-otra-red.png` (`docs/infra/25-eb.md`) |

## Limitaciones documentadas

- CloudFront → EC2 va por HTTP (sin dominio propio no hay certificado para el origen). `docs/infra/17-cdn.md`
- La app de Elastic Beanstalk no tiene HTTPS; por eso solo acepta nuestra IP y usa datos ficticios. `docs/infra/25-eb.md`
- El cambio v1 → v2 no se midió en vivo; su tiempo sale de los eventos de EB.
