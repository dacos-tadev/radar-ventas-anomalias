# -*- coding: utf-8 -*-
"""
INFORME SEMANAL: ¿qué canal ha funcionado mejor en cada provincia?
===================================================================

Uso (desde cualquier carpeta):
    python pipeline/informe_semanal.py

Necesita pandas (pip install pandas). Tarda menos de un minuto.

QUÉ LEE (todo son datos reales, nada inventado)
  datos/entrada/ventas_diarias.csv  -> tickets del dataset: ventas, tickets y ticket medio
                                       por restaurante, día y canal (2023-07-01 a 2026-09-30)
  datos/entrada/calendario.csv      -> festivos por provincia y día (del dataset)
  datos/entrada/restaurantes.csv    -> provincia de cada restaurante (del dataset)
  datos/anomalias.csv               -> las alertas que ha sacado nuestro modelo

QUÉ ESCRIBE
  informes/informe_semanal.csv         -> 1 fila por semana y provincia (el informe)
  informes/informe_semanal_detalle.csv -> 1 fila por semana, provincia y canal (todas las cifras)
  informes/resumen_por_provincia.csv   -> cuántas semanas ganó cada canal en cada provincia
  informes/informe_ultima_semana.md    -> la última semana completa, para leer o pegar en la presentación
  web/datos/informe_datos.js           -> lo mismo que los CSV, para que lo abra informe.html

Se pueden cambiar las rutas: python pipeline/informe_semanal.py --ventas otra/ruta/ventas_diarias.csv
o la carpeta del proyecto entera (lo usan los tests): python pipeline/informe_semanal.py --raiz otra/carpeta
"""
import argparse
import json
import os
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------------------
# 0. Parámetros. Todo lo que es una "decisión nuestra" está aquí arriba, a la vista.
# ---------------------------------------------------------------------------------------
SEMANAS_BASE = 8         # la "media propia" de cada canal = sus 8 semanas anteriores
MIN_DIAS_BASE = 28       # y solo si en esas 8 semanas tiene al menos 28 días con ventas
MIN_DIAS_SEMANA = 5      # un canal de un restaurante cuenta en la semana si vendió al menos 5 días
EMPATE_PP = 2           # si el ganador saca menos de 2 puntos al segundo, se dice que es casi un empate
MUESTRA_PEQUENA = 3      # si el canal ganador se calcula con menos de 3 restaurantes, se avisa
MISMA_DIRECCION = 0.05   # para la hipótesis: todos los canales suben (o bajan) más de un 5 %
CANALES = ["sala", "domicilio", "autoking"]
NOMBRE_CANAL = {"sala": "Sala", "domicilio": "Domicilio", "autoking": "Autoking"}

p = argparse.ArgumentParser()
p.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1], help="carpeta del proyecto")
p.add_argument("--ventas", type=Path, help="por defecto datos/entrada/ventas_diarias.csv")
p.add_argument("--calendario", type=Path, help="por defecto datos/entrada/calendario.csv")
p.add_argument("--restaurantes", type=Path, help="por defecto datos/entrada/restaurantes.csv")
p.add_argument("--anomalias", type=Path, help="por defecto datos/anomalias.csv")
p.add_argument("--salida", type=Path, help="por defecto informes/")
args = p.parse_args()
entrada = args.raiz / "datos" / "entrada"
args.ventas = args.ventas or entrada / "ventas_diarias.csv"
args.calendario = args.calendario or entrada / "calendario.csv"
args.restaurantes = args.restaurantes or entrada / "restaurantes.csv"
args.anomalias = args.anomalias or args.raiz / "datos" / "anomalias.csv"
args.salida = args.salida or args.raiz / "informes"
carpeta_web = args.raiz / "web" / "datos"
os.makedirs(args.salida, exist_ok=True)
os.makedirs(carpeta_web, exist_ok=True)


def nombre_provincia(x):
    """'la-coruna' -> 'La Coruna' (mismo criterio que exportar_datos.py)."""
    return str(x).replace("-", " ").title()


def pct(x, signo=True):
    """0.123 -> '+12 %'. Si no hay dato, 's/d'."""
    if pd.isna(x):
        return "s/d"
    v = int(round(x * 100))
    if v == 0:
        return "0 %"
    return f"{v:+d} %" if signo else f"{v:d} %"


