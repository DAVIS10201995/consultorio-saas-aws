# #27 Comparación: EC2 a mano vs Elastic Beanstalk

Responsable: Persona B. Compara la API del SaaS (EC2 que armamos nosotras, `02-ec2.yaml`) con la app PaaS (`consultorio-paas-env`, #25 y #26).

## Qué hizo cada quien

| Tarea | EC2 del SaaS (IaaS) | Elastic Beanstalk (PaaS) |
|---|---|---|
| Red | Nosotras: VPC propia, subred pública y privadas, rutas, sin NAT (`01-red.yaml`) | Usamos la VPC default; EB solo eligió subred |
| Instancia | Nosotras: AMI AL2023, `t3.micro`, IMDSv2 con hop limit 2, disco cifrado, launch template | EB: launch template y Auto Scaling group de 1; nosotras solo elegimos tipo e IMDSv2 |
| IP pública | Nosotras: IP elástica, para que CloudFront no pierda el origen | EB: IP elástica automática |
| Grupo de seguridad | Nosotras: puerto 80 solo desde la lista de prefijos de CloudFront, sin SSH | EB: lo creó abierto a `0.0.0.0/0`; lo cerramos a mano a nuestra IP |
| Acceso de administración | Nosotras: rol con SSM, Session Manager, sin llaves | No hizo falta entrar; logs desde la consola |
| Rol de la instancia | Nosotras: política mínima a la medida (DynamoDB `PutItem`/`Query`, S3 solo `pg_dump/`) | Política administrada `AWSElasticBeanstalkWebTier` |
| Sistema y runtime | Nosotras: Docker, usuario sin privilegios, `daemon.json` | EB: Python 3.13 ya instalado y mantenido por AWS |
| Proxy web | Nosotras: nginx a mano (IP real desde CloudFront, solo `/api/`, 404 en lo demás) | EB: nginx ya configurado delante de gunicorn |
| Arranque y reinicio de la app | Nosotras: unidades systemd de API y worker, límites de memoria y procesos | EB: lee el `Procfile` y vigila el proceso |
| Despliegue de versiones | Nosotras: construir imagen, cambiar `IMAGEN`, reiniciar el servicio | EB: subir zip y **Deploy**; guarda cada versión para volver atrás |
| Regreso a la versión anterior | Manual: volver a la imagen anterior y reiniciar | Un clic: v2 → v1 en 21 s (#26) |
| Salud | Nosotras: `/health` en nginx y `/api/salud` en Laravel | EB: salud mejorada (Ok / Info / Severe) con eventos |
| Logs | Nosotras: `journalctl` y logs de nginx por Session Manager | EB: **Request logs** desde la consola |
| HTTPS | CloudFront delante, con su certificado `*.cloudfront.net` | Sin HTTPS: limitación documentada, solo datos ficticios |
| Infraestructura como código | Plantillas propias de CloudFormation, revisadas por nosotras | EB genera su propio stack (`awseb-e-...`); no lo escribimos |

## Lo que se ganó y lo que se perdió

**Con EB:**
- Despliegue y regreso de versión en segundos, con historial de versiones.
- Menos piezas que mantener: sistema, runtime y proxy son de AWS.
- Salud y logs sin entrar a la instancia.

**Con EC2 a mano:**
- Control fino de la seguridad: grupo de seguridad solo para CloudFront, rol con permisos mínimos, contenedor sin root, sin SSH.
- Se puede poner detrás de CloudFront con HTTPS y en la misma red que RDS.
- Todo queda en nuestras plantillas, así que se puede revisar y reconstruir igual.

**Riesgos de EB que vimos:**
- Crea el grupo de seguridad abierto a Internet. Hay que cerrarlo, y un cambio de configuración del entorno lo puede volver a abrir.
- Crea recursos por su cuenta (instancia, IP, grupo de seguridad, Auto Scaling, bucket `elasticbeanstalk-*`), que hay que borrar en el #33.
- La política administrada del rol da más de lo que la app necesita.

## Conclusión

EB sirve para una app sencilla que se actualiza seguido: ahorra trabajo de operación y hace fácil volver a una versión anterior. La API del SaaS, con datos de salud, varias organizaciones y conexión a RDS, necesitó el control de la EC2 a mano: red privada, permisos mínimos y acceso solo desde CloudFront.

Evidencias: `25-4-recursos.png` (lo que creó EB), `25-5-sg.png` (grupo de seguridad cerrado a mano), `26-6-eventos-v1.png` (regreso de versión), `14-*` y `17-*` (la EC2 y CloudFront).
