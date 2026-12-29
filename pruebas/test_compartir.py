import http.client
import json
import sys
import threading
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import compartir  # noqa: E402
import servidor  # noqa: E402
from juego import Juego, cargar_categorias  # noqa: E402

CLAVE = "clave-de-prueba"


class Permisos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        servidor.juego = Juego(cargar_categorias(RAIZ / "preguntas")[0])
        servidor.CLAVE = CLAVE
        cls.servidores = [servidor.Servidor(("127.0.0.1", 0), c) for c in (servidor.Peticion, servidor.PeticionRemota)]
        for s in cls.servidores:
            threading.Thread(target=s.serve_forever, daemon=True).start()
        cls.local, cls.remoto = (s.server_address[1] for s in cls.servidores)

    @classmethod
    def tearDownClass(cls):
        for s in cls.servidores:
            s.shutdown()
            s.server_close()

    def pedir(self, puerto, ruta, datos=None, **cabeceras):
        c = http.client.HTTPConnection("127.0.0.1", puerto, timeout=5)
        h = {k.replace("_", "-"): v for k, v in cabeceras.items()}
        if datos is not None:
            h["Content-Type"] = "application/json"
        c.request("POST" if datos is not None else "GET", ruta, json.dumps(datos) if datos is not None else None, h)
        r = c.getresponse()
        if ruta.startswith("/api/eventos") and r.status == 200:
            cuerpo = r.fp.readline().decode()[6:]
        else:
            cuerpo = r.read().decode()
        c.close()
        return r.status, cuerpo

    def test_por_internet_sin_clave_no_se_controla(self):
        # Fingir que se es «localhost» tampoco sirve.
        for host in ("juego.ejemplo.ts.net", "localhost", "127.0.0.1"):
            for ruta, datos in (("/api/accion", {"tipo": "elegir"}), ("/api/tomar", {"nuevo": True}), ("/api/soltar", {}),
                                ("/api/preguntas", {"texto": "# X"}), ("/api/preguntas", None), ("/api/enlaces", None),
                                ("/api/eventos?control=abc", None)):
                self.assertEqual(self.pedir(self.remoto, ruta, datos, Host=host, X_Control="abc")[0], 403, (host, ruta))
        self.assertEqual(self.pedir(self.remoto, "/api/enlaces", X_Clave="otra")[0], 403)

    def test_no_se_sirven_archivos_privados(self):
        for ruta in ("/datos/clave.txt", "/web/../datos/clave.txt", "/web/%2e%2e/servidor.py", "/sonidos/../juego", "/servidor.py"):
            self.assertEqual(self.pedir(self.remoto, ruta)[0], 404, ruta)

    def test_con_clave_si(self):
        self.assertEqual(self.pedir(self.remoto, "/api/enlaces", X_Clave=CLAVE)[0], 200)
        self.assertEqual(self.pedir(self.remoto, "/api/accion", {"tipo": "elegir"}, X_Clave=CLAVE)[0], 200)

    def test_el_espectador_no_recibe_respuestas_tapadas(self):
        self.pedir(self.local, "/api/accion", {"tipo": "iniciar", "categoria": "comida"})
        self.pedir(self.local, "/api/accion", {"tipo": "turno", "equipo": 0})
        p = servidor.juego.e["pregunta"]
        cuerpo = self.pedir(self.remoto, "/api/eventos")[1]
        self.assertNotIn(p["texto"], cuerpo)
        self.pedir(self.local, "/api/accion", {"tipo": "abrir", "i": 1})
        e = json.loads(self.pedir(self.remoto, "/api/eventos")[1])
        self.assertTrue(e["espectador"])
        self.assertEqual(e["pregunta"]["texto"], p["texto"])
        vistas = [r.get("texto") for r in e["pregunta"]["respuestas"]]
        self.assertEqual([v for v in vistas if v], [servidor.juego.e["pregunta"]["respuestas"][1]["texto"]])
        self.assertNotIn(CLAVE, json.dumps(e))


class Tailscale(unittest.TestCase):
    def test_no_pisa_otros_servicios(self):
        self.assertEqual(compartir.puerto_libre({}), 443)
        self.assertEqual(compartir.puerto_libre({"TCP": {"443": {"HTTPS": True}}}), 8443)
        self.assertEqual(compartir.puerto_libre({"TCP": {"443": {}}, "Foreground": {"a": {"TCP": {"8443": {}}}}}), 10000)
        self.assertIsNone(compartir.puerto_libre({"TCP": {"443": {}, "8443": {}, "10000": {}}}))

    def test_detecta_el_enlace(self):
        config = {"Foreground": {"s": {"AllowFunnel": {"pc.red.ts.net:443": True}}}}
        self.assertTrue(compartir.esta_publicado(config, "pc.red.ts.net", 443))
        self.assertFalse(compartir.esta_publicado(config, "pc.red.ts.net", 8443))
        self.assertFalse(compartir.esta_publicado(None, "pc.red.ts.net", 443))


if __name__ == "__main__":
    unittest.main()