# ---------------------------------------------------------------------------------------
# 1. Leer los CSV
# ---------------------------------------------------------------------------------------
print("1/6 Leyendo CSV...")
ventas = pd.read_csv(args.ventas, parse_dates=["fecha"])
rest = pd.read_csv(args.restaurantes)
cal = pd.read_csv(args.calendario, parse_dates=["fecha"], keep_default_na=False)
anom = pd.read_csv(args.anomalias)
anom["fecha"] = pd.to_datetime(anom["fecha"])   # también si el CSV no tiene filas

print(f"    ventas_diarias: {len(ventas):,} filas, {ventas.fecha.min():%Y-%m-%d} a {ventas.fecha.max():%Y-%m-%d}")
if anom.empty:   # sin alertas el informe se genera igual, con 0 alertas
    print("    anomalias:      0 filas")
else:
    print(f"    anomalias:      {len(anom):,} filas, {anom.fecha.min():%Y-%m-%d} a {anom.fecha.max():%Y-%m-%d}")

# Provincia de cada restaurante. 11 restaurantes no tienen provincia en el maestro:
# no se pueden asignar a ninguna provincia y se quedan fuera del informe (se avisa).
prov = rest[["restaurante_id", "provincia"]].dropna()
sin_prov = set(rest.restaurante_id) - set(prov.restaurante_id)
ventas = ventas.merge(prov, on="restaurante_id", how="inner")
anom = anom.merge(prov, on="restaurante_id", how="left")
alertas_fuera = int(anom.provincia.isna().sum())
anom = anom.dropna(subset=["provincia"])
print(f"    {len(sin_prov)} restaurantes sin provincia: fuera del informe ({alertas_fuera} alertas suyas no se cuentan)")

# ---------------------------------------------------------------------------------------
# 2. Pasar de días a semanas (de lunes a domingo)
# ---------------------------------------------------------------------------------------
print("2/6 Agrupando por semana...")


def lunes(fechas):
    return (fechas - pd.to_timedelta(fechas.dt.day_of_week, unit="D")).dt.normalize()


ventas["semana"] = lunes(ventas.fecha)
anom["semana"] = lunes(anom.fecha)

# Por restaurante, canal y semana: suma de ventas, suma de tickets y nº de días con ventas
sem = (ventas.groupby(["restaurante_id", "provincia", "canal", "semana"])
       .agg(ventas=("ventas", "sum"), tickets=("tickets", "sum"), dias=("fecha", "nunique"))
       .reset_index())

# ---------------------------------------------------------------------------------------
# 3. La "media propia": cada canal de cada restaurante frente a sus 8 semanas anteriores
# ---------------------------------------------------------------------------------------
# Por qué así: las ventas del dataset vienen multiplicadas por un factor distinto en cada
# restaurante, así que sumar euros entre restaurantes mezcla escalas. Comparar cada canal
# con su propio pasado da un % que sí se puede comparar entre restaurantes y canales.
print(f"3/6 Comparando cada canal con su propia media de las {SEMANAS_BASE} semanas anteriores...")
todas_semanas = pd.date_range(sem.semana.min(), sem.semana.max(), freq="7D")


def base_movil(g):
    g = g.set_index("semana").reindex(todas_semanas)        # semanas sin ventas = huecos
    ant = g[["ventas", "tickets", "dias"]].fillna(0).rolling(SEMANAS_BASE, min_periods=1).sum().shift(1)
    g["base_ventas_dia"] = ant.ventas / ant.dias
    g["base_tickets_dia"] = ant.tickets / ant.dias
    g["base_ticket_medio"] = ant.ventas / ant.tickets
    g["base_dias"] = ant.dias
    return g.dropna(subset=["ventas"]).rename_axis("semana").reset_index()


partes = []
for (rid, prv, canal), g in sem.groupby(["restaurante_id", "provincia", "canal"]):
    b = base_movil(g.drop(columns=["restaurante_id", "provincia", "canal"]))
    b["restaurante_id"], b["provincia"], b["canal"] = rid, prv, canal
    partes.append(b)
sem = pd.concat(partes, ignore_index=True)

