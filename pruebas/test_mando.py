import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mando import ESPERA, Mando  # noqa: E402


class UnSoloCelular(unittest.TestCase):
    def setUp(self):
        self.t = 0
        self.m = Mando(lambda: self.t)

    def test_el_segundo_no_entra(self):
        self.assertTrue(self.m.tomar("a", nuevo=True))
        self.assertFalse(self.m.tomar("b", nuevo=True))
        self.assertTrue(self.m.tomar("a"))

    def test_desconexion_y_regreso(self):
        self.m.tomar("a", nuevo=True)
        self.t = ESPERA + 1
        self.assertTrue(self.m.revisar())
        self.assertFalse(self.m.activo)
        self.assertFalse(self.m.revisar())
        self.assertTrue(self.m.tomar("a"))

    def test_otro_ocupa_el_lugar_libre(self):
        self.m.tomar("a", nuevo=True)
        self.t = ESPERA + 1
        self.m.revisar()
        self.assertTrue(self.m.tomar("b", nuevo=True))
        self.assertFalse(self.m.tomar("a"))

    def test_soltar(self):
        self.m.tomar("a", nuevo=True)
        self.m.soltar()
        self.assertFalse(self.m.tomar("a"))  # una señal vieja no recupera el control
        self.assertTrue(self.m.tomar("a", nuevo=True))

    def test_una_pagina_olvidada_no_ocupa_el_lugar(self):
        self.assertFalse(self.m.tomar("vieja"))  # por ejemplo, tras reiniciar el servidor
        self.assertTrue(self.m.tomar("vieja", nuevo=True))

    def test_pausar_da_tiempo_de_recargar(self):
        self.m.tomar("a", nuevo=True)
        self.m.pausar(5)
        self.t = 4
        self.assertFalse(self.m.revisar())
        self.t = 6
        self.assertTrue(self.m.revisar())

    def test_sin_id(self):
        self.assertFalse(self.m.tomar(None))
        self.assertFalse(self.m.tomar(""))


if __name__ == "__main__":
    unittest.main()
