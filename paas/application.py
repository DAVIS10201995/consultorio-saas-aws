"""Calculadora de tiempos de entrega de un laboratorio dental (reglas ficticias).

Aplicación PaaS de la práctica, independiente del SaaS. Se despliega en
AWS Elastic Beanstalk (plataforma Python). Sin base de datos.
"""
import logging
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Flask, jsonify, render_template_string, request

VERSION = "v2.0.0"

# Regla de negocio de la versión: días que trabaja el laboratorio (0 = lunes ... 6 = domingo).
DIAS_LABORABLES = {0, 1, 2, 3, 4, 5}  # v2: el laboratorio también trabaja los sábados

DIAS_POR_TRABAJO = {"corona": 5, "puente": 8, "guarda": 3}
DESCUENTO_URGENTE = 2
ZONA = ZoneInfo("America/Mexico_City")

application = Flask(__name__)
application.config["MAX_CONTENT_LENGTH"] = 1024  # las peticiones son pequeñas

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("entregas")


class EntradaInvalida(ValueError):
    pass


def validar(datos):
    if not isinstance(datos, dict):
        raise EntradaInvalida("Se esperaba un objeto JSON")

    tipo = datos.get("tipo")
    if tipo not in DIAS_POR_TRABAJO:
        raise EntradaInvalida("tipo debe ser: " + ", ".join(DIAS_POR_TRABAJO))

    try:
        recepcion = date.fromisoformat(str(datos.get("recepcion", "")))
    except ValueError:
        raise EntradaInvalida("recepcion debe ser una fecha AAAA-MM-DD")

    hoy = datetime.now(ZONA).date()
    if recepcion < hoy:
        raise EntradaInvalida("recepcion no puede estar en el pasado")
    if recepcion > hoy + timedelta(days=365):
        raise EntradaInvalida("recepcion no puede ser de más de un año en el futuro")

    urgente = datos.get("urgente", False)
    if not isinstance(urgente, bool):
        raise EntradaInvalida("urgente debe ser true o false")
    if urgente and tipo != "corona":
        raise EntradaInvalida("solo las coronas aceptan servicio urgente")

    return tipo, recepcion, urgente


def calcular_entrega(tipo, recepcion, urgente):
    """Cuenta días laborables a partir del día siguiente a la recepción."""
    dias = DIAS_POR_TRABAJO[tipo] - (DESCUENTO_URGENTE if urgente else 0)
    fecha = recepcion
    while dias > 0:
        fecha += timedelta(days=1)
        if fecha.weekday() in DIAS_LABORABLES:
            dias -= 1
    return fecha


@application.after_request
def cabeceras_seguridad(respuesta):
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Referrer-Policy"] = "no-referrer"
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


@application.get("/health")
def salud():
    # No revela versión, configuración ni variables de entorno.
    return jsonify(estado="ok")


@application.post("/api/calcular")
def api_calcular():
    inicio = time.perf_counter()
    try:
        tipo, recepcion, urgente = validar(request.get_json(silent=True))
    except EntradaInvalida as e:
        log.info("calculo rechazado motivo=%r", str(e))
        return jsonify(error=str(e), version=VERSION), 400

    entrega = calcular_entrega(tipo, recepcion, urgente)
    log.info(
        "calculo tipo=%s urgente=%s recepcion=%s entrega=%s version=%s ms=%.1f",
        tipo, urgente, recepcion, entrega, VERSION, (time.perf_counter() - inicio) * 1000,
    )
    return jsonify(
        tipo=tipo,
        urgente=urgente,
        recepcion=recepcion.isoformat(),
        entrega=entrega.isoformat(),
        version=VERSION,
    )


PAGINA = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Entregas del laboratorio</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:560px;margin:40px auto;padding:0 16px;color:#1c2430}
 label{display:block;margin:12px 0 4px} select,input,button{padding:6px 8px}
 .res{margin-top:16px;padding:12px;background:#eef3f8} .err{color:#b00020} small{color:#5a6573}
</style></head><body>
<h2>Tiempo de entrega del laboratorio dental</h2>
<small>Versión {{ version }} · reglas ficticias de práctica</small>
<form id="f">
 <label>Tipo de trabajo</label>
 <select name="tipo"><option value="corona">Corona</option><option value="puente">Puente</option><option value="guarda">Guarda oclusal</option></select>
 <label>Fecha de recepción</label><input type="date" name="recepcion" required>
 <label><input type="checkbox" name="urgente"> Urgente (solo coronas)</label>
 <p><button>Calcular</button></p>
</form>
<div id="r"></div>
<script>
document.getElementById('f').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = e.target, r = document.getElementById('r');
  const res = await fetch('/api/calcular', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({tipo: f.tipo.value, recepcion: f.recepcion.value, urgente: f.urgente.checked})});
  const d = await res.json();
  r.className = res.ok ? 'res' : 'res err';
  r.textContent = res.ok ? `Entrega estimada: ${d.entrega} (versión ${d.version})` : `Error: ${d.error}`;
});
</script></body></html>"""


@application.get("/")
def inicio():
    return render_template_string(PAGINA, version=VERSION)


if __name__ == "__main__":
    application.run(host="127.0.0.1", port=8000)
