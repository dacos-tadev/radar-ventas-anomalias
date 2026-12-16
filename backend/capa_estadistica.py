"""
capa_estadistica.py · Capa estadística del asistente (estadística -> IA)
=======================================================================
Calcula, con las ventas reales del dataset, los HECHOS de una alerta antes de que la IA
redacte nada. La IA solo explica lo que esta capa ha calculado; no calcula cifras.

Qué calcula para una alerta (restaurante, canal, fecha, tipo):
  - ventas y tickets de ese día, y "lo normal": mismo día de la semana de las 4 semanas
    anteriores, saltando días con alerta (MISMO método que la gráfica de app.js, para que
    las cifras de la IA coincidan con lo que el usuario ve);
  - variación % y diferencia en €, y si el cambio viene del nº de tickets o del ticket medio;
  - coherencia: si los datos reales confirman la dirección de la alerta, mirando lo mismo que
    el detector (modelo/detector.py): las ventas, el nº de tickets y la posición frente a la
    zona. Solo es "no_se_confirma" si ninguna de las tres se mueve;
  - cifras del propio detector (datos/anomalias_detalle.csv), si existen;
  - alcance: otros canales del local y otros locales de la provincia ese mismo día;
  - persistencia: cuántos de los últimos 7 días se salen de lo normal en la misma dirección;
  - calendario: festivo, víspera o día posterior en la provincia.

Todas las salidas son JSON serializable (sin NaN): None = no hay dato.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Parámetros (decisiones nuestras, a la vista)
# ---------------------------------------------------------------------------
CANALES = ("sala", "domicilio", "autoking")
SEMANAS_NORMAL = 4          # lo normal = mismo día de la semana de las 4 semanas anteriores (igual que app.js)
MIN_DIAS_NORMAL = 2         # con menos de 2 días de referencia no hay base (igual que app.js)
UMBRAL_DESVIO = 0.15        # |variación| >= 15 % -> el día se sale de lo normal
UMBRAL_SIN_CAMBIO = 0.05    # |variación| < 5 % -> el día está en lo normal
DIAS_PERSISTENCIA = 7       # ventana para medir si el cambio se repite
RACHA_VARIOS_DIAS = 2       # 2-4 días seguidos en la misma dirección = episodio de varios días
RACHA_PERSISTENTE = 5       # 5 días seguidos o más = persistente (posible cambio de tendencia)
MIN_LOCALES_ZONA = 3        # "toda la zona" = al menos 3 locales de la provincia en la misma dirección...
UMBRAL_ZONA_MEDIANA = 0.10  # ...y que la provincia entera (mediana) se mueva >= 10 % en esa dirección

NOMBRES_FESTIVO = {"national_holidays": "festivo nacional", "regional_holidays": "festivo autonómico",
                   "local_holidays": "festivo local", "noche_buena": "Nochebuena", "navidad": "Navidad",
                   "noche_vieja": "Nochevieja", "new_year": "Año Nuevo"}


# Única definición de la gravedad de una alerta según su score (la usan exportar_datos.py -> app.js y el asistente).
# (score mínimo exclusivo, color en la interfaz, palabra para el asistente)
NIVELES = [(0.9, "rojo", "muy fuerte"), (0.75, "naranja", "fuerte"), (0.5, "amarillo", "moderada"),
           (float("-inf"), "gris", "leve")]


def _nivel(score: float | None) -> tuple[str, str] | None:
    if score is None or (isinstance(score, float) and math.isnan(score)):
        return None
    return next((color, palabra) for corte, color, palabra in NIVELES if score > corte)


def nivel(score: float | None) -> str | None:
    """Color de la alerta en la interfaz: rojo (> 0,9), naranja (> 0,75), amarillo (> 0,5) o gris."""
    n = _nivel(score)
    return n[0] if n else None


def gravedad(score: float | None) -> str | None:
    """La misma gravedad en palabras: muy fuerte, fuerte, moderada o leve."""
    n = _nivel(score)
    return n[1] if n else None


def _r(x: float | None, dec: int = 1) -> float | None:
    """Redondeo que nunca devuelve NaN/inf (no son JSON válido)."""
    if x is None or not math.isfinite(x):
        return None
    return round(x, dec)


# ---------------------------------------------------------------------------
# Fuentes de datos (se cargan una vez)
# ---------------------------------------------------------------------------
@dataclass
class FuentesEstadisticas:
    inicio: date
    ventas: np.ndarray                      # (series, días); NaN = sin dato ese día
    tickets: np.ndarray
    indice: dict[str, int]                  # "R001|sala" -> fila de las matrices
    dias_anomalos: set[str] = field(default_factory=set)              # "R001|sala|2024-01-06"
    provincia: dict[str, str] = field(default_factory=dict)           # R001 -> navarra
    locales_por_provincia: dict[str, list[str]] = field(default_factory=dict)
    calendario: dict[tuple[str, str], dict[str, str]] = field(default_factory=dict)  # (provincia, fecha) -> fila
    detector: dict[str, dict[str, Any]] = field(default_factory=dict)  # "R001|sala|2024-01-06" -> cifras del detector


def construir_fuentes(ventas: pd.DataFrame, calendario: pd.DataFrame | None = None,
                      restaurantes: pd.DataFrame | None = None,
                      anomalias: pd.DataFrame | None = None,
                      detalle_detector: pd.DataFrame | None = None) -> FuentesEstadisticas:
    """Construye las fuentes a partir de DataFrames (columnas como en datos/entrada/*.csv)."""
    faltan = {"restaurante_id", "fecha", "canal", "ventas", "tickets"} - set(ventas.columns)
    if faltan:
        raise ValueError(f"ventas_diarias no tiene las columnas {sorted(faltan)}")

    inicio, m_ventas, m_tickets, indice = _matrices_ventas(ventas)

    dias_anomalos: set[str] = set()
    if anomalias is not None and not anomalias.empty:
        dias_anomalos = set(anomalias["restaurante_id"].astype(str) + "|" + anomalias["canal"].astype(str)
                            + "|" + anomalias["fecha"].astype(str).str[:10])

    provincia: dict[str, str] = {}
    if restaurantes is not None and not restaurantes.empty:
        r = restaurantes[["restaurante_id", "provincia"]].dropna()
        r = r[r["provincia"].astype(str).str.strip() != ""]
        provincia = dict(zip(r["restaurante_id"].astype(str), r["provincia"].astype(str)))
    por_provincia: dict[str, list[str]] = {}
    for rid, prov in provincia.items():
        por_provincia.setdefault(prov, []).append(rid)

    cal: dict[tuple[str, str], dict[str, str]] = {}
    if calendario is not None and not calendario.empty:
        for fila in calendario.fillna("").astype(str).to_dict("records"):
            cal[(fila["provincia"], fila["fecha"][:10])] = fila

    detector: dict[str, dict[str, Any]] = {}
    if detalle_detector is not None and not detalle_detector.empty:
        cols = ["metrica", "variacion_pct", "variacion_ventas_pct", "variacion_tickets_pct",
                "esperado_ventas_eur", "impacto_eur", "efecto_zona_pct"]
        d = detalle_detector.astype({"fecha": str})
        for fila in d.to_dict("records"):
            clave = f"{fila['restaurante_id']}|{fila['canal']}|{fila['fecha'][:10]}"
            detector[clave] = {c: (_r(float(fila[c])) if c != "metrica" else fila[c]) for c in cols if c in fila}

    return FuentesEstadisticas(inicio, m_ventas, m_tickets, indice, dias_anomalos, provincia, por_provincia, cal,
                               detector)


def _matrices_ventas(ventas: pd.DataFrame) -> tuple[date, np.ndarray, np.ndarray, dict[str, int]]:
    """Ventas y tickets como matrices (serie local|canal x día): buscar un día es O(1) en cada petición."""
    if ventas.empty:
        return date(1970, 1, 1), np.empty((0, 0)), np.empty((0, 0)), {}
    fechas = pd.to_datetime(ventas["fecha"])
    inicio = fechas.min().date()
    n_dias = (fechas.max().date() - inicio).days + 1
    pos = (fechas - pd.Timestamp(inicio)).dt.days.to_numpy()
    codigos, claves = pd.factorize(ventas["restaurante_id"].astype(str) + "|" + ventas["canal"].astype(str))
    m_ventas = np.full((len(claves), n_dias), np.nan)
    m_tickets = np.full((len(claves), n_dias), np.nan)
    m_ventas[codigos, pos] = pd.to_numeric(ventas["ventas"], errors="coerce").to_numpy(dtype=float)
    m_tickets[codigos, pos] = pd.to_numeric(ventas["tickets"], errors="coerce").to_numpy(dtype=float)
    return inicio, m_ventas, m_tickets, {str(c): i for i, c in enumerate(claves)}


def cargar_fuentes(ruta_ventas: str | Path, ruta_calendario: str | Path | None = None,
                   ruta_restaurantes: str | Path | None = None,
                   anomalias: pd.DataFrame | None = None,
                   ruta_detalle: str | Path | None = None) -> FuentesEstadisticas | None:
    """Lee los CSV del dataset. Devuelve None si no existe ventas_diarias.csv (la IA trabajará sin hechos)."""
    if not Path(ruta_ventas).exists():
        return None
    ventas = pd.read_csv(ruta_ventas, usecols=["restaurante_id", "fecha", "canal", "ventas", "tickets"])
    cal = (pd.read_csv(ruta_calendario, dtype=str, keep_default_na=False)
           if ruta_calendario and Path(ruta_calendario).exists() else None)
    rest = (pd.read_csv(ruta_restaurantes, dtype=str)
            if ruta_restaurantes and Path(ruta_restaurantes).exists() else None)
    detalle = pd.read_csv(ruta_detalle) if ruta_detalle and Path(ruta_detalle).exists() else None
    return construir_fuentes(ventas, cal, rest, anomalias, detalle)


# ---------------------------------------------------------------------------
# Cálculos básicos
# ---------------------------------------------------------------------------
def _valor(f: FuentesEstadisticas, rid: str, canal: str, d: date) -> tuple[float, float | None] | None:
    """(ventas, tickets) de un local, canal y día; None si no hay ventas ese día."""
    i = f.indice.get(f"{rid}|{canal}")
    k = (d - f.inicio).days
    if i is None or k < 0 or k >= f.ventas.shape[1]:
        return None
    v = f.ventas[i, k]
    if math.isnan(v):
        return None
    t = f.tickets[i, k]
    return float(v), (None if math.isnan(t) else float(t))


def lo_normal(f: FuentesEstadisticas, rid: str, canal: str, d: date) -> dict[str, Any] | None:
    """Mínimo, mediana y máximo del mismo día de la semana de las 4 semanas anteriores.

    Gemelo de normal() en web/app.js (la web lo calcula sola para funcionar sin servidor): si cambias uno, cambia el otro.

    Igual que normal() en app.js: se saltan los días con alerta en anomalias.csv y las ventas
    se redondean al euro (como en ventas.js). Con menos de 2 días de referencia -> None.
    """
    vals: list[int] = []
    tks: list[float] = []
    for k in range(1, SEMANAS_NORMAL + 1):
        dd = d - timedelta(days=7 * k)
        if f"{rid}|{canal}|{dd.isoformat()}" in f.dias_anomalos:
            continue
        x = _valor(f, rid, canal, dd)
        if x is None:
            continue
        vals.append(round(x[0]))
        if x[1] is not None:
            tks.append(x[1])
    if len(vals) < MIN_DIAS_NORMAL:
        return None
    return {"minimo": min(vals), "mediana": statistics.median(vals), "maximo": max(vals),
            "dias_usados": len(vals), "tickets_mediana": statistics.median(tks) if tks else None}


def variacion(f: FuentesEstadisticas, rid: str, canal: str, d: date) -> dict[str, Any] | None:
    """Ventas del día frente a lo normal. None si falta el día o la base, o si lo normal es 0."""
    x = _valor(f, rid, canal, d)
    n = lo_normal(f, rid, canal, d)
    if x is None or n is None or n["mediana"] <= 0:
        return None
    v = round(x[0])
    return {"ventas": v, "tickets": x[1], "normal": n, "var": v / n["mediana"] - 1}


# ---------------------------------------------------------------------------
# Hechos de una alerta (lo que recibe la IA)
# ---------------------------------------------------------------------------
def hechos_alerta(f: FuentesEstadisticas | None, rid: str, canal: str, fecha: str, tipo: str) -> dict[str, Any]:
    """Hechos verificados de la alerta. Si no se pueden calcular, 'disponible': False y el motivo."""
    if f is None:
        return {"disponible": False, "motivo": "No se han cargado las ventas diarias del dataset."}
    try:
        d = date.fromisoformat(str(fecha)[:10])
    except ValueError:
        return {"disponible": False, "motivo": "Fecha de la alerta no válida."}
    signo = -1 if tipo == "caida" else 1
    prov = f.provincia.get(rid)
    calendario = _calendario(f, prov, d)

    x = _valor(f, rid, canal, d)
    if x is None:
        return {"disponible": False, "motivo": "No hay ventas registradas de ese local y canal ese día.",
                "calendario": calendario}
    n = lo_normal(f, rid, canal, d)
    if n is None or n["mediana"] <= 0:
        return {"disponible": False,
                "motivo": "No hay semanas anteriores suficientes para calcular lo normal "
                          f"(hacen falta al menos {MIN_DIAS_NORMAL} días del mismo día de la semana).",
                "dia": {"ventas_eur": round(x[0]), "tickets": x[1]}, "calendario": calendario}

    v = round(x[0])
    var = v / n["mediana"] - 1
    fuera = v < n["minimo"] or v > n["maximo"]
    var_t, var_tm, origen = _clientes_o_gasto(v, x[1], n)
    otros = _otros_canales(f, rid, canal, d, signo)
    zona = _zona(f, prov, rid, canal, d, signo)
    var_rel = None
    if zona and zona["locales_comparados"] >= MIN_LOCALES_ZONA and zona["variacion_mediana_pct"] is not None:
        var_rel = (1 + var) / (1 + zona["variacion_mediana_pct"] / 100) - 1
    coherencia, confirmada_por = _coherencia(var, fuera, var_t, var_rel, signo)

    return {
        "disponible": True,
        "dia": {"ventas_eur": v, "tickets": x[1],
                "ticket_medio_eur": _r(v / x[1], 2) if x[1] else None},
        "lo_normal": {"minimo_eur": n["minimo"], "mediana_eur": _r(float(n["mediana"]), 0),
                      "maximo_eur": n["maximo"], "dias_usados": n["dias_usados"],
                      "como_se_calcula": "mismo día de la semana de las 4 semanas anteriores, sin días con alerta"},
        "variacion_pct": _r(var * 100),
        "diferencia_eur": _r(v - n["mediana"], 0),
        "fuera_del_rango_normal": fuera,
        "variacion_tickets_pct": _r(var_t * 100) if var_t is not None else None,
        "variacion_ticket_medio_pct": _r(var_tm * 100) if var_tm is not None else None,
        "origen_del_cambio": origen,
        "coherencia_con_alerta": coherencia,
        "confirmada_por": confirmada_por,
        "variacion_frente_a_la_zona_pct": _r(var_rel * 100) if var_rel is not None else None,
        "segun_detector": f.detector.get(f"{rid}|{canal}|{d.isoformat()}"),
        "otros_canales_del_local": otros,
        "zona": zona,
        "alcance": _alcance(zona, otros, signo),
        "persistencia": _persistencia(f, rid, canal, d, signo),
        "dias_sin_ventas_4_semanas_previas": _dias_sin_ventas(f, rid, canal, d),
        "calendario": calendario,
    }


def _clientes_o_gasto(v: int, tickets: float | None, n: dict[str, Any]) -> tuple[float | None, float | None, str]:
    """Variación de tickets y de ticket medio frente a lo normal, y cuál de las dos explica más el cambio."""
    if not tickets or not n["tickets_mediana"]:
        return None, None, "no determinado"
    var_t = tickets / n["tickets_mediana"] - 1
    var_tm = (v / tickets) / (n["mediana"] / n["tickets_mediana"]) - 1
    origen = "número de tickets (clientes)" if abs(var_t) >= abs(var_tm) else "gasto por ticket (ticket medio)"
    return var_t, var_tm, origen


def _otros_canales(f: FuentesEstadisticas, rid: str, canal: str, d: date, signo: int) -> list[dict[str, Any]]:
    """Variación de los otros canales del mismo local ese día."""
    otros = []
    for c in CANALES:
        vc = variacion(f, rid, c, d) if c != canal else None
        if vc is not None:
            otros.append({"canal": c, "variacion_pct": _r(vc["var"] * 100),
                          "misma_direccion": vc["var"] * signo >= UMBRAL_DESVIO})
    return otros


def _zona(f: FuentesEstadisticas, prov: str | None, rid: str, canal: str, d: date, signo: int) -> dict[str, Any] | None:
    """Otros locales de la provincia, mismo canal y día. None si el local no tiene provincia."""
    if not prov:
        return None
    vs = []
    for r in f.locales_por_provincia.get(prov, []):
        vv = variacion(f, r, canal, d) if r != rid else None
        if vv is not None:
            vs.append(vv["var"])
    return {"locales_comparados": len(vs),
            "variacion_mediana_pct": _r(statistics.median(vs) * 100) if vs else None,
            "locales_misma_direccion": sum(1 for x in vs if x * signo >= UMBRAL_DESVIO)}


def _coherencia(var: float, fuera: bool, var_t: float | None, var_rel: float | None, signo: int) -> tuple[str, list[str]]:
    """¿Los datos reales confirman la dirección de la alerta?

    Se mira lo mismo que el detector: ventas, nº de tickets y posición frente a la zona (un local plano cuando
    su zona sube un 40 % es una caída relativa real). Solo es "no_se_confirma" si ninguna de las tres se mueve.
    """
    movimientos = {"ventas": var if fuera else None, "tickets": var_t, "frente a la zona": var_rel}
    confirmada_por = [k for k, x in movimientos.items() if x is not None and x * signo >= UMBRAL_DESVIO]
    if confirmada_por:
        return "confirmada", confirmada_por
    if any(x is not None and x * signo >= UMBRAL_SIN_CAMBIO for x in (var, var_t, var_rel)):
        return "debil", []
    return "no_se_confirma", []


def _alcance(zona: dict[str, Any] | None, otros: list[dict[str, Any]], signo: int) -> str:
    if (zona and zona["locales_misma_direccion"] >= MIN_LOCALES_ZONA
            and (zona["variacion_mediana_pct"] or 0) * signo >= UMBRAL_ZONA_MEDIANA * 100):
        return "toda la zona"
    if any(o["misma_direccion"] for o in otros):
        return "varios canales del local"
    return "solo este canal"


def _persistencia(f: FuentesEstadisticas, rid: str, canal: str, d: date, signo: int) -> dict[str, Any]:
    """Últimos 7 días (incluido el de la alerta): cuántos se salen de lo normal en la misma dirección."""
    con_datos = misma = racha = 0
    racha_abierta = True
    for i in range(DIAS_PERSISTENCIA):
        vv = variacion(f, rid, canal, d - timedelta(days=i))
        sale = vv is not None and vv["var"] * signo >= UMBRAL_DESVIO
        if vv is not None:
            con_datos += 1
            misma += sale
        if racha_abierta and sale:
            racha += 1
        else:
            racha_abierta = False
    return {"dias_con_datos": con_datos, "dias_misma_direccion": misma, "racha_dias_seguidos": racha,
            "lectura": ("persistente" if racha >= RACHA_PERSISTENTE
                        else "varios días seguidos" if racha >= RACHA_VARIOS_DIAS else "puntual")}


def _dias_sin_ventas(f: FuentesEstadisticas, rid: str, canal: str, d: date) -> int:
    return sum(1 for i in range(1, 7 * SEMANAS_NORMAL + 1) if _valor(f, rid, canal, d - timedelta(days=i)) is None)


def nombre_festivo(fila: dict[str, str]) -> str | None:
    """Nombre del día especial de una fila de calendario.csv (única definición: la usa también
    pipeline/exportar_datos.py para la web). None si es un día normal."""
    nombre = NOMBRES_FESTIVO.get(fila.get("fecha_especial", "")) or NOMBRES_FESTIVO.get(fila.get("tipo_festivo", ""))
    if not nombre and fila.get("puente") == "1":
        nombre = "puente"
    if not nombre and fila.get("fin_de_semana_largo") == "start_long_weekend":
        nombre = "empieza fin de semana largo"
    return nombre


def _calendario(f: FuentesEstadisticas, prov: str | None, d: date) -> dict[str, Any] | None:
    if not prov:
        return None
    fila = f.calendario.get((prov, d.isoformat()))
    if fila is None:
        return None
    return {"festivo": nombre_festivo(fila), "vispera_de_festivo": fila.get("vispera_festivo") == "1",
            "dia_despues_de_festivo": fila.get("post_festivo") == "1"}
