"""
detector.py · Detector de anomalías (genera datos/anomalias.csv)
================================================================
Versión ejecutable en local del notebook de Databricks con que se generó la entrega del reto,
con la MISMA lógica y estas correcciones (marcadas con "CORRECCIÓN" en el código):
  1. Si la alerta la dispara el nº de tickets y su cambio difiere del de ventas, la explicación lo dice
     ("... en tickets"); si no, da la cifra de ventas. Antes "La sala cae un 40%" podía ser un 40 % de
     tickets con las ventas casi iguales, y se leía como ventas.
  2. "sin festivo ni evento" -> "sin festivo registrado": no hay datos de eventos que respalden "ni evento".
  3. El filtro de movimientos masivos compara porcentajes (antes comparaba un logaritmo con 0,20).
  4. Rutas del proyecto (datos/entrada -> datos/) en lugar de rutas de Databricks.
  5. Además de anomalias.csv (las 6 columnas del reto, sin cambios), escribe anomalias_detalle.csv con las
     cifras del detector (métrica, variación frente a lo esperado, impacto en €, z...) para que la capa
     estadística y el asistente usen esas cifras en lugar de deducirlas del texto.
  Se ha quitado el paso 4 del notebook (guardar modelo .joblib y estado .parquet): nada lo usaba.

Cómo funciona, en 4 pasos:
  1. "Lo habitual" de cada local y canal: mediana del mismo día de la semana de las 6 semanas anteriores,
     sin días con festivo, víspera o fecha especial.
  2. Se descuenta lo que ese día le pasa a toda la comunidad, provincia o centros comerciales (efecto zona).
  3. Un modelo (HistGradientBoosting) que se reentrena cada mes SOLO con el pasado aprende cuánto se suele
     desviar cada local; lo que no explica, medido en desviaciones robustas (z con MAD), es la anomalía.
  4. Filtros: z >= 4, cambio >= 30 %, impacto mínimo, fuera festivos, aperturas, cierres, reformas y
     movimientos masivos de la zona. Score 0-1 = percentil de z (50 %), impacto en € (35 %) y magnitud (15 %).

Uso (desde cualquier carpeta; tarda ~10-20 min con el dataset completo):
    python modelo/detector.py
    python modelo/detector.py --entrada otra/carpeta --salida otra/carpeta --inicio 2024-01-01 --fin 2024-03-31
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

RAIZ = Path(__file__).resolve().parents[1]
CLAVE = ["restaurante_id", "canal"]
COLS_CAT = ["canal", "ubicacion", "tipologia", "provincia"]
COLUMNAS_RETO = ["restaurante_id", "canal", "fecha", "tipo", "score", "explicacion"]

# --- Parámetros (iguales que en el notebook) ---
INICIO_DETECCION = "2023-08-05"
FIN_DETECCION = "2026-09-30"
Z_MIN = 4.0          # desviación robusta mínima (en MAD x 1,4826)
CAMBIO_MIN = 0.30    # variación mínima frente a lo esperado (30 %)
SEMANAS = 6          # semanas anteriores del mismo día de la semana para "lo habitual"
MIN_SEMANAS = 4      # con menos de 4 de esas 6 semanas no hay base
MASIVO = 0.20        # si toda la comunidad se mueve más de un 20 % ese día, no es anomalía del local
MAD_MIN = 0.08       # suelo de la escala robusta (evita z enormes en series muy estables)
MIN_ESPERADO_EUR = 150
MIN_ESPERADO_TICKETS = 25
MIN_IMPACTO_EUR = 120
MIN_IMPACTO_TICKETS = 15
DIFERENCIA_TICKETS = 0.10  # el texto dice "en tickets" si su cambio difiere > 10 puntos del de ventas
FECHAS_FIJAS = ["12-24", "12-25", "12-31", "01-01", "01-05", "01-06"]
APAGON = "2025-04-28"  # apagón general en España (README del reto)


# =====================================================================
# 0. Carga y días con explicación conocida
# =====================================================================
def cargar_dataset(entrada: Path) -> pd.DataFrame:
    """Une ventas, restaurantes y calendario y marca los días 'explicados' (festivos y similares)."""
    v = pd.read_csv(entrada / "ventas_diarias.csv")
    r = pd.read_csv(entrada / "restaurantes.csv")
    c = pd.read_csv(entrada / "calendario.csv", keep_default_na=False)

    v["fecha"] = pd.to_datetime(v["fecha"])
    c["fecha"] = pd.to_datetime(c["fecha"])
    v["ventas"] = v["ventas"].astype(float)
    v["tickets"] = v["tickets"].astype(float)

    cols_rest = [col for col in ["restaurante_id", "provincia", "comunidad_autonoma", "ubicacion", "tipologia",
                                 "primera_venta", "ultima_venta"] if col in r.columns]
    df = v.merge(r[cols_rest], on="restaurante_id", how="left")
    df = df.merge(c[["fecha", "provincia", "tipo_festivo", "vispera_festivo", "fecha_especial"]],
                  on=["fecha", "provincia"], how="left")
    for col in ["canal", "provincia", "comunidad_autonoma", "ubicacion", "tipologia"]:
        df[col] = df[col].fillna("-").astype(str)

    nacionales = c.loc[c["tipo_festivo"] == "national_holidays", "fecha"].unique()
    visperas = pd.DatetimeIndex(nacionales) - pd.Timedelta(days=1)
    sin_prov = df["tipo_festivo"].isna()   # local sin provincia: solo se conocen los festivos nacionales
    df["explicado"] = (
        (df["tipo_festivo"].fillna("") != "")
        | (pd.to_numeric(df["vispera_festivo"], errors="coerce") == 1)
        | (df["fecha_especial"].fillna("") != "")
        | df["fecha"].dt.strftime("%m-%d").isin(FECHAS_FIJAS)
        | (sin_prov & (df["fecha"].isin(nacionales) | df["fecha"].isin(visperas)))
        | (df["fecha"] == pd.Timestamp(APAGON))
    )
    return df.sort_values(CLAVE + ["fecha"]).reset_index(drop=True)


def excluir_aperturas_cierres_reformas(df: pd.DataFrame) -> pd.Series:
    """True en las 8 semanas tras una apertura, 4 antes de un cierre y ±7 días alrededor de una reforma."""
    ini, fin = df["fecha"].min(), df["fecha"].max()
    g = df.groupby(CLAVE)["fecha"]
    primera = (pd.to_datetime(df["primera_venta"], errors="coerce").fillna(g.transform("min"))
               if "primera_venta" in df.columns else g.transform("min"))
    ultima = (pd.to_datetime(df["ultima_venta"], errors="coerce").fillna(g.transform("max"))
              if "ultima_venta" in df.columns else g.transform("max"))
    apertura = (primera > ini + pd.Timedelta(days=7)) & (df["fecha"] < primera + pd.Timedelta(weeks=8))
    cierre = (ultima < fin - pd.Timedelta(days=7)) & (df["fecha"] > ultima - pd.Timedelta(weeks=4))

    # Reforma = hueco de más de 7 días sin ventas en el local
    dias = df[["restaurante_id", "fecha"]].drop_duplicates().sort_values(["restaurante_id", "fecha"])
    previo = dias.groupby("restaurante_id")["fecha"].shift()
    huecos = dias.assign(previo=previo)[(dias["fecha"] - previo).dt.days > 7]
    reforma = pd.Series(False, index=df.index)
    filas = df.groupby("restaurante_id").indices
    fechas = df["fecha"].to_numpy()
    semana = np.timedelta64(7, "D")
    for h in huecos.itertuples():
        idx = filas[h.restaurante_id]
        f = fechas[idx]
        a, b = np.datetime64(h.previo), np.datetime64(h.fecha)
        reforma.iloc[idx[((f > a - semana) & (f <= a)) | ((f >= b) & (f < b + semana))]] = True
    return apertura | cierre | reforma


# =====================================================================
# 1. Detección causal (walk-forward): solo se usa el pasado
# =====================================================================
def habitual_causal(df: pd.DataFrame, col: str) -> pd.Series:
    """Mediana del mismo día de la semana de las 6 semanas anteriores (sin días explicados)."""
    limpio = df[col].where(~df["explicado"])
    g = limpio.groupby([df["restaurante_id"], df["canal"], df["fecha"].dt.day_of_week])
    pasado = pd.concat([g.shift(k) for k in range(1, SEMANAS + 1)], axis=1)
    return pasado.median(axis=1).where(pasado.count(axis=1) >= MIN_SEMANAS)


def efectos_grupo_causal(df: pd.DataFrame, col: str):
    """Desviación log frente a lo habitual y la parte compartida por comunidad, provincia y centros comerciales."""
    base = habitual_causal(df, col)
    desv = np.log(df[col].clip(lower=1) / base.clip(lower=1))
    claves = [df["fecha"], df["canal"]]
    reg = desv.groupby(claves + [df["comunidad_autonoma"]])
    comun = reg.transform("median").where(reg.transform("count") >= 8,
                                          desv.groupby(claves).transform("median")).fillna(0)
    resto = desv - comun
    extras = {}
    for nombre, grupo in [("provincia", df["provincia"]), ("centro", df["ubicacion"].eq("mall"))]:
        g = resto.groupby(claves + [grupo])
        extras[nombre] = g.transform("median").where(g.transform("count") >= 5, 0).fillna(0)
        resto = resto - extras[nombre]
    return base, desv, comun, extras


def construir_matriz_X(df, base, comun, extras, categorias_fijas) -> pd.DataFrame:
    X = pd.DataFrame({
        "zona": comun.astype("float32"),
        "provincia_dia": extras["provincia"].astype("float32"),
        "centro_dia": extras["centro"].astype("float32"),
        "log_habitual": np.log(base.clip(lower=1)).astype("float32"),
        "dia_semana": df["fecha"].dt.day_of_week.astype("int8"),
        "mes": df["fecha"].dt.month.astype("int8"),
        "dia_mes": df["fecha"].dt.day.astype("int8"),
    }, index=df.index)
    for c in COLS_CAT:
        X[c] = pd.Categorical(df[c], categories=categorias_fijas[c]).codes.astype("int16")
    return X


def puntuar_walkforward(df, col, categorias_fijas, inicio):
    """Reentrena cada mes con los datos anteriores al mes y puntúa ese mes (sin fuga de futuro)."""
    base, desv, comun, extras = efectos_grupo_causal(df, col)
    X = construir_matriz_X(df, base, comun, extras, categorias_fijas)
    normal_grupo = comun + extras["provincia"] + extras["centro"]
    esperado_log = pd.Series(np.nan, index=df.index, dtype="float64")
    resto = (desv - normal_grupo).copy()
    z_out = pd.Series(np.nan, index=df.index, dtype="float64")
    contaminado = pd.Series(False, index=df.index)   # días ya marcados como anomalía: no se entrenan
    entrenable = base.notna() & (~df["explicado"])

    fin = df["fecha"].max()
    actual = pd.Timestamp(inicio)
    while actual <= fin:
        sig = actual + pd.DateOffset(months=1)
        test = (df["fecha"] >= actual) & (df["fecha"] < min(sig, fin + pd.Timedelta(days=1)))
        if test.any():
            train = (df["fecha"] < actual) & entrenable & (~contaminado)
            if train.sum() < 50:
                pred = normal_grupo.loc[test].to_numpy()
            else:
                m = HistGradientBoostingRegressor(loss="absolute_error", max_iter=150, learning_rate=0.1,
                                                  categorical_features=COLS_CAT, random_state=0)
                m.fit(X.loc[train], desv.loc[train].clip(-1.5, 1.5))
                pred = m.predict(X.loc[test])
            esperado_log.loc[test] = pred
            resto.loc[test] = desv.loc[test] - pred

            # Escala robusta por local y canal (MAD x 1,4826 ~ desviación típica)
            mad = (resto.loc[train].abs()
                   .groupby([df.loc[train, "restaurante_id"], df.loc[train, "canal"]]).median()
                   * 1.4826).clip(lower=MAD_MIN)
            claves_test = pd.MultiIndex.from_frame(df.loc[test, CLAVE])
            escala = pd.Series(claves_test.map(mad).to_numpy(dtype=float), index=df.index[test]).fillna(MAD_MIN)
            z = resto.loc[test] / escala
            z_out.loc[test] = z
            cambio = np.exp(resto.loc[test]) - 1
            contaminado.loc[test] = ((z.abs() >= Z_MIN) & (cambio.abs() >= CAMBIO_MIN)).fillna(False)
        actual = sig

    return base * np.exp(esperado_log), np.exp(resto) - 1, z_out, comun


def detectar(df: pd.DataFrame, categorias_fijas: dict, inicio: str, fin: str) -> pd.DataFrame:
    """Puntúa ventas y tickets y se queda con las anomalías importantes."""
    for col in ["ventas", "tickets"]:
        esp, cambio, z, comun = puntuar_walkforward(df, col, categorias_fijas, inicio)
        df[f"esp_{col}"], df[f"cambio_{col}"], df[f"z_{col}"], df[f"comun_{col}"] = esp, cambio, z, comun

    # La alerta la dispara la métrica (ventas o tickets) con la desviación robusta mayor
    usa_t = df["z_tickets"].abs().fillna(0) > df["z_ventas"].abs().fillna(0)
    df["metrica"] = np.where(usa_t, "tickets", "ventas")
    df["z"] = np.where(usa_t, df["z_tickets"], df["z_ventas"])
    df["cambio"] = np.where(usa_t, df["cambio_tickets"], df["cambio_ventas"])
    df["tipo"] = np.where(df["z"] < 0, "caida", "subida")
    df["impacto_eur"] = df["ventas"] - df["esp_ventas"]
    # CORRECCIÓN 1: el texto habla de tickets solo si su cambio difiere de verdad del de ventas (> 10 puntos);
    # si se mueven igual, el texto da la cifra de ventas, que es la que se lee en la interfaz.
    solo_tickets = usa_t & ((df["cambio_tickets"] - df["cambio_ventas"]).abs() > DIFERENCIA_TICKETS)
    df["metrica_texto"] = np.where(solo_tickets, "tickets", "ventas")
    df["cambio_texto"] = np.where(solo_tickets, df["cambio_tickets"], df["cambio_ventas"])
    df["impacto_tickets"] = df["tickets"] - df["esp_tickets"]

    # Media del cambio de ventas de los OTROS canales del mismo local ese día
    g = df.groupby(["restaurante_id", "fecha"])["cambio_ventas"]
    suma, n = g.transform("sum"), g.transform("count")
    propio = df["cambio_ventas"]
    df["otros_canales"] = (suma - propio.fillna(0)) / (n - propio.notna()).replace(0, np.nan)

    materialidad = (df["impacto_eur"].abs() >= MIN_IMPACTO_EUR) | (df["impacto_tickets"].abs() >= MIN_IMPACTO_TICKETS)
    importantes = (
        (df["fecha"] >= pd.Timestamp(inicio)) & (df["fecha"] <= pd.Timestamp(fin))
        & (df["z"].abs() >= Z_MIN) & (df["cambio"].abs() >= CAMBIO_MIN)
        & (~df["explicado"]) & (~excluir_aperturas_cierres_reformas(df))
        # CORRECCIÓN 3: comun_ventas es un logaritmo; se pasa a % antes de compararlo con el 20 %
        & (np.expm1(df["comun_ventas"]).abs() < MASIVO)
        & (df["esp_ventas"] >= MIN_ESPERADO_EUR) & (df["esp_tickets"] >= MIN_ESPERADO_TICKETS)
        & materialidad
    )
    return df.loc[importantes].copy()


# =====================================================================
# 2. Score 0-1 y 3. explicación
# =====================================================================
def puntuar(anom: pd.DataFrame) -> pd.DataFrame:
    """Score = percentil dentro de las alertas retenidas (relativo, no absoluto)."""
    if anom.empty:
        return anom.assign(score=pd.Series(dtype=float))
    r_z = anom["z"].abs().rank(pct=True)
    r_eur = anom["impacto_eur"].abs().rank(pct=True)
    r_mag = anom["cambio"].abs().clip(upper=1.5).rank(pct=True)
    return anom.assign(score=(0.15 + 0.83 * (0.50 * r_z + 0.35 * r_eur + 0.15 * r_mag)).round(2))


def redactar_explicacion(f) -> str:
    sujeto = {"domicilio": "El reparto", "sala": "La sala", "autoking": "El autoking"}.get(f.canal, f.canal.capitalize())
    aislada = pd.isna(f.otros_canales) or abs(f.otros_canales) < 0.12
    en = " en tickets" if f.metrica_texto == "tickets" else ""   # CORRECCIÓN 1
    cambio = f.cambio_texto
    fin = "sin festivo registrado"                          # CORRECCIÓN 2
    if f.tipo == "caida":
        magnitud = "cae a la mitad" if 0.45 <= abs(cambio) <= 0.58 else f"cae un {abs(cambio):.0%}"
        return f"{sujeto} {magnitud}{en}{'' if aislada else ' junto al resto del local'}, {fin}"
    if aislada and abs(cambio) < 0.75:
        return "Subida aislada" + (" en tickets" if en else "")
    if aislada:
        return f"Subida aislada del {abs(cambio):.0%}{en}, {fin}"
    return f"Subida generalizada en el local (+{abs(cambio):.0%}{en}), {fin}"


def exportar(anom: pd.DataFrame, salida: Path) -> pd.DataFrame:
    """anomalias.csv (6 columnas del reto) + anomalias_detalle.csv (cifras del detector, mismas filas)."""
    out = anom.copy()
    out["explicacion"] = [redactar_explicacion(f) for f in out.itertuples()]
    out["fecha"] = out["fecha"].dt.strftime("%Y-%m-%d")
    out = (out.sort_values(["score", "fecha"], ascending=[False, True])
           .drop_duplicates(subset=["restaurante_id", "canal", "fecha"]).reset_index(drop=True))
    salida.mkdir(parents=True, exist_ok=True)
    out[COLUMNAS_RETO].to_csv(salida / "anomalias.csv", index=False)

    pct = lambda s: (s * 100).round(1)  # noqa: E731
    detalle = pd.DataFrame({
        "restaurante_id": out["restaurante_id"], "canal": out["canal"], "fecha": out["fecha"],
        "metrica": out["metrica"],                                   # qué disparó la alerta
        "variacion_pct": pct(out["cambio"]),                         # de esa métrica, frente a lo esperado
        "variacion_ventas_pct": pct(out["cambio_ventas"]),
        "variacion_tickets_pct": pct(out["cambio_tickets"]),
        "ventas_eur": out["ventas"].round(0),
        "esperado_ventas_eur": out["esp_ventas"].round(0),
        "impacto_eur": out["impacto_eur"].round(0),
        "z": out["z"].round(1),
        "otros_canales_pct": pct(out["otros_canales"]),
        "efecto_zona_pct": pct(np.expm1(out["comun_ventas"])),       # lo que se movió la comunidad ese día
    })
    detalle.to_csv(salida / "anomalias_detalle.csv", index=False)
    return out[COLUMNAS_RETO]


def main(entrada: Path, salida: Path, inicio: str = INICIO_DETECCION, fin: str = FIN_DETECCION) -> pd.DataFrame:
    t0 = time.perf_counter()
    df = cargar_dataset(entrada)
    categorias = {c: sorted(df[c].unique().tolist()) for c in COLS_CAT}
    print(f"Dataset: {len(df):,} filas ({int(df['explicado'].sum()):,} en días explicados)")
    anom = puntuar(detectar(df, categorias, inicio, fin))
    final = exportar(anom, salida)
    print(f"{len(final)} anomalías -> {salida / 'anomalias.csv'} ({time.perf_counter() - t0:.0f} s)")
    if len(final):
        print(final.groupby(["canal", "tipo"]).size().to_string())
    return final


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    p.add_argument("--entrada", type=Path, default=RAIZ / "datos" / "entrada")
    p.add_argument("--salida", type=Path, default=RAIZ / "datos")
    p.add_argument("--inicio", default=INICIO_DETECCION)
    p.add_argument("--fin", default=FIN_DETECCION)
    a = p.parse_args()
    main(a.entrada, a.salida, a.inicio, a.fin)
