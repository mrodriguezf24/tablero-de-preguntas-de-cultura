"""python -m unittest discover pruebas"""
import random
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from juego import Juego, cargar_categorias, leer_categoria  # noqa: E402

CAT = leer_categoria("# Prueba\nUno\n- a = 40\n- b = 30\n- c = 10\nDos\n- a = 50\n- b = 5\nTres\n- a = 9\n- b = 8\n")


class Reglas(unittest.TestCase):
    def setUp(self):
        self.j = Juego({"prueba": CAT}, random.Random(1))
        self.a("iniciar", categoria="todos", rondas=3)
        # orden fijo para las cuentas
        self.j.e["cola"] = [dict(p, tema="Prueba") for p in CAT["preguntas"]]
        self.j._poner_ronda(1)
        self.a("saltar")

    def a(self, tipo, **d):
        self.j.accion(tipo, d)

    def puntos(self):
        return [q["puntos"] for q in self.j.e["equipos"]]

    def test_completar_tablero(self):
        self.a("turno", equipo=0)
        for i in range(3):
            self.a("abrir", i=i)
        self.assertEqual(self.puntos(), [80, 0])

    def test_robo_logrado(self):
        self.a("turno", equipo=0); self.a("abrir", i=0)
        for _ in range(3):
            self.a("tache")
        self.assertTrue(self.j.e["pregunta"]["robo"])
        self.a("abrir", i=1)
        self.assertEqual(self.puntos(), [0, 70])
        self.a("abrir", i=2)  # destapar lo que faltó no suma
        self.assertEqual(self.puntos(), [0, 70])

    def test_robo_fallido_y_deshacer(self):
        self.a("turno", equipo=0); self.a("abrir", i=0)
        for _ in range(4):
            self.a("tache")
        self.assertEqual(self.puntos(), [40, 0])
        with self.assertRaises(ValueError):
            self.a("tache")
        self.a("deshacer")
        self.assertEqual(self.puntos(), [0, 0])
        self.assertTrue(self.j.e["pregunta"]["robo"])

    def test_sin_equipo_no_se_puede_jugar(self):
        antes = self.j.evento["id"]
        self.a("tache"); self.a("abrir", i=0)
        self.assertEqual(self.j.evento["id"], antes)
        self.a("abrir", i=1)  # tercer intento: aparece el aviso
        self.assertEqual(self.j.evento["tipo"], "falta_equipo")
        p = self.j.e["pregunta"]
        self.assertEqual((p["taches"], p["pozo"], any(r["abierta"] for r in p["respuestas"])), (0, 0, False))
        self.a("pregunta")  # mostrar la pregunta sí se puede
        self.assertTrue(self.j.e["pregunta"]["visible"])
        self.a("turno", equipo=1); self.a("abrir", i=0)
        self.assertEqual(self.j.e["pregunta"]["pozo"], 40)

    def test_cada_ronda_pide_equipo(self):
        self.a("asignar", equipo=0); self.a("siguiente"); self.a("saltar"); self.a("abrir", i=0)
        self.assertEqual(self.j.e["pregunta"]["pozo"], 0)

    def test_doble_y_triple(self):
        self.assertEqual(self.j.e["pregunta"]["mult"], 1)
        self.a("asignar", equipo=0); self.a("siguiente"); self.assertEqual(self.j.e["pregunta"]["mult"], 2)
        self.a("asignar", equipo=0); self.a("siguiente"); self.assertEqual(self.j.e["pregunta"]["mult"], 3)
        self.a("saltar")
        self.a("turno", equipo=1); self.a("abrir", i=0); self.a("abrir", i=1)
        self.assertEqual(self.puntos(), [0, 51])
        self.a("siguiente"); self.assertEqual(self.j.e["fase"], "final")

    def test_siguiente_espera_el_final_de_la_ronda(self):
        def bloqueado():
            with self.assertRaises(ValueError):
                self.a("siguiente")
            self.assertEqual(self.j.e["ronda"], 1)
        bloqueado()
        self.a("turno", equipo=0); self.a("abrir", i=0)
        bloqueado()
        for _ in range(3):
            self.a("tache")
        bloqueado()  # falta jugar el robo
        self.a("tache")
        self.a("siguiente")
        self.assertEqual(self.j.e["ronda"], 2)

    def test_siguiente_con_todas_destapadas(self):
        self.a("turno", equipo=0)
        for i in range(3):
            self.a("abrir", i=i)
        self.a("siguiente")
        self.assertEqual(self.j.e["ronda"], 2)

    def duelo(self, *jugadas):
        self.j._poner_ronda(1)
        for i in jugadas:
            self.a("tache") if i is None else self.a("abrir", i=i)
        return self.j.e["pregunta"]["duelo"]

    def test_duelo(self):
        self.assertIsNone(self.duelo(0))  # la más popular: ya no contesta el otro
        self.assertEqual(self.duelo(1), "segunda")
        self.assertEqual(self.duelo(None), "segunda")
        for jugadas in ((1, 0), (1, 2), (1, None), (None, 2), (None, None)):
            self.assertIsNone(self.duelo(*jugadas))
        with self.assertRaises(ValueError):
            self.duelo(1)
            self.a("turno", equipo=0)

    def test_despues_del_duelo_se_elige_equipo(self):
        self.duelo(1, None)
        p = self.j.e["pregunta"]
        self.assertEqual((p["pozo"], p["taches"], p["turno"]), (30, 0, None))
        self.a("abrir", i=0)
        self.assertFalse(self.j.e["pregunta"]["respuestas"][0]["abierta"])  # bloqueado hasta elegir
        self.a("turno", equipo=1); self.a("abrir", i=0); self.a("abrir", i=2)
        self.assertEqual(self.puntos(), [0, 80])

    def test_duelo_que_destapa_todo(self):
        self.a("asignar", equipo=0); self.a("siguiente")
        self.a("abrir", i=1); self.a("abrir", i=0); self.a("turno", equipo=1)
        self.assertEqual(self.puntos(), [0, 110])

    def test_sonidos_a_mano(self):
        for s in ("aplauso", "entrada", "silencio"):
            self.j.accion("sonido", {"tipo": "sonido", "sonido": s})  # así llega del navegador
            self.assertEqual(self.j.evento["tipo"], s)

    def test_acciones_invalidas(self):
        for tipo, d in (("nada", {}), ("abrir", {"i": 99}), ("abrir", {}), ("turno", {"equipo": 7}), (None, {})):
            with self.assertRaises(ValueError):
                self.a(tipo, **d)


