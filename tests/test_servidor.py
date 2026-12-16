"""Servidor de extremo a extremo con el dataset sintético: HTTP real, sin IA (usar_ia=false), sin red externa."""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import datos_sinteticos as ds  # noqa: E402

FORMATO = {"descripcion": str, "causa_probable": str, "confianza_causa": str, "accion_propuesta": str,
           "detalle_accion": str, "responsables": list, "origen": str}


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        rutas = ds.escribir(Path(cls.tmp.name))
        # servidor.py lee las rutas al importarse
        os.environ.update(ANOMALIAS_CSV=str(rutas["anomalias"]), VENTAS_CSV=str(rutas["ventas"]),
                          CALENDARIO_CSV=str(rutas["calendario"]), RESTAURANTES_CSV=str(rutas["restaurantes"]))
        import servidor
        from http.server import ThreadingHTTPServer
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), servidor.Manejador)
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmp.cleanup()
        for k in ("ANOMALIAS_CSV", "VENTAS_CSV", "CALENDARIO_CSV", "RESTAURANTES_CSV"):
            os.environ.pop(k, None)

    def post(self, ruta, cuerpo):
        req = urllib.request.Request(self.url + ruta, data=json.dumps(cuerpo).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_estado(self):
        with urllib.request.urlopen(self.url + "/api/estado", timeout=10) as r:
            j = json.loads(r.read())
        self.assertEqual(j["anomalias_cargadas"], len(ds.anomalias()))
        self.assertTrue(j["capa_estadistica"])

    def test_explicar_formato_de_salida(self):
        for caso, (rid, canal, fecha, tipo) in ds.INYECCIONES.items():
            with self.subTest(caso):
                cod, j = self.post("/api/explicar", {"restaurante_id": rid, "canal": canal, "tipo": tipo,
                                                     "fechas": [fecha], "modo": "gerente", "usar_ia": False})
                self.assertEqual(cod, 200)
                self.assertEqual(set(j), set(FORMATO))          # sin 'contexto' ni claves extra
                for k, t in FORMATO.items():
                    self.assertIsInstance(j[k], t, k)
                self.assertNotRegex(json.dumps(j, ensure_ascii=False), r"\bR\d{3}\b")

    def test_validacion_de_entrada(self):
        base = {"restaurante_id": "R001", "canal": "sala", "tipo": "caida", "fechas": ["2024-03-06"]}
        malos = [{"canal": "terraza"}, {"tipo": "baja"}, {"fechas": []}, {"fechas": ["06/03/2024"]},
                 {"restaurante_id": "R001; DROP"}, {"usar_ia": "false"}]
        for cambio in malos:
            with self.subTest(cambio):
                cod, j = self.post("/api/explicar", {**base, **cambio})
                self.assertEqual(cod, 400)
                self.assertIn("error", j)
        cod, _ = self.post("/api/preguntar", {**base, "pregunta": ""})
        self.assertEqual(cod, 400)

    def test_sirve_la_web(self):
        for ruta in ("/index.html", "/app.js", "/datos/datos_reales.js"):
            with self.subTest(ruta), urllib.request.urlopen(self.url + ruta, timeout=30) as r:
                self.assertEqual(r.status, 200)
                r.read()

    def test_no_sirve_codigo_ni_secretos(self):
        for ruta in ("/servidor.py", "/.env", "/asistente.py", "/anomalias.csv", "/datos_entrada/ventas_diarias.csv",
                     "/backend/servidor.py"):
            with self.subTest(ruta), self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(self.url + ruta, timeout=10)
            self.assertEqual(e.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