valida = (sem.dias >= MIN_DIAS_SEMANA) & (sem.base_dias >= MIN_DIAS_BASE)
sem["var_ventas"] = (sem.ventas / sem.dias / sem.base_ventas_dia - 1).where(valida)
sem["var_tickets"] = (sem.tickets / sem.dias / sem.base_tickets_dia - 1).where(valida)
sem["var_ticket_medio"] = (sem.ventas / sem.tickets / sem.base_ticket_medio - 1).where(valida)

# ---------------------------------------------------------------------------------------
# 4. Juntar por provincia y canal
# ---------------------------------------------------------------------------------------
print("4/6 Juntando por provincia...")
det = (sem.groupby(["semana", "provincia", "canal"])
       .agg(restaurantes_con_canal=("restaurante_id", "nunique"),
            restaurantes_comparables=("var_ventas", "count"),
            ventas_escaladas=("ventas", "sum"),
            tickets=("tickets", "sum"),
            var_ventas_mediana=("var_ventas", "median"),
            var_tickets_mediana=("var_tickets", "median"),
            var_ticket_medio_mediana=("var_ticket_medio", "median"))
       .reset_index())
det["ticket_medio"] = det.ventas_escaladas / det.tickets
det["cuota_ventas"] = det.ventas_escaladas / det.groupby(["semana", "provincia"]).ventas_escaladas.transform("sum")

# Alertas de anomalias.csv por semana, provincia y canal
al = (anom.groupby(["semana", "provincia", "canal", "tipo"]).size()
      .unstack("tipo", fill_value=0).reindex(columns=["caida", "subida"], fill_value=0)
      .rename(columns={"caida": "alertas_caida", "subida": "alertas_subida"}).reset_index())
rojas = anom[anom.score > 0.9].groupby(["semana", "provincia", "canal"]).size().rename("alertas_rojas").reset_index()
det = det.merge(al, on=["semana", "provincia", "canal"], how="left").merge(rojas, on=["semana", "provincia", "canal"], how="left")
for c in ["alertas_caida", "alertas_subida", "alertas_rojas"]:
    det[c] = det[c].fillna(0).astype(int)
det["alertas"] = det.alertas_caida + det.alertas_subida

# Festivos reales de cada provincia y semana (del calendario del dataset)
cal["semana"] = lunes(cal.fecha)
fest = cal[(cal.tipo_festivo != "") | (cal.fecha_especial != "")]
TIPO_FESTIVO = {"national_holidays": "nacional", "regional_holidays": "autonómico", "local_holidays": "local"}
festivos = (fest.assign(txt=fest.fecha.dt.strftime("%d/%m") + " (" +
                        fest.tipo_festivo.map(TIPO_FESTIVO).fillna("") .where(fest.tipo_festivo != "", fest.fecha_especial.str.replace("_", " ")) + ")")
            .groupby(["semana", "provincia"]).txt.apply(lambda s: ", ".join(sorted(set(s)))))

dias_semana = ventas.groupby("semana").fecha.nunique()   # para marcar semanas incompletas
rest_por_semana = sem.groupby(["semana", "provincia"]).restaurante_id.nunique()   # restaurantes con ventas

# ---------------------------------------------------------------------------------------
# 5. Elegir el canal ganador y escribir la explicación a partir de los números
# ---------------------------------------------------------------------------------------
# "Mejor canal" = el que más crece frente a su propia media (mediana de los restaurantes
# de la provincia). El canal con más ventas en euros casi siempre es el mismo (es el más
# grande), por eso se da aparte, como "canal con más ventas".
print("5/6 Eligiendo canal ganador y redactando explicaciones...")