class Preguntas(unittest.TestCase):
    def test_archivos_incluidos(self):
        cats, errores = cargar_categorias(RAIZ / "preguntas")
        self.assertEqual(errores, [])
        for c in cats.values():
            for p in c["preguntas"]:
                self.assertLessEqual(sum(r["puntos"] for r in p["respuestas"]), 100, p["texto"])

    def test_todos_mezcla_y_no_repite(self):
        cats, _ = cargar_categorias(RAIZ / "preguntas")
        j = Juego(cats, random.Random(3))
        vistas, temas = [], set()
        for _ in range(4):
            j.accion("iniciar", {"categoria": "todos", "rondas": 10})
            vistas += [p["texto"] for p in j.e["cola"]]
            temas |= {p["tema"] for p in j.e["cola"]}
        self.assertEqual(len(set(vistas)), 40)
        self.assertEqual(temas, {c["nombre"] for c in cats.values() if not c["adultos"]})

    def test_adultos_solo_si_se_elige(self):
        cats, _ = cargar_categorias(RAIZ / "preguntas")
        adultos = [c for c in cats.values() if c["adultos"]]
        self.assertEqual(len(adultos), 2)
        j = Juego(cats, random.Random(5))
        j.accion("iniciar", {"categoria": "todos", "rondas": 999})
        self.assertFalse({c["nombre"] for c in adultos} & {p["tema"] for p in j.e["cola"]})
        j.accion("iniciar", {"categoria": "todos-18", "rondas": 999})
        self.assertEqual({p["tema"] for p in j.e["cola"]}, {c["nombre"] for c in cats.values()})
        j.accion("iniciar", {"categoria": adultos[0]["id"], "rondas": 5})
        self.assertEqual({p["tema"] for p in j.e["cola"]}, {adultos[0]["nombre"]})

    def test_formato_malo(self):
        for t in ("", "# X", "Pregunta\n- a = 1\n- b = 2", "# X\nP\n- a", "# X\nP\n- a = 3", "# Todos\nP\n- a = 1\n- b = 1"):
            with self.assertRaises(ValueError):
                leer_categoria(t)


if __name__ == "__main__":
    unittest.main()
