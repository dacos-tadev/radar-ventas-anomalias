"""
datos_anomalias.py · Lectura de anomalias.csv y búsqueda de la anomalía seleccionada
====================================================================================
anomalias.csv: restaurante_id, canal, fecha, tipo (subida|caida), score (0-1), explicacion
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

RUTA_POR_DEFECTO = Path(__file__).resolve().parents[1] / "datos" / "anomalias.csv"
COLUMNAS = ["restaurante_id", "canal", "fecha", "tipo", "score", "explicacion"]


def cargar_anomalias(ruta: str | Path | None = None) -> pd.DataFrame:
    """Lee el CSV una sola vez. 'fecha' se mantiene como texto ISO (AAAA-MM-DD)."""
    df = pd.read_csv(ruta or RUTA_POR_DEFECTO, keep_default_na=False)
    faltan = set(COLUMNAS) - set(df.columns)
    if faltan:
        raise ValueError(f"anomalias.csv no tiene las columnas {sorted(faltan)}")
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    return df[COLUMNAS]


def buscar_anomalia(df: pd.DataFrame, restaurante_id: str, canal: str, tipo: str,
                    fechas: list[str]) -> dict[str, Any]:
    """Devuelve la anomalía de anomalias.csv que corresponde a la alerta seleccionada.

    La alerta de la interfaz puede durar varios días ('fechas'). Se elige, entre esos
    días, el de mayor score para el mismo local, canal y tipo. Si ninguno está en el
    CSV (los dos modelos no coinciden al 100 %), se devuelve una anomalía sin score
    construida con la alerta de la interfaz, marcada en 'fuente'.
    """
    m = df[(df.restaurante_id == restaurante_id) & (df.canal == canal)
           & (df.tipo == tipo) & (df.fecha.isin(fechas))]
    if not m.empty:
        fila = m.sort_values("score", ascending=False).iloc[0].to_dict()
        fila["fuente"] = "anomalias.csv"
        return fila
    return {"restaurante_id": restaurante_id, "canal": canal, "fecha": sorted(fechas)[0],
            "tipo": tipo, "score": None, "explicacion": "",
            "fuente": "alerta de la interfaz (sin fila en anomalias.csv)"}
