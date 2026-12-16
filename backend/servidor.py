"""
servidor.py · Sirve la interfaz y expone la IA generativa
  GET  /api/estado     -> ¿hay clave?, modelo, nº de anomalías cargadas
  POST /api/explicar   -> explicación estructurada de la alerta seleccionada
  POST /api/preguntar  -> respuesta a una pregunta libre sobre esa misma alerta
===========================================================================
Uso (desde la carpeta del proyecto):
    python backend/servidor.py         # http://localhost:8000
    python backend/servidor.py 8080    # otro puerto

  - Abrir SIEMPRE http://localhost:8000 (no con doble clic en index.html: sin servidor no hay IA).
  - La clave de la API nunca llega al navegador: solo la conoce este proceso
    (ANTHROPIC_API_KEY en el entorno o en un archivo .env de esta carpeta).
  - Solo escucha en 127.0.0.1 (no accesible desde otros equipos).
"""
from __future__ import annotations

import json
import os
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import asistente
import capa_estadistica
import datos_anomalias

RAIZ = Path(__file__).resolve().parents[1]   # carpeta del proyecto (backend/ está dentro)
ENTRADA = RAIZ / "datos" / "entrada"
ANOMALIAS = datos_anomalias.cargar_anomalias(os.environ.get("ANOMALIAS_CSV", RAIZ / "datos" / "anomalias.csv"))
# Capa estadística: ventas reales del dataset -> hechos de cada alerta (lo que la IA explica).
# Si falta ventas_diarias.csv el asistente funciona igual, pero sin cifras verificadas.
FUENTES = capa_estadistica.cargar_fuentes(
    os.environ.get("VENTAS_CSV", ENTRADA / "ventas_diarias.csv"),
    os.environ.get("CALENDARIO_CSV", ENTRADA / "calendario.csv"),
    os.environ.get("RESTAURANTES_CSV", ENTRADA / "restaurantes.csv"),
    ANOMALIAS,
    os.environ.get("DETALLE_CSV", RAIZ / "datos" / "anomalias_detalle.csv"))
CANALES = {"sala", "autoking", "domicilio"}
TIPOS = {"caida", "subida"}
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_BODY = 100_000


def _validar(p: dict) -> dict:
    loc, canal, tipo, fechas = p.get("restaurante_id"), p.get("canal"), p.get("tipo"), p.get("fechas")
    if not isinstance(loc, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", loc):
        raise ValueError("restaurante_id no válido")
    if canal not in CANALES:
        raise ValueError("canal no válido")
    if tipo not in TIPOS:
        raise ValueError("tipo no válido (caida|subida)")
    if not isinstance(fechas, list) or not 1 <= len(fechas) <= 500 or not all(isinstance(f, str) and ISO.match(f) for f in fechas):
        raise ValueError("fechas debe ser una lista de 1-500 fechas AAAA-MM-DD")
    return {"restaurante_id": loc, "canal": canal, "tipo": tipo, "fechas": fechas}


def _validar_pregunta(p: dict) -> tuple[str, list[dict[str, str]]]:
    pregunta = p.get("pregunta")
    if not isinstance(pregunta, str) or not pregunta.strip() or len(pregunta) > 500:
        raise ValueError("pregunta no válida (1-500 caracteres)")
    historial = p.get("historial") or []
    if not isinstance(historial, list):
        raise ValueError("historial debe ser una lista")
    limpio = [{"rol": "usuario" if m.get("rol") == "usuario" else "asistente", "texto": str(m.get("texto", ""))[:1000]}
              for m in historial[-10:] if isinstance(m, dict)]
    return pregunta.strip(), limpio


class Manejador(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(RAIZ / "web"), **k)   # solo la web: ni datos ni código

    # --- estáticos: no se sirven scripts Python ni archivos ocultos -----------------
    def do_GET(self):
        ruta = self.path.split("?")[0]
        if ruta == "/api/estado":
            try:
                clave = len(asistente._obtener_clave())  # solo la longitud, nunca la clave
            except Exception:  # noqa: BLE001
                clave = 0
            return self._json(200, {"anomalias_cargadas": len(ANOMALIAS), "modelo": asistente.MODELO,
                                    "url_api": asistente.URL_API, "clave_encontrada": clave > 0,
                                    "clave_longitud": clave, "capa_estadistica": FUENTES is not None})
        if ruta.endswith((".py", ".pyc", ".env")) or "/." in ruta:
            return self.send_error(404)
        return super().do_GET()

    # --- API ------------------------------------------------------------------------
    def do_POST(self):
        if self.path not in ("/api/explicar", "/api/preguntar"):
            return self.send_error(404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > MAX_BODY:
                return self._json(413, {"error": "petición demasiado grande"})
            p = json.loads(self.rfile.read(n) or b"{}")
            v = _validar(p)
            if self.path == "/api/preguntar":
                pregunta, historial = _validar_pregunta(p)
            usar_ia = p.get("usar_ia", True)
            if not isinstance(usar_ia, bool):
                raise ValueError("usar_ia debe ser true o false")
        except (ValueError, json.JSONDecodeError) as e:
            return self._json(400, {"error": str(e)})

        # Solo la alerta seleccionada: su fila de anomalias.csv + lo que el usuario ve en pantalla
        anomalia = datos_anomalias.buscar_anomalia(ANOMALIAS, v["restaurante_id"], v["canal"], v["tipo"], v["fechas"])
        # alerta_interfaz se sanea (lista blanca) dentro de asistente.construir_contexto
        extra = {"audiencia": "gerente del local" if p.get("modo") == "gerente" else "dirección",
                 "alerta_interfaz": p.get("alerta_interfaz")}
        try:
            if self.path == "/api/preguntar":
                res = asistente.responder_pregunta(anomalia, ANOMALIAS, pregunta, historial, extra=extra, fuentes=FUENTES)
            else:
                res = asistente.explicar_anomalia(anomalia, ANOMALIAS, usar_ia=usar_ia, extra=extra, fuentes=FUENTES)
                res.pop("contexto", None)  # no hace falta devolverlo al navegador
        except Exception as e:  # noqa: BLE001
            print(f"[servidor] error: {e}", file=sys.stderr)
            return self._json(502, {"error": f"{type(e).__name__}: {e}"})
        self._json(200, res)

    def _json(self, codigo: int, obj: dict):
        cuerpo = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)


if __name__ == "__main__":
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Radar de ventas en http://localhost:{puerto}   ({len(ANOMALIAS)} anomalías cargadas, modelo: {asistente.MODELO})")
    print("Capa estadística: " + ("ventas_diarias.csv cargado" if FUENTES else "SIN ventas_diarias.csv (la IA no tendrá cifras verificadas)"))
    print("Comprobar la conexión:  http://localhost:%d/api/estado" % puerto)
    ThreadingHTTPServer(("127.0.0.1", puerto), Manejador).serve_forever()
