"""Un lugar que solo puede ocupar un aparato a la vez: el celular de una sesión o su pantalla."""
import time

ESPERA = 8  # segundos sin señales para darlo por desconectado


class Mando:
    def __init__(self, reloj=time.monotonic, espera=ESPERA):
        self.espera = espera
        self.reloj = reloj
        self.id = None
        self.activo = False
        self.visto = 0
        self.sueltos = set()  # aparatos a los que se les quitó el lugar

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

    def pausar(self, segundos):
        """El aparato avisó que se va; si solo recargó la página, le da tiempo de volver."""
        self.visto = min(self.visto, self.reloj() - self.espera + segundos)

    def revisar(self):
        """True si el celular acaba de perderse. Conserva su id para que pueda volver."""
        if self.activo and self.reloj() - self.visto > self.espera:
            self.activo = False
            return True
        return False