def explicar(semana, provincia, g):
    g = g.set_index("canal")
    comp = g[g.restaurantes_comparables > 0].dropna(subset=["var_ventas_mediana"])
    vol = g.ventas_escaladas.idxmax()
    fila = {
        "semana_inicio": semana.strftime("%Y-%m-%d"),
        "semana_fin": (semana + pd.Timedelta(days=6)).strftime("%Y-%m-%d"),
        "dias_con_datos": int(dias_semana.get(semana, 0)),
        "provincia": nombre_provincia(provincia),
        "restaurantes": int(rest_por_semana.get((semana, provincia), 0)),
        "canal_mas_ventas": vol,
        "cuota_canal_mas_ventas_pct": round(g.loc[vol, "cuota_ventas"] * 100, 1),
        "alertas_total": int(g.alertas.sum()),
        "festivos": festivos.get((semana, provincia), ""),
    }
    for c in CANALES:
        fila[f"var_{c}_pct"] = round(g.loc[c, "var_ventas_mediana"] * 100, 1) if c in comp.index else None
        fila[f"alertas_{c}"] = int(g.loc[c, "alertas"]) if c in g.index else 0

    if comp.empty:
        fila.update(canal_mejor=None, var_mejor_pct=None, ventaja_pp=None, restaurantes_mejor=0, muestra_pequena=None,
                    explicacion=f"No se puede comparar esta semana: ningún canal tiene {SEMANAS_BASE} semanas de historia "
                                f"o la semana tiene menos de {MIN_DIAS_SEMANA} días con ventas.",
                    hipotesis="")
        return fila

    # Ganador: mayor variación mediana; si empatan, el de más ventas
    comp = comp.assign(_v=comp.ventas_escaladas).sort_values(["var_ventas_mediana", "_v"], ascending=False)
    gan = comp.index[0]
    r = comp.loc[gan]
    n = int(r.restaurantes_comparables)
    # Ventaja sobre el segundo canal, en puntos porcentuales (si es muy pequeña, casi empate)
    ventaja = (r.var_ventas_mediana - comp.var_ventas_mediana.iloc[1]) * 100 if len(comp) > 1 else None
    fila.update(canal_mejor=gan, var_mejor_pct=round(r.var_ventas_mediana * 100, 1),
                restaurantes_mejor=n, muestra_pequena=n < MUESTRA_PEQUENA,
                ventaja_pp=None if ventaja is None else round(ventaja, 1))

    rest_txt = f"{n} restaurante" + ("" if n == 1 else "s")
    frases = [_frase_ganador(gan, r, comp, g, vol, ventaja, rest_txt), _frase_origen(gan, r),
              _frase_contexto(gan, g, fila["festivos"])]
    fila["explicacion"] = " ".join(x for x in frases if x)
    fila["hipotesis"] = _hipotesis(gan, r, comp, g, fila["festivos"], n, rest_txt)
    return fila


def _frase_ganador(gan, r, comp, g, vol, ventaja, rest_txt):
    """Frase 1: quién gana y por cuánto, comparado con los otros canales."""
    otros = ", ".join(f"{NOMBRE_CANAL[c].lower()} {pct(comp.loc[c, 'var_ventas_mediana'])}" for c in comp.index[1:])
    if r.var_ventas_mediana >= 0:
        f1 = (f"{NOMBRE_CANAL[gan]} fue el canal que mejor funcionó: {pct(r.var_ventas_mediana)} de ventas diarias "
              f"frente a su media de las {SEMANAS_BASE} semanas anteriores (mediana de {rest_txt})")
    else:
        f1 = (f"Ningún canal creció frente a su media de las {SEMANAS_BASE} semanas anteriores; {NOMBRE_CANAL[gan].lower()} "
              f"fue el que menos cayó ({pct(r.var_ventas_mediana)}, mediana de {rest_txt})")
    f1 += (f"; {otros}." if otros else ".")
    if ventaja is not None and ventaja < EMPATE_PP:
        f1 += f" La ventaja sobre el segundo es de solo {ventaja:.1f} puntos: casi un empate."
    if vol != gan:
        f1 += f" Por volumen manda {NOMBRE_CANAL[vol].lower()} ({pct(g.loc[vol, 'cuota_ventas'], False)} de las ventas)."
    return f1


def _frase_origen(gan, r):
    """Frase 2: de dónde viene el cambio (más/menos clientes o más/menos gasto por ticket)."""
    t, m = r.var_tickets_mediana, r.var_ticket_medio_mediana
    if abs(t) >= abs(m):
        return (f"En {NOMBRE_CANAL[gan].lower()}, el cambio viene sobre todo del número de tickets ({pct(t)}), "
                f"no del gasto por ticket (ticket medio {pct(m)}).")
    return (f"En {NOMBRE_CANAL[gan].lower()}, el cambio viene sobre todo del gasto por ticket (ticket medio {pct(m)}), "
            f"más que del número de tickets ({pct(t)}).")


