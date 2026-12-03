# #22 Respaldo y restauración (P11)

Responsable: Persona B. RDS por la consola; consultas desde la EC2 por Session Manager.

## Qué se prueba

| Servicio | Respaldo | Restauración | Comparación |
|---|---|---|---|
| RDS `consultorio-pg` | Snapshot manual | Instancia temporal `consultorio-pg-restaurada` | Una cita y una huella (`md5`) de `citas` y `pacientes` en las dos bases |
| DynamoDB `consultorio-bitacora-citas` | Recuperación a un punto en el tiempo (PITR), ya activa | Tabla temporal `consultorio-bitacora-restaurada` | Un evento de la bitácora en las dos tablas |

**Costo.** La instancia y la tabla temporales se cobran mientras existan; se borran al terminar (paso 5 y paso 9). El snapshot manual se guarda hasta el retiro (#33).

**No uses la app entre el paso 1 y el paso 4.** Si se crea o cambia una cita después del snapshot, las huellas ya no coinciden.

## RDS

### 1. Anotar los datos del original

En la EC2:

```bash
EP=consultorio-pg.c7m4kgqqc8wy.us-east-2.rds.amazonaws.com
cat > /tmp/compara.sql <<'SQL'
SELECT 'citas' AS tabla, count(*), md5(string_agg(c::text, '|' ORDER BY c.id)) FROM citas c
UNION ALL
SELECT 'pacientes', count(*), md5(string_agg(p::text, '|' ORDER BY p.id)) FROM pacientes p;
SELECT * FROM citas ORDER BY id LIMIT 1;
SQL
psql "host=$EP dbname=consultorio user=consultorio_app sslmode=verify-full sslrootcert=/etc/consultorio/rds-ca.pem" -f /tmp/compara.sql
```

Pide la contraseña de `consultorio_app`. 📸 `22-1-original.png`

### 2. Snapshot manual

1. Consola > **RDS** > **Databases** > `consultorio-pg`.
2. **Actions** > **Take snapshot**. Nombre: `consultorio-pg-p11`.
3. Esperar a que el snapshot quede **Available** (5 a 10 minutos), en **Snapshots** > **Manual**.

📸 `22-2-snapshot.png`: el snapshot con estado Available y `Encrypted: Yes`.

### 3. Restaurar en una instancia temporal

Antes, abre `consultorio-pg` y anota de sus pestañas:
- **Connectivity & security**: el **DB subnet group** y el **VPC security group**.
- **Configuration**: el **DB parameter group** (el que tiene `rds.force_ssl=1`).

Después: **Snapshots** > `consultorio-pg-p11` > **Actions** > **Restore snapshot**.

| Campo | Valor |
|---|---|
| DB instance identifier | `consultorio-pg-restaurada` |
| Deployment | Single-AZ |
| Instance class | `db.t4g.micro` |
| DB subnet group | El mismo que `consultorio-pg` |
| Public access | **No** |
| VPC security group | Quitar `default` y elegir el mismo que `consultorio-pg` |
| DB parameter group | El mismo que `consultorio-pg` |
| Backup retention | 0 días, si lo deja (es temporal) |
| Deletion protection | Desactivada |

Lo demás sin cambios. **Restore DB instance** y esperar **Available** (10 a 15 minutos).

La restaurada hereda el cifrado del snapshot y, con el mismo grupo de seguridad y parameter group, solo acepta a la EC2 y solo por TLS. Las cuentas y contraseñas son las del momento del snapshot.

📸 `22-3-restaurada.png`: las dos instancias en la lista.

### 4. Comparar

Copia el **Endpoint** de `consultorio-pg-restaurada` (pestaña Connectivity) y, en la EC2:

```bash
EP2=consultorio-pg-restaurada.xxxxxxxx.us-east-2.rds.amazonaws.com
psql "host=$EP2 dbname=consultorio user=consultorio_app sslmode=verify-full sslrootcert=/etc/consultorio/rds-ca.pem" -f /tmp/compara.sql
```

✅ Mismos `count` y mismas huellas `md5` que en el paso 1, y la misma cita. 📸 `22-4-restaurada-compara.png`

El certificado se verifica igual porque la CA de la región es la misma.

### 5. Borrar la instancia temporal

**Databases** > `consultorio-pg-restaurada` > **Actions** > **Delete**:
- Desmarcar **Create final snapshot**.
- Desmarcar **Retain automated backups**.
- Escribir `delete me`.

📸 `22-5-borrada.png`. Anotar las horas: snapshot creado, restauración lista y comparación.

## DynamoDB

### 6. Elegir un evento de la bitácora

Consola > **DynamoDB** > **Tables** > `consultorio-bitacora-citas` > **Explore table items** > **Run**. Elige un elemento y anota su `PK`, su `SK` y sus atributos. 📸 `22-6-original.png`

### 7. Restaurar a un punto en el tiempo

1. En la tabla > pestaña **Backups** > **Restore** (en *Point-in-time recovery*).
2. **New table name:** `consultorio-bitacora-restaurada`.
3. **Restore to:** *Latest restore date*.
4. **Encryption:** *AWS managed key* (`aws/dynamodb`), igual que la original.
5. **Restore** y esperar a que la tabla quede **Active**. Puede tardar 20 minutos o más aunque la tabla sea pequeña.

📸 `22-7-restaurando.png`

### 8. Comparar

En `consultorio-bitacora-restaurada` > **Explore table items** > **Query**: `PK` igual al anotado y `SK` igual al anotado.

✅ El mismo elemento con los mismos atributos. 📸 `22-8-restaurada-compara.png`

La comparación se hace en la consola: el rol de la EC2 solo tiene permisos sobre la tabla original, y así debe quedar.

### 9. Borrar la tabla temporal

`consultorio-bitacora-restaurada` > **Actions** > **Delete table**. Desmarcar la creación de un respaldo y confirmar. 📸 `22-9-borrada.png`

## Resultado (para la matriz P11)

Datos del original (2026-12-03, antes del snapshot):

| Tabla | Filas | `md5` |
|---|---|---|
| `citas` | 153 | `3c171a537d92f0f87532fa552eddae35` |
| `pacientes` | 121 | `99014d25acac20222f0408ec7baf45c6` |

Primera cita: `id 1`, organización 1, "Limpieza dental", 2026-11-02 15:00 UTC, `completada`.

RDS restaurada (`consultorio-pg-restaurada`, desde el snapshot `consultorio-pg-p11-dic`): **153 citas y 121 pacientes, con las mismas huellas `md5`** y la misma primera cita. La conexión fue con `verify-full`, así que la copia también exige TLS con certificado válido.

Eventos de RDS de la restauración (2026-12-03, UTC-6):

| Hora | Evento |
|---|---|
| 15:05 | `Restored from snapshot consultorio-pg-p11-dic` |
| 15:06 a 15:09 | Respaldo automático inicial de la instancia nueva |
| 15:09 a 15:10 | Aplica el parameter group `consultorio-pg` (con `rds.force_ssl=1`) y reinicia |
| 15:10 | `DB instance restarted`: lista para conectarse |

Después de comparar se borraron `consultorio-pg-restaurada` (sin snapshot final ni respaldos retenidos) y la tabla `consultorio-bitacora-restaurada`.

El snapshot `consultorio-pg-p11` del 2026-11-25 no se usó: era anterior a los datos de la comparación.

DynamoDB (2026-12-03): la tabla restaurada por PITR tenía los mismos elementos, con los mismos `PK`, `SK` y atributos, que la original.

| Servicio | Respaldo | Restaurado en | Comparación | Tiempo hasta restaurar | Resultado |
|---|---|---|---|---|---|
| RDS | Snapshot `consultorio-pg-p11` | `consultorio-pg-restaurada` | Conteo y `md5` de `citas` y `pacientes`, y una cita | | |
| DynamoDB | PITR | `consultorio-bitacora-restaurada` | Un evento por `PK` y `SK` | | |

## Retiro (#33)

Borrar el snapshot manual `consultorio-pg-p11`: CloudFormation no lo creó, así que no se borra con el stack.
