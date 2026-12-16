import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from capa_estadistica import nivel, nombre_festivo  # noqa: E402  (definiciones únicas, compartidas con el asistente)

# Uso (desde cualquier carpeta):
#   python pipeline/exportar_datos.py                       -> lee datos/anomalias.csv
#   python pipeline/exportar_datos.py otra_ruta.csv         -> lee ese archivo de alertas
#   python pipeline/exportar_datos.py --raiz otra/carpeta   -> otro proyecto con la misma estructura (lo usan los tests)
# Lee datos/entrada/restaurantes.csv (lista completa de locales, también los que no tienen alertas),
# datos/entrada/ventas_diarias.csv y datos/entrada/calendario.csv.
# Genera web/datos/datos_reales.js (alertas, locales y festivos) y web/datos/ventas.js (ventas para la gráfica).

p = argparse.ArgumentParser()
p.add_argument("anomalias", nargs="?", type=Path, help="CSV de alertas (por defecto datos/anomalias.csv)")
p.add_argument("restaurantes", nargs="?", type=Path, help="maestro de locales (por defecto datos/entrada/restaurantes.csv)")
p.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1], help="carpeta del proyecto")
args = p.parse_args()
entrada = args.raiz / "datos" / "entrada"
carpeta_web = args.raiz / "web" / "datos"
carpeta_web.mkdir(parents=True, exist_ok=True)
ruta = args.anomalias or args.raiz / "datos" / "anomalias.csv"
ruta_restaurantes = args.restaurantes or entrada / "restaurantes.csv"

anomalias = []

# --- 1. Alertas del detector ---------------------------------------------------------------------
with open(ruta, "r", encoding="utf-8-sig") as archivo:
    lector = csv.DictReader(archivo)

    for fila in lector:
        anomalia = {
            "restaurante_id": fila["restaurante_id"],
            "canal": fila["canal"],
            "fecha": fila["fecha"],
            "tipo": fila["tipo"],
            "score": float(fila["score"]),
            "explicacion": fila["explicacion"]
        }
        anomalias.append(anomalia)


# --- 2. Color por score y % de cambio (sacado del texto: es la cifra que se lee en la explicación) ---
def porcentaje(texto, tipo):
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*%", texto)
    if m:
        p = float(m.group(1).replace(",", "."))
    elif "a la mitad" in texto:
        p = 50.0
    else:
        return None        # p. ej. "Subida aislada" sin número
    return -p if tipo == "caida" else p


for a in anomalias:
    a["nivel"] = nivel(a["score"])
    a["pct"] = porcentaje(a["explicacion"], a["tipo"])

# --- 3. Todos los restaurantes (también los que no tienen alertas) --------------------------------
restaurantes = []
if os.path.exists(ruta_restaurantes):
    with open(ruta_restaurantes, "r", encoding="utf-8-sig") as archivo:
        for fila in csv.DictReader(archivo):
            restaurantes.append({
                "restaurante_id": fila["restaurante_id"],
                "provincia": fila.get("provincia") or "",      # como viene en el dataset (p. ej. "la-coruna")
            })
else:
    print(f"AVISO: no encuentro {ruta_restaurantes}; solo saldrán los restaurantes que tienen alertas.")
# Si en el CSV de anomalías hay algún restaurante que no está en la lista, se añade igual
conocidos = {r["restaurante_id"] for r in restaurantes}
for rid in sorted({a["restaurante_id"] for a in anomalias} - conocidos):
    restaurantes.append({"restaurante_id": rid, "provincia": ""})

# --- Guardar para la interfaz ------------------------------------------------------------
with open(carpeta_web / "datos_reales.js", "w", encoding="utf-8") as salida:
    salida.write("// Generado por pipeline/exportar_datos.py desde " + ruta.name + ". No editar a mano.\n")
    salida.write("window.ANOMALIAS = ")
    json.dump(anomalias, salida, ensure_ascii=False, separators=(",", ":"))
    salida.write(";\n")
    salida.write("window.RESTAURANTES = ")
    json.dump(restaurantes, salida, ensure_ascii=False, separators=(",", ":"))
    salida.write(";\n")

# --- 4. Ventas reales diarias para la gráfica ----------------------------------------------------
ruta_ventas = entrada / "ventas_diarias.csv"
if os.path.exists(ruta_ventas):
    from datetime import date
    series, primera, ultima = {}, None, None
    filas_v = []
    with open(ruta_ventas, "r", encoding="utf-8-sig") as archivo:
        for fila in csv.DictReader(archivo):
            filas_v.append((fila["restaurante_id"] + "|" + fila["canal"], fila["fecha"], round(float(fila["ventas"]))))
    fechas = sorted({f for _, f, _ in filas_v})
    inicio = date.fromisoformat(fechas[0])
    n_dias = (date.fromisoformat(fechas[-1]) - inicio).days + 1
    for clave, f, v in filas_v:
        serie = series.setdefault(clave, [None] * n_dias)
        serie[(date.fromisoformat(f) - inicio).days] = v
    with open(carpeta_web / "ventas.js", "w", encoding="utf-8") as salida:
        salida.write("// Ventas reales diarias del dataset (ventas_diarias.csv), una lista por restaurante|canal. No editar.\n")
        salida.write("window.VENTAS = ")
        json.dump({"inicio": fechas[0], "dias": n_dias, "series": series}, salida, separators=(",", ":"))
        salida.write(";\n")
    print(f"ventas.js generado: {len(series)} series de {n_dias} días ({fechas[0]} a {fechas[-1]})")
else:
    print(f"AVISO: no encuentro {ruta_ventas}; la gráfica de ventas no saldrá.")

# --- 5. Festivos, puentes y fines de semana largos --------------------------------------------------
ruta_cal = entrada / "calendario.csv"
festivos = {}
if os.path.exists(ruta_cal):
    with open(ruta_cal, "r", encoding="utf-8-sig") as archivo:
        for fila in csv.DictReader(archivo):
            nombre = nombre_festivo(fila)
            if nombre:   # la interfaz lo muestra con mayúscula inicial ("Festivo nacional")
                festivos.setdefault(fila["provincia"], {})[fila["fecha"]] = nombre[0].upper() + nombre[1:]
    with open(carpeta_web / "datos_reales.js", "a", encoding="utf-8") as salida:
        salida.write("window.FESTIVOS = ")
        json.dump(festivos, salida, ensure_ascii=False, separators=(",", ":"))
        salida.write(";\n")
    print(f"festivos y puentes: {sum(len(v) for v in festivos.values())} días-provincia")
else:
    print(f"AVISO: no encuentro {ruta_cal}; no saldrán festivos.")

cuenta = {}
for a in anomalias:
    cuenta[a["nivel"]] = cuenta.get(a["nivel"], 0) + 1
con_alertas = len({a["restaurante_id"] for a in anomalias})
print(f"datos_reales.js generado con {len(anomalias)} anomalías: {cuenta}")
print(f"{len(restaurantes)} restaurantes en total, {con_alertas} con alguna alerta y {len(restaurantes) - con_alertas} sin ninguna")