def _frase_contexto(gan, g, festivos_txt):
    """Frase 3: hechos de contexto (alertas del modelo y festivos del calendario). Vacía si no hay ninguno."""
    hechos = []
    if g.loc[gan, "alertas"] > 0:
        a_s, a_c = int(g.loc[gan, "alertas_subida"]), int(g.loc[gan, "alertas_caida"])
        partes = [f"{a_s} alerta{'s' if a_s > 1 else ''} de subida" if a_s else "",
                  f"{a_c} alerta{'s' if a_c > 1 else ''} de caída" if a_c else ""]
        hechos.append(f"nuestro modelo marcó en {NOMBRE_CANAL[gan].lower()} {' y '.join(x for x in partes if x)}")
    if festivos_txt:
        hechos.append(f"hubo festivo en la provincia: {festivos_txt}")
    return ("Esta semana " + "; ".join(hechos) + ".") if hechos else ""


def _hipotesis(gan, r, comp, g, festivos_txt, n, rest_txt):
    """Lo que puede explicar el resultado pero los datos no demuestran (solo coincide). Vacía si no hay nada."""
    hip = []
    v = comp.var_ventas_mediana
    if len(comp) > 1 and ((v < -MISMA_DIRECCION).all() or (v > MISMA_DIRECCION).all()):
        hip.append("como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia "
                   "(temporada, clima, calendario) y no propio de un canal")
    if g.loc[gan, "alertas_subida"] > 0 and r.var_ventas_mediana > 0:
        hip.append("parte de la subida puede deberse a días puntuales marcados como anomalía, no a una mejora estable")
    if festivos_txt:
        hip.append("el festivo puede haber cambiado el reparto entre canales")
    if n < MUESTRA_PEQUENA:
        hip.append(f"con solo {rest_txt} el resultado puede ser casualidad")
    return ("Hipótesis: " + "; ".join(hip) + ".") if hip else ""


filas = [explicar(s, pv, g) for (s, pv), g in det.groupby(["semana", "provincia"])]
inf = pd.DataFrame(filas)
inf["semana_incompleta"] = inf.dias_con_datos < 7
inf.loc[inf.semana_incompleta, "explicacion"] = ("Semana incompleta en el dataset (" +
                                                inf.dias_con_datos.astype(str) + " días). " + inf.explicacion)

# ---------------------------------------------------------------------------------------
# 6. Guardar
# ---------------------------------------------------------------------------------------
print("6/6 Guardando...")
cols = ["semana_inicio", "semana_fin", "dias_con_datos", "semana_incompleta", "provincia", "restaurantes",
        "canal_mejor", "var_mejor_pct", "ventaja_pp", "restaurantes_mejor", "muestra_pequena",
        "var_sala_pct", "var_domicilio_pct", "var_autoking_pct",
        "canal_mas_ventas", "cuota_canal_mas_ventas_pct",
        "alertas_total", "alertas_sala", "alertas_domicilio", "alertas_autoking",
        "festivos", "explicacion", "hipotesis"]
inf = inf[cols]
inf.to_csv(os.path.join(args.salida, "informe_semanal.csv"), index=False, encoding="utf-8-sig")

det_out = det.assign(semana_inicio=det.semana.dt.strftime("%Y-%m-%d"), provincia=det.provincia.map(nombre_provincia))
for c in ["var_ventas_mediana", "var_tickets_mediana", "var_ticket_medio_mediana", "cuota_ventas"]:
    det_out[c + "_pct"] = (det_out[c] * 100).round(1)
det_out = det_out[["semana_inicio", "provincia", "canal", "restaurantes_con_canal", "restaurantes_comparables",
                   "ventas_escaladas", "tickets", "ticket_medio", "cuota_ventas_pct",
                   "var_ventas_mediana_pct", "var_tickets_mediana_pct", "var_ticket_medio_mediana_pct",
                   "alertas", "alertas_caida", "alertas_subida", "alertas_rojas"]].round(2)
det_out.to_csv(os.path.join(args.salida, "informe_semanal_detalle.csv"), index=False, encoding="utf-8-sig")

# Resumen: cuántas semanas ganó cada canal en cada provincia (solo semanas completas)
ok = inf[~inf.semana_incompleta & inf.canal_mejor.notna()]
res = ok.groupby(["provincia", "canal_mejor"]).size().unstack(fill_value=0).reindex(columns=CANALES, fill_value=0)
res["semanas"] = res.sum(axis=1)
res["canal_que_mas_gana"] = res[CANALES].idxmax(axis=1)
res = res.reset_index().rename(columns={c: f"semanas_gana_{c}" for c in CANALES})
res.to_csv(os.path.join(args.salida, "resumen_por_provincia.csv"), index=False, encoding="utf-8-sig")

