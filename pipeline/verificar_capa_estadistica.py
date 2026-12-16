"""
Verificación rápida de la capa estadística con los DATOS REALES (backtesting de las alertas).

Para una muestra de alertas de anomalias.csv calcula los hechos con ventas_diarias.csv y cuenta
cuántas confirman las ventas reales, por gravedad. Sirve para:
  - comprobar que el pipeline estadística -> IA funciona con el dataset completo (sin NaN, JSON válido);
  - revisar falsos positivos: alertas que las ventas reales no confirman.

Uso (desde la carpeta del proyecto):
    python pipeline/verificar_capa_estadistica.py            # muestra de 1.000 alertas
    python pipeline/verificar_capa_estadistica.py --n 0      # todas (unos minutos)
"""
import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

import capa_estadistica as ce  # noqa: E402
import datos_anomalias  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--n", type=int, default=1000, help="tamaño de la muestra (0 = todas)")
p.add_argument("--semilla", type=int, default=42)
args = p.parse_args()

t0 = time.time()
anom = datos_anomalias.cargar_anomalias(RAIZ / "datos" / "anomalias.csv")
entrada = RAIZ / "datos" / "entrada"
fuentes = ce.cargar_fuentes(entrada / "ventas_diarias.csv", entrada / "calendario.csv",
                            entrada / "restaurantes.csv", anom, RAIZ / "datos" / "anomalias_detalle.csv")
if fuentes is None:
    sys.exit("No encuentro datos/entrada/ventas_diarias.csv")
print(f"Datos cargados en {time.time() - t0:.1f} s: {len(fuentes.indice)} series local|canal, {len(anom)} alertas")

muestra = anom if args.n <= 0 or args.n >= len(anom) else anom.sample(args.n, random_state=args.semilla)
t0 = time.time()
por_gravedad: dict[str, Counter] = {}
alcance, persistencia, motivos = Counter(), Counter(), Counter()
for a in muestra.itertuples():
    h = ce.hechos_alerta(fuentes, a.restaurante_id, a.canal, a.fecha, a.tipo)
    json.dumps(h, allow_nan=False)   # falla si se cuela un NaN
    g = ce.gravedad(a.score) or "sin score"
    c = por_gravedad.setdefault(g, Counter())
    if h["disponible"]:
        c[h["coherencia_con_alerta"]] += 1
        alcance[h["alcance"]] += 1
        persistencia[h["persistencia"]["lectura"]] += 1
    else:
        c["sin_datos"] += 1
        motivos[h["motivo"][:60]] += 1
print(f"{len(muestra)} alertas analizadas en {time.time() - t0:.1f} s\n")

cols = ["confirmada", "debil", "no_se_confirma", "sin_datos"]
print(f"{'gravedad':<12}{'alertas':>8}" + "".join(f"{c:>16}" for c in cols))
for g in ["muy fuerte", "fuerte", "moderada", "leve", "sin score"]:
    c = por_gravedad.get(g)
    if not c:
        continue
    total = sum(c.values())
    print(f"{g:<12}{total:>8}" + "".join(f"{c[k]:>9} ({c[k] / total:>4.0%})" for k in cols))
print("\nAlcance medido:", dict(alcance))
print("Persistencia:  ", dict(persistencia))
if motivos:
    print("Sin datos por: ", dict(motivos))
