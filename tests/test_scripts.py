"""Scripts del pipeline (informe_semanal.py y exportar_datos.py) sobre el dataset sintético.

Se ejecutan con --raiz apuntando a una carpeta temporal con la misma estructura que el proyecto,
para no tocar los archivos reales. Comprueban el contrato de columnas, la semana incompleta, la inyección
"domicilio gana en toledo" y que un anomalias.csv vacío no rompe nada.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import datos_sinteticos as ds  # noqa: E402

COLUMNAS_INFORME = ["semana_inicio", "semana_fin", "dias_con_datos", "semana_incompleta", "provincia", "restaurantes",
                    "canal_mejor", "var_mejor_pct", "ventaja_pp", "restaurantes_mejor", "muestra_pequena",
                    "var_sala_pct", "var_domicilio_pct", "var_autoking_pct",
                    "canal_mas_ventas", "cuota_canal_mas_ventas_pct",
                    "alertas_total", "alertas_sala", "alertas_domicilio", "alertas_autoking",
                    "festivos", "explicacion", "hipotesis"]


def ejecutar(script, carpeta, *args):
    r = subprocess.run([sys.executable, str(RAIZ / "pipeline" / script), "--raiz", str(carpeta), *args], cwd=carpeta,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    if r.returncode != 0:
        raise AssertionError(f"{script} falló:\n{r.stdout}\n{r.stderr}")
    return r.stdout


class TestInformeSemanal(unittest.TestCase):
    def informe(self, anomalias_vacias=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        ds.escribir(d, anomalias_vacias)
        ejecutar("informe_semanal.py", d)
        self.assertTrue((d / "web" / "datos" / "informe_datos.js").exists())
        return pd.read_csv(d / "informes" / "informe_semanal.csv", encoding="utf-8-sig")

    def test_contrato_y_semanas(self):
        inf = self.informe()
        self.assertEqual(list(inf.columns), COLUMNAS_INFORME)
        self.assertEqual(sorted(inf.provincia.unique()), ["Madrid", "Toledo"])   # R007 sin provincia, fuera
        # Última semana (25/03, 3 días): incompleta, sin ganador y avisado en la explicación
        ult = inf[inf.semana_inicio == "2024-03-25"]
        self.assertTrue(ult.semana_incompleta.all())
        self.assertTrue((ult.dias_con_datos == 3).all())
        self.assertTrue(ult.canal_mejor.isna().all())
        self.assertTrue(ult.explicacion.str.startswith("Semana incompleta").all())
        # Primeras 4 semanas: menos de 28 días de base (MIN_DIAS_BASE) -> sin ganador; la 5ª ya compara
        self.assertTrue(inf[inf.semana_inicio < "2024-01-29"].canal_mejor.isna().all())
        self.assertTrue(inf[inf.semana_inicio == "2024-01-29"].canal_mejor.notna().all())
        # Hipótesis siempre marcada como tal
        h = inf.hipotesis.dropna()
        self.assertTrue(h.str.startswith("Hipótesis:").all())

    def test_inyeccion_domicilio_gana_en_toledo(self):
        inf = self.informe()
        fila = inf[(inf.semana_inicio == "2024-03-04") & (inf.provincia == "Toledo")].iloc[0]
        self.assertEqual(fila.canal_mejor, "domicilio")
        self.assertAlmostEqual(fila.var_mejor_pct, 30, delta=3)

    def test_inyeccion_alertas_y_festivo(self):
        inf = self.informe()
        fila = inf[(inf.semana_inicio == "2024-03-11") & (inf.provincia == "Madrid")].iloc[0]
        self.assertEqual(fila.alertas_autoking, 4)             # caída de zona inyectada el 12/03
        fila = inf[(inf.semana_inicio == "2024-03-04") & (inf.provincia == "Madrid")].iloc[0]
        self.assertIn("09/03", fila.festivos)

    def test_anomalias_vacias(self):
        inf = self.informe(anomalias_vacias=True)
        self.assertEqual(int(inf.alertas_total.sum()), 0)


class TestExportarDatos(unittest.TestCase):
    def test_genera_js_con_provincias(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            ds.escribir(d)
            ejecutar("exportar_datos.py", d)
            js = (d / "web" / "datos" / "datos_reales.js").read_text(encoding="utf-8")
            rest = json.loads(js.split("window.RESTAURANTES = ")[1].split(";\n")[0])
            prov = {r["restaurante_id"]: r["provincia"] for r in rest}
            self.assertEqual(prov["R001"], "madrid")          # lee datos/entrada/restaurantes.csv
            self.assertTrue((d / "web" / "datos" / "ventas.js").exists())


if __name__ == "__main__":
    unittest.main()