# Markdown de la última semana completa
ultima = ok.semana_inicio.max()
u = inf[inf.semana_inicio == ultima].sort_values("provincia")
md = [f"# Informe semanal de canales por provincia",
      f"Semana del {ultima} al {u.semana_fin.iloc[0]}. Generado por `pipeline/informe_semanal.py` con datos reales "
      f"de `ventas_diarias.csv`, `calendario.csv`, `restaurantes.csv` y `anomalias.csv`.",
      "",
      f"**Cómo leerlo:** el canal ganador es el que más ha crecido frente a su propia media de las {SEMANAS_BASE} semanas "
      "anteriores (mediana de los restaurantes de la provincia). Las ventas del dataset están escaladas, "
      "así que se comparan porcentajes, no euros. Lo marcado como *Hipótesis* no está demostrado por los datos.",
      "",
      "| Provincia | Canal ganador | Variación | Sala | Domicilio | Autoking | Más ventas | Alertas |",
      "|---|---|---|---|---|---|---|---|"]


def f(x):
    return pct(x / 100)


for _, r in u.iterrows():
    aviso = " ⚠️" if r.muestra_pequena else ""
    md.append(f"| {r.provincia} | {NOMBRE_CANAL.get(r.canal_mejor, 's/d')}{aviso} | {f(r.var_mejor_pct)} | "
              f"{f(r.var_sala_pct)} | {f(r.var_domicilio_pct)} | {f(r.var_autoking_pct)} | "
              f"{NOMBRE_CANAL[r.canal_mas_ventas]} ({r.cuota_canal_mas_ventas_pct:.0f} %) | {r.alertas_total} |")
md += ["", "⚠️ = menos de 3 restaurantes comparables en ese canal.", "", "## Explicación por provincia", ""]
for _, r in u.iterrows():
    md.append(f"**{r.provincia}.** {r.explicacion}" + (f" *{r.hipotesis}*" if r.hipotesis else ""))
    md.append("")
md += ["## Todo el periodo: semanas que ganó cada canal", "",
       "| Provincia | Sala | Domicilio | Autoking | Canal que más gana |", "|---|---|---|---|---|"]
for _, r in res.iterrows():
    md.append(f"| {r.provincia} | {r.semanas_gana_sala} | {r.semanas_gana_domicilio} | {r.semanas_gana_autoking} | "
              f"{NOMBRE_CANAL[r.canal_que_mas_gana]} |")
with open(os.path.join(args.salida, "informe_ultima_semana.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(md) + "\n")

# Datos para la vista "Informe semanal" de index.html (mismo contenido que los CSV)
def limpio(df):
    """Tabla compacta: nombres de columna una vez y luego las filas como listas (el archivo pesa menos)."""
    return {"columnas": list(df.columns), "filas": json.loads(df.to_json(orient="values", force_ascii=False))}


with open(carpeta_web / "informe_datos.js", "w", encoding="utf-8") as fh:
    fh.write("// Generado por pipeline/informe_semanal.py. No editar a mano.\n")
    fh.write("window.INFORME = ")
    json.dump({"semanas": limpio(inf),
               "detalle": limpio(det_out[["semana_inicio", "provincia", "canal", "restaurantes_comparables",
                                          "cuota_ventas_pct", "var_ventas_mediana_pct", "var_tickets_mediana_pct",
                                          "var_ticket_medio_mediana_pct", "alertas_caida", "alertas_subida"]]),
               "resumen": limpio(res),
               "aviso": {"restaurantes_sin_provincia": len(sin_prov), "alertas_sin_provincia": alertas_fuera}},
              fh, ensure_ascii=False, separators=(",", ":"))
    fh.write(";\n")

print(f"\nListo: {len(inf):,} filas (semana x provincia), {inf.provincia.nunique()} provincias, "
      f"{inf.semana_inicio.nunique()} semanas ({inf.semana_inicio.min()} a {inf.semana_inicio.max()}).")
print(f"Semanas sin comparación posible: {inf.canal_mejor.isna().sum()} filas. Última semana completa: {ultima}.")
print("Canal ganador en todo el periodo (semanas completas):", ok.canal_mejor.value_counts().to_dict())
