"""Decide quién controla el tablero: un solo celular o, si no hay, el teclado."""
import time

ESPERA = 8  # segundos sin señales para dar por desconectado al celular


class Mando:
    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self.id = None
        self.activo = False
        self.visto = 0
        self.sueltos = set()  # celulares a los que el tablero les quitó el control

    def tomar(self, celular, nuevo=False):
        """`nuevo` es True cuando la persona escanea el QR o pide el control."""
        if not celular or (self.activo and celular != self.id):
            return False
        if celular in self.sueltos and not nuevo:
            return False
        self.sueltos.discard(celular)
        self.id, self.activo, self.visto = celular, True, self.reloj()
        return True

    def soltar(self):
        if self.id:
            self.sueltos.add(self.id)
        self.id, self.activo = None, False

    def revisar(self):
        """True si el celular acaba de perderse. Conserva su id para que pueda volver."""
        if self.activo and self.reloj() - self.visto > ESPERA:
            self.activo = False
            return True
        return False
