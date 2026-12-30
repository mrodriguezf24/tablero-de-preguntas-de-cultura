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

    def tomar(self, celular, nuevo=False):
        """`nuevo` es True cuando la persona pide el lugar: escanea el QR o abre la sesión.
        Sin eso solo vuelve quien ya lo tenía, así una página olvidada no lo ocupa sola."""
        if not celular or (self.activo and celular != self.id):
            return False
        if celular != self.id and not nuevo:
            return False
        self.id, self.activo, self.visto = celular, True, self.reloj()
        return True

    def soltar(self):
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
