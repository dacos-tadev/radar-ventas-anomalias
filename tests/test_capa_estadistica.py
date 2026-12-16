"""Capa estadística: inyección de anomalías conocidas y comparación con lo que detecta."""
import json
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

import capa_estadistica as ce  # noqa: E402
import datos_sinteticos as ds  # noqa: E402


class TestCapaEstadistica(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = ce.construir_fuentes(ds.ventas(), ds.calendario(), ds.restaurantes(), ds.anomalias())

    def hechos(self, caso):
        rid, canal, fecha, tipo = ds.INYECCIONES[caso]
        h = ce.hechos_alerta(self.f, rid, canal, fecha, tipo)
        json.dumps(h, allow_nan=False)  # siempre JSON válido (sin NaN)
        return h

    # --- "lo normal" igual que app.js -------------------------------------------------
    def test_lo_normal_salta_dias_con_alerta(self):
        # Miércoles anteriores a 2024-03-06: 28/02, 21/02, 14/02 (alerta -> se salta) y 07/02
        n = ce.lo_normal(self.f, "R001", "sala", date(2024, 3, 6))
        self.assertEqual(n["dias_usados"], 3)
        esperados = sorted(round(ce._valor(self.f, "R001", "sala", date(2024, 2, d))[0]) for d in (28, 21, 7))
        self.assertEqual((n["minimo"], n["mediana"], n["maximo"]), (esperados[0], esperados[1], esperados[2]))

    def test_gravedad_mismos_cortes_que_la_interfaz(self):
        self.assertEqual([ce.gravedad(s) for s in (0.95, 0.9, 0.8, 0.6, 0.5, None)],
                         ["muy fuerte", "fuerte", "fuerte", "moderada", "leve", None])

    # --- inyecciones ---------------------------------------------------------------
    def test_caida_aislada_confirmada(self):
        h = self.hechos("caida_aislada")
        self.assertTrue(h["disponible"])
        self.assertAlmostEqual(h["variacion_pct"], -60, delta=3)
        self.assertEqual(h["coherencia_con_alerta"], "confirmada")
        self.assertEqual(h["alcance"], "solo este canal")
        self.assertEqual(h["persistencia"]["lectura"], "puntual")
        self.assertLess(h["diferencia_eur"], 0)

    def test_subida_por_ticket_medio_y_festivo(self):
        h = self.hechos("subida_ticket_medio")
        self.assertEqual(h["coherencia_con_alerta"], "confirmada")
        self.assertEqual(h["origen_del_cambio"], "gasto por ticket (ticket medio)")
        self.assertAlmostEqual(h["variacion_tickets_pct"], 0, delta=3)
        self.assertEqual(h["calendario"]["festivo"], "festivo local")

    def test_caida_de_toda_la_zona(self):
        h = self.hechos("caida_zona")
        self.assertEqual(h["alcance"], "toda la zona")
        self.assertEqual(h["zona"]["locales_misma_direccion"], 3)

    def test_caida_persistente(self):
        h = self.hechos("caida_persistente")
        self.assertEqual(h["persistencia"]["lectura"], "persistente")
        self.assertEqual(h["persistencia"]["racha_dias_seguidos"], 7)

    def test_episodio_de_varios_dias(self):
        # 3er día de la caída de R005 (empieza el 18/03): aún no es persistente
        h = ce.hechos_alerta(self.f, "R005", "sala", "2024-03-20", "caida")
        self.assertEqual(h["persistencia"]["racha_dias_seguidos"], 3)
        self.assertEqual(h["persistencia"]["lectura"], "varios días seguidos")

    def test_caida_de_todo_el_local(self):
        h = self.hechos("caida_todo_local")
        self.assertEqual(h["alcance"], "varios canales del local")
        self.assertTrue(all(o["misma_direccion"] for o in h["otros_canales_del_local"]))

    def test_alerta_que_los_datos_no_confirman(self):
        h = self.hechos("no_se_confirma")
        self.assertEqual(h["coherencia_con_alerta"], "no_se_confirma")
        self.assertEqual(h["confirmada_por"], [])

    def test_caida_solo_de_tickets_se_confirma(self):
        # Antes salía "no_se_confirma" porque solo se miraban las ventas
        h = self.hechos("caida_solo_tickets")
        self.assertAlmostEqual(h["variacion_pct"], 0, delta=3)
        self.assertEqual(h["coherencia_con_alerta"], "confirmada")
        self.assertEqual(h["confirmada_por"], ["tickets"])

    def test_caida_frente_a_la_zona_se_confirma(self):
        # El local no cambia, pero el resto de la provincia sube un 50 %: es una caída relativa
        h = self.hechos("caida_frente_a_zona")
        self.assertAlmostEqual(h["variacion_pct"], 0, delta=3)
        self.assertAlmostEqual(h["variacion_frente_a_la_zona_pct"], -33, delta=3)
        self.assertEqual(h["confirmada_por"], ["frente a la zona"])

    def test_cifras_del_detector(self):
        detalle = pd.DataFrame([{"restaurante_id": "R001", "canal": "sala", "fecha": "2024-03-06", "metrica": "ventas",
                                 "variacion_pct": -59.5, "variacion_ventas_pct": -59.5, "variacion_tickets_pct": -59.9,
                                 "esperado_ventas_eur": 1098.0, "impacto_eur": -654.0, "efecto_zona_pct": -1.0}])
        f = ce.construir_fuentes(ds.ventas(), ds.calendario(), ds.restaurantes(), ds.anomalias(), detalle)
        h = ce.hechos_alerta(f, "R001", "sala", "2024-03-06", "caida")
        self.assertEqual(h["segun_detector"]["impacto_eur"], -654.0)
        self.assertIsNone(self.hechos("caida_zona")["segun_detector"])   # sin detalle -> None

    def test_niveles_unificados(self):
        self.assertEqual([ce.nivel(s) for s in (0.95, 0.8, 0.6, 0.5, None)], ["rojo", "naranja", "amarillo", "gris", None])

    def test_dias_sin_ventas_detectados(self):
        # R002 sala no tiene ventas del 05/02 al 11/02 (hueco inyectado)
        h = ce.hechos_alerta(self.f, "R002", "sala", "2024-02-20", "caida")
        self.assertEqual(h["dias_sin_ventas_4_semanas_previas"], 7)

    # --- casos límite --------------------------------------------------------------
    def test_base_insuficiente(self):
        h = self.hechos("base_insuficiente")
        self.assertFalse(h["disponible"])
        self.assertIn("semanas anteriores", h["motivo"])

    def test_local_sin_provincia(self):
        h = self.hechos("sin_provincia")
        self.assertTrue(h["disponible"])
        self.assertIsNone(h["zona"])
        self.assertIsNone(h["calendario"])

    def test_local_inexistente(self):
        h = self.hechos("local_inexistente")
        self.assertFalse(h["disponible"])

    def test_sin_fuentes(self):
        self.assertFalse(ce.hechos_alerta(None, "R001", "sala", "2024-03-06", "caida")["disponible"])

    def test_fecha_no_valida(self):
        self.assertFalse(ce.hechos_alerta(self.f, "R001", "sala", "06/03/2024", "caida")["disponible"])

    def test_fecha_fuera_del_periodo(self):
        self.assertFalse(ce.hechos_alerta(self.f, "R001", "sala", "2030-01-01", "caida")["disponible"])

    def test_dataset_vacio(self):
        vacio = ds.ventas().iloc[0:0]
        f = ce.construir_fuentes(vacio, None, None, pd.DataFrame(columns=ds.anomalias().columns))
        h = ce.hechos_alerta(f, "R001", "sala", "2024-03-06", "caida")
        self.assertFalse(h["disponible"])

    def test_columnas_obligatorias(self):
        with self.assertRaises(ValueError):
            ce.construir_fuentes(ds.ventas().drop(columns=["tickets"]))


if __name__ == "__main__":
    unittest.main()
