"""Detector (modelo/detector.py) sobre el dataset sintético: qué detecta, qué NO detecta y formato de salida.

Necesita scikit-learn; si no está instalado, se salta.
"""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "modelo"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import datos_sinteticos as ds  # noqa: E402

HAY_SKLEARN = importlib.util.find_spec("sklearn") is not None


@unittest.skipUnless(HAY_SKLEARN, "scikit-learn no está instalado")
class TestDetector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import detector
        cls.tmp = tempfile.TemporaryDirectory()
        rutas = ds.escribir(Path(cls.tmp.name))
        salida = Path(cls.tmp.name) / "salida"
        detector.main(rutas["ventas"].parent, salida, inicio="2024-02-05", fin="2024-03-27")
        cls.a = pd.read_csv(salida / "anomalias.csv")
        cls.d = pd.read_csv(salida / "anomalias_detalle.csv")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def fila(self, rid, canal, fecha):
        m = self.a[(self.a.restaurante_id == rid) & (self.a.canal == canal) & (self.a.fecha == fecha)]
        return m.iloc[0] if len(m) else None

    def test_formato_del_reto(self):
        self.assertEqual(list(self.a.columns), ["restaurante_id", "canal", "fecha", "tipo", "score", "explicacion"])
        self.assertFalse(self.a.duplicated(["restaurante_id", "canal", "fecha"]).any())
        self.assertTrue(self.a.score.between(0.15, 0.98).all())
        self.assertTrue(set(self.a.tipo) <= {"caida", "subida"})
        self.assertFalse(self.a.explicacion.str.contains("ni evento").any())   # no hay datos de eventos

    def test_detalle_alineado_con_el_csv(self):
        clave = ["restaurante_id", "canal", "fecha"]
        self.assertTrue(self.a[clave].equals(self.d[clave]))
        self.assertTrue(set(self.d.metrica) <= {"ventas", "tickets"})

    def test_detecta_las_anomalias_inyectadas(self):
        for rid, canal, fecha in [("R001", "sala", "2024-03-06"), ("R006", "sala", "2024-03-14"),
                                  ("R005", "sala", "2024-03-24"), ("R003", "sala", "2024-03-13")]:
            with self.subTest(rid=rid, fecha=fecha):
                f = self.fila(rid, canal, fecha)
                self.assertIsNotNone(f)
                self.assertEqual(f.tipo, "caida")
        self.assertIn("junto al resto del local", self.fila("R006", "sala", "2024-03-14").explicacion)

    def test_texto_dice_tickets_solo_cuando_toca(self):
        # R003 sala 13/03: ventas iguales, tickets -40 % -> el texto debe decir "en tickets"
        self.assertIn("en tickets", self.fila("R003", "sala", "2024-03-13").explicacion)
        # R001 sala 06/03: ventas y tickets caen lo mismo -> cifra de ventas, sin "en tickets"
        self.assertNotIn("en tickets", self.fila("R001", "sala", "2024-03-06").explicacion)

    def test_no_detecta_lo_explicado(self):
        self.assertIsNone(self.fila("R002", "domicilio", "2024-03-09"))   # festivo local en madrid
        self.assertIsNone(self.fila("R004", "sala", "2024-03-07"))        # día normal
        # Caída de toda la provincia (autoking 12/03): movimiento masivo de la zona, no del local
        self.assertTrue(self.a[(self.a.canal == "autoking") & (self.a.fecha == "2024-03-12")].empty)


if __name__ == "__main__":
    unittest.main()
