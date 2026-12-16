"""
Dataset sintético pequeño con anomalías INYECTADAS (se sabe la respuesta correcta de antemano).

Periodo: lunes 2024-01-01 a miércoles 2024-03-27 (12 semanas completas + 3 días -> última semana incompleta).
Locales: R001-R004 en madrid, R005-R006 en toledo, R007 sin provincia.
Ventas base deterministas: canal x local x día de la semana, con ruido de ±2 %.

Inyecciones (ver INYECCIONES): caída aislada, subida por ticket medio, caída de toda la zona,
caída persistente, caída de todo el local, caída solo de tickets, caída frente a la zona,
alerta que los datos no confirman, hueco de datos y festivo en el calendario.
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

INICIO = date(2024, 1, 1)
DIAS = 87
PROVINCIA = {"R001": "madrid", "R002": "madrid", "R003": "madrid", "R004": "madrid",
             "R005": "toledo", "R006": "toledo", "R007": ""}
BASE = {"sala": 1000.0, "domicilio": 500.0, "autoking": 400.0}
TICKET_MEDIO = {"sala": 10.0, "domicilio": 20.0, "autoking": 12.0}
FESTIVO = ("madrid", "2024-03-09", "local_holidays")

# (local, canal, fecha, tipo) de las alertas inyectadas -> lo que debe concluir la capa estadística
INYECCIONES = {
    "caida_aislada": ("R001", "sala", "2024-03-06", "caida"),
    "subida_ticket_medio": ("R002", "domicilio", "2024-03-09", "subida"),
    "caida_zona": ("R003", "autoking", "2024-03-12", "caida"),
    "caida_persistente": ("R005", "sala", "2024-03-24", "caida"),
    "caida_todo_local": ("R006", "sala", "2024-03-14", "caida"),
    "no_se_confirma": ("R004", "sala", "2024-03-07", "caida"),
    "caida_solo_tickets": ("R003", "sala", "2024-03-13", "caida"),     # ventas iguales, tickets -40 %
    "caida_frente_a_zona": ("R003", "sala", "2024-03-15", "caida"),    # local plano, el resto de madrid +50 %
    "base_insuficiente": ("R001", "sala", "2024-01-10", "caida"),
    "sin_provincia": ("R007", "domicilio", "2024-03-06", "caida"),
    "local_inexistente": ("R999", "sala", "2024-03-06", "caida"),
}


def _factor(rid: str, canal: str, d: date) -> tuple[float, float]:
    """(factor de ventas, factor de tickets) inyectado para ese local, canal y día."""
    iso = d.isoformat()
    if rid == "R001" and canal == "sala" and iso == "2024-03-06":
        return 0.4, 0.4
    if rid == "R002" and canal == "domicilio" and iso == "2024-03-09":
        return 2.5, 1.0                      # mismo nº de tickets, ticket medio x2,5
    if rid in ("R001", "R002", "R003", "R004") and canal == "autoking" and iso == "2024-03-12":
        return 0.5, 0.5
    if rid == "R005" and canal == "sala" and "2024-03-18" <= iso <= "2024-03-24":
        return 0.6, 0.6
    if rid == "R006" and iso == "2024-03-14":
        return 0.3, 0.3
    if rid == "R003" and canal == "sala" and iso == "2024-03-13":
        return 1.0, 0.6                      # menos clientes que gastan más: ventas iguales
    if rid in ("R001", "R002", "R004") and canal == "sala" and iso == "2024-03-15":
        return 1.5, 1.5                      # la zona sube; R003 se queda plano
    if rid in ("R005", "R006") and canal == "domicilio" and "2024-03-04" <= iso <= "2024-03-10":
        return 1.3, 1.3                      # semana en la que domicilio gana en toledo
    return 1.0, 1.0


def ventas() -> pd.DataFrame:
    filas = []
    for k in range(DIAS):
        d = INICIO + timedelta(days=k)
        for i, rid in enumerate(PROVINCIA, start=1):
            for canal, base in BASE.items():
                if rid == "R002" and canal == "sala" and date(2024, 2, 5) <= d <= date(2024, 2, 11):
                    continue                 # hueco de datos (local cerrado una semana)
                ruido = 1 + (((k * 7 + i * 13) % 5) - 2) / 100
                finde = 1.3 if d.weekday() >= 5 else 1.0
                fv, ft = _factor(rid, canal, d)
                v = base * (1 + 0.1 * i) * finde * ruido
                t = max(1, round(v / TICKET_MEDIO[canal] * ft))
                v = round(v * fv, 2)
                filas.append({"restaurante_id": rid, "fecha": d.isoformat(), "canal": canal,
                              "ventas": v, "tickets": t, "ticket_medio": round(v / t, 2)})
    return pd.DataFrame(filas)


def calendario() -> pd.DataFrame:
    filas = []
    for prov in sorted({p for p in PROVINCIA.values() if p}):
        for k in range(DIAS):
            d = INICIO + timedelta(days=k)
            iso = d.isoformat()
            fest = FESTIVO[2] if (prov, iso) == FESTIVO[:2] else ""
            filas.append({"fecha": iso, "comunidad_autonoma": prov, "provincia": prov,
                          "dia_semana": d.isoweekday(), "tipo_festivo": fest, "laborable": int(d.weekday() < 5),
                          "vispera_festivo": int((prov, (d + timedelta(days=1)).isoformat()) == FESTIVO[:2]),
                          "post_festivo": 0, "puente": 0, "fin_de_semana_largo": "", "navidad": 0,
                          "semana_santa": 0, "fecha_especial": "", "tipo_dia": "", "periodo_especial": 0})
    return pd.DataFrame(filas)


def restaurantes() -> pd.DataFrame:
    return pd.DataFrame([{"restaurante_id": r, "marca": "Burger King", "pais": "España",
                          "comunidad_autonoma": p, "provincia": p or None, "tipologia": "fs",
                          "ubicacion": "ordinal"} for r, p in PROVINCIA.items()])


def anomalias() -> pd.DataFrame:
    filas = [
        ("R001", "sala", "2024-01-10", "caida", 0.55, "La sala cae un 30%, sin festivo ni evento"),
        ("R001", "sala", "2024-02-14", "caida", 0.60, "La sala cae un 35%, sin festivo ni evento"),
        ("R001", "sala", "2024-03-06", "caida", 0.95, "La sala cae un 60%, sin festivo ni evento"),
        ("R001", "sala", "2024-03-20", "caida", 0.70, "La sala cae un 20%, sin festivo ni evento"),   # futura
        ("R002", "domicilio", "2024-03-09", "subida", 0.92, "Subida aislada del 150%, sin festivo ni evento"),
        ("R001", "autoking", "2024-03-12", "caida", 0.80, "El autoking cae a la mitad, sin festivo ni evento"),
        ("R002", "autoking", "2024-03-12", "caida", 0.80, "El autoking cae a la mitad, sin festivo ni evento"),
        ("R003", "autoking", "2024-03-12", "caida", 0.85, "El autoking cae a la mitad, sin festivo ni evento"),
        ("R004", "autoking", "2024-03-12", "caida", 0.78, "El autoking cae a la mitad, sin festivo ni evento"),
        ("R005", "sala", "2024-03-24", "caida", 0.88, "La sala cae un 40%, sin festivo ni evento"),
        ("R006", "sala", "2024-03-14", "caida", 0.97, "La sala cae un 70% junto al resto del local, sin festivo ni evento"),
        ("R004", "sala", "2024-03-07", "caida", 0.52, "La sala cae un 18%, sin festivo ni evento"),
        ("R003", "sala", "2024-03-13", "caida", 0.70, "La sala cae un 40% en tickets, sin festivo registrado"),
        ("R003", "sala", "2024-03-15", "caida", 0.65, "La sala cae un 33%, sin festivo registrado"),
        ("R007", "domicilio", "2024-03-06", "caida", 0.60, "El reparto cae un 50%, sin festivo ni evento"),
    ]
    return pd.DataFrame(filas, columns=["restaurante_id", "canal", "fecha", "tipo", "score", "explicacion"])


def escribir(destino: Path, anomalias_vacias: bool = False) -> dict[str, Path]:
    """Escribe el dataset en destino/ con la misma estructura que el proyecto real."""
    entrada = destino / "datos" / "entrada"
    entrada.mkdir(parents=True, exist_ok=True)
    rutas = {"ventas": entrada / "ventas_diarias.csv", "calendario": entrada / "calendario.csv",
             "restaurantes": entrada / "restaurantes.csv", "anomalias": destino / "datos" / "anomalias.csv"}
    ventas().to_csv(rutas["ventas"], index=False)
    calendario().to_csv(rutas["calendario"], index=False)
    restaurantes().to_csv(rutas["restaurantes"], index=False)
    a = anomalias()
    (a.iloc[0:0] if anomalias_vacias else a).to_csv(rutas["anomalias"], index=False)
    return rutas
