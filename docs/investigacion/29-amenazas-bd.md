# #29 Amenazas a bases de datos relacionales y NoSQL

Responsable: Persona B. Formato de ficha: concepto, fuente, riesgo, control y evidencia. Cada control apunta a algo que ya probamos en el proyecto.

Las fuentes se revisaron como referencia general; antes de entregar, abrir cada enlace y confirmar que sigue vigente.

## Tabla de controles

| # | Amenaza | Aplica a | Riesgo en el consultorio | Control en el proyecto | Evidencia |
|---|---|---|---|---|---|
| 1 | Inyección SQL | PostgreSQL (RDS) | Leer o borrar expedientes de otra organización | Consultas parametrizadas de Laravel; la app no arma SQL con texto del usuario | Código de David; P02 |
| 2 | Inyección NoSQL | DynamoDB | Consultar eventos de otra organización cambiando la clave | La clave (`ORG#...#CITA#...`) la arma el servidor con la organización del usuario autenticado; solo `Query` por clave, sin `Scan` | P08 (`Scan` denegado) |
| 3 | Privilegios excesivos | Las dos | Que un fallo de la app permita borrar tablas o la bitácora | `consultorio_app` sin `CREATE` ni dueño de tablas; rol de la EC2 con **Deny** a `DeleteItem`, `UpdateItem`, `BatchWriteItem` y `DeleteTable` | #21 (P07), P08 |
| 4 | Exposición a Internet | Las dos | Ataques directos a la base (fuerza bruta, fallos del motor) | RDS en subred privada, `PubliclyAccessible: false`, grupo de seguridad solo desde la EC2; DynamoDB solo por IAM, sin llaves en archivos | P06 (`TcpTestSucceeded: False`), #22 |
| 5 | Intercepción de datos en tránsito | PostgreSQL | Robar contraseñas o datos clínicos en la red | `rds.force_ssl=1` y `sslmode=verify-full` con el certificado de AWS | P06 (sin TLS se rechaza) |
| 6 | Robo de datos en reposo | Las dos | Leer discos, snapshots o respaldos | Cifrado con KMS (`aws/rds`, `aws/dynamodb`); bucket de respaldos cifrado y privado; el snapshot restaurado sigue cifrado | #15, #16, #18, #22 |
| 7 | Credenciales filtradas | Las dos | Entrar con la contraseña o llave de alguien | Contraseña maestra en Secrets Manager; la EC2 usa su rol (credenciales temporales); MFA en las cuentas de AWS; contraseñas nunca en el repositorio | #2, P08 |
| 8 | Pérdida o borrado de datos (incluido ransomware) | Las dos | Perder citas y expedientes | Respaldos automáticos y snapshot manual de RDS; PITR en DynamoDB; la EC2 puede subir respaldos pero no leerlos ni borrarlos | #22 (P11), #18 |
| 9 | Fuga entre organizaciones (multi-tenant) | Las dos | Que un consultorio vea los pacientes de otro | Organización tomada del usuario autenticado, llaves foráneas compuestas con `organizacion_id`; en DynamoDB la organización va en la clave | P02, P03 (de David) |
| 10 | Falta de rastro de cambios | Las dos | No saber quién cambió una configuración o un dato | CloudTrail para cambios en AWS; bitácora de citas en DynamoDB que la app no puede borrar ni modificar | #19 (P10), P08 |

## Diferencias entre relacional y NoSQL

- **Control de acceso.** PostgreSQL controla el acceso dentro del motor, con cuentas, `GRANT` y `REVOKE` (DAC). DynamoDB no tiene cuentas propias: todo se controla con políticas de IAM, por acción y por tabla.
- **Inyección.** En SQL el riesgo clásico es mezclar texto del usuario en la consulta. En DynamoDB no hay un lenguaje que inyectar en las llamadas `PutItem` o `Query`, pero sí se puede abusar de una clave o de un filtro que arme el cliente. Por eso la clave la arma el servidor.
- **Red.** RDS vive dentro de nuestra VPC y la protege el grupo de seguridad. DynamoDB es un servicio público de AWS: la protección es la identidad (IAM), no la red.
- **Respaldo.** En RDS se restaura una instancia completa. En DynamoDB se restaura la tabla a cualquier segundo de los últimos 35 días (PITR).

## Fuentes

1. OWASP, *SQL Injection Prevention Cheat Sheet*. https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html
2. OWASP, *Web Security Testing Guide*, sección de inyección NoSQL. https://owasp.org/www-project-web-security-testing-guide/
3. PostgreSQL 17, *Privileges*. https://www.postgresql.org/docs/17/ddl-priv.html
4. AWS, *Using SSL/TLS to encrypt a connection to a DB instance* (RDS). https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.SSL.html
5. AWS, *Security best practices for Amazon DynamoDB*. https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices-security.html
6. AWS, *Point-in-time recovery for DynamoDB*. https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/PointInTimeRecovery.html
