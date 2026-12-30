"""Una sesión: su partida, la pantalla que la abrió y el celular que la controla."""
import json
import secrets

from juego import Juego
from mando import Mando

TOTAL = 4
ESPERA_TABLERO = 20  # segundos sin señales para dar por libre la sesión
ARRANQUE = secrets.token_hex(4)  # cambia cada vez que se abre el servidor

TABLERO, CONTROL, VER = "tablero", "control", "ver"


class Sala:
    def __init__(self, n, categorias):
        self.n = n
        self.juego = Juego(categorias)
        self.tablero = Mando(espera=ESPERA_TABLERO)
        self.celular = Mando()
        self.clientes = {}  # cola -> (papel, id)
        self.version = 0

    def _datos(self, e):
        return dict(e, sala=self.n, version=self.version, arranque=ARRANQUE)

    def estado(self):
        return self._datos(dict(self.juego.publico(), celular=self.celular.activo))

    def resumen(self):
        e = self.juego.e
        return {"n": self.n, "ocupada": self.tablero.activo, "jugando": e["fase"] == "juego",
                "ronda": e["ronda"], "rondas": e["rondas"]}

    def difundir(self):
        self.version += 1
        completo = json.dumps(self.estado(), ensure_ascii=False)
        tapado = json.dumps(self._datos(self.juego.para_espectador()), ensure_ascii=False)
        for cola, (papel, quien) in list(self.clientes.items()):
            if papel == VER:
                cola.put(tapado)
            elif papel == CONTROL:
                cola.put(completo if quien == self.celular.id else '{"sin_control": true}')
            else:
                cola.put(completo if quien == self.tablero.id else '{"sin_sala": true}')

    def salir(self):
        self.tablero.soltar()
        self.celular.soltar()

    def cerrar(self):
        """Saca a quien esté y borra la partida: la sesión queda como recién abierta."""
        self.salir()
        usadas = self.juego.usadas
        self.juego = Juego(self.juego.categorias)
        self.juego.usadas = usadas  # para no repetir preguntas
        self.difundir()

    def revisar(self):
        self.tablero.revisar()
        if self.celular.revisar():
            self.difundir()
