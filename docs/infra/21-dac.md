# #21 Prueba DAC: GRANT y REVOKE (P07)

Responsable: Persona B. Se hace desde la EC2, por Session Manager, contra la RDS.

## Qué se prueba

En PostgreSQL el acceso es **discrecional (DAC)**: el dueño de una tabla decide quién puede usarla, con `GRANT` y `REVOKE`.

| Cuenta | Qué puede hacer |
|---|---|
| `consultorio_migrador` | Dueño del esquema. Crea y modifica tablas (solo migraciones) |
| `consultorio_app` | Lee y escribe datos. No crea, no altera ni borra tablas |
| `postgres_admin` | Usuario maestro de RDS. Miembro de `consultorio_migrador` para administrarlo |

`db/roles.sql` deja privilegios por defecto: lo que crea el migrador, la app lo puede leer y escribir. La prueba quita ese permiso a mano y lo devuelve.

## Preparación

En una sesión nueva de Session Manager:

```bash
EP=consultorio-pg.c7m4kgqqc8wy.us-east-2.rds.amazonaws.com
ADMIN="host=$EP dbname=consultorio user=postgres_admin sslmode=verify-full sslrootcert=/etc/consultorio/rds-ca.pem"
APP="host=$EP dbname=consultorio user=consultorio_app sslmode=verify-full sslrootcert=/etc/consultorio/rds-ca.pem"
```

Cada `psql` pide la contraseña de esa cuenta: la de `postgres_admin` está en Secrets Manager (`rds!db-...`) y la de `consultorio_app` en tu gestor.

## Pasos

**1. Crear la tabla de prueba como el migrador** (admin)

```bash
psql "$ADMIN" -v ON_ERROR_STOP=1 -c "SET ROLE consultorio_migrador" -c "CREATE TABLE prueba_dac (id int PRIMARY KEY, nota text)" -c "INSERT INTO prueba_dac VALUES (1, 'dato ficticio')" -c "\dp prueba_dac"
```

✅ En `Access privileges` aparece `consultorio_app=arwd/consultorio_migrador`: lectura (`r`), inserción (`a`), actualización (`w`) y borrado (`d`), por los privilegios por defecto. 📸 `21-1-grant-inicial.png`

**2. La app lee** (app)

```bash
psql "$APP" -c "SELECT * FROM prueba_dac"
```

✅ Devuelve la fila 1. 📸 `21-2-app-lee.png`

**3. REVOKE** (admin)

```bash
psql "$ADMIN" -c "SET ROLE consultorio_migrador" -c "REVOKE SELECT ON prueba_dac FROM consultorio_app" -c "\dp prueba_dac"
```

✅ El permiso de la app queda como `consultorio_app=awd/...`, sin la `r`. 📸 `21-3-revoke.png`

**4. La app ya no lee, ni puede crear o borrar tablas** (app)

```bash
psql "$APP" -c "SELECT * FROM prueba_dac" -c "CREATE TABLE intento (id int)" -c "DROP TABLE prueba_dac"
```

✅ Tres errores:
- `permission denied for table prueba_dac`
- `permission denied for schema public`
- `must be owner of table prueba_dac`

📸 `21-4-app-denegada.png`

**5. GRANT de nuevo** (admin) y la app vuelve a leer (app)

```bash
psql "$ADMIN" -c "SET ROLE consultorio_migrador" -c "GRANT SELECT ON prueba_dac TO consultorio_app" -c "\dp prueba_dac"
```

```bash
psql "$APP" -c "SELECT * FROM prueba_dac"
```

✅ Vuelve `arwd` y la app lee la fila otra vez. 📸 `21-5-grant.png`

**6. Limpiar** (admin)

```bash
psql "$ADMIN" -c "SET ROLE consultorio_migrador" -c "DROP TABLE prueba_dac"
```

## Resultado (para la matriz P07)

Ejecutada el 2026-11-25 en la RDS de producción; todo salió como se esperaba.

| Identidad | Recurso | Acción | Esperado | Obtenido |
|---|---|---|---|---|
| `consultorio_app` | `prueba_dac` con GRANT | `SELECT` | Permitido | Permitido |
| `consultorio_app` | `prueba_dac` tras REVOKE | `SELECT` | Denegado | Denegado |
| `consultorio_app` | Esquema `public` | `CREATE TABLE` | Denegado | Denegado |
| `consultorio_app` | `prueba_dac` | `DROP TABLE` | Denegado (no es dueño) | Denegado |
| `consultorio_app` | `prueba_dac` tras GRANT | `SELECT` | Permitido | Permitido |

La tabla de prueba solo tiene datos ficticios y se borra al final; las tablas de la app no se tocan.
