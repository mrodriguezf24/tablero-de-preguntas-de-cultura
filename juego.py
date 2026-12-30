"""Reglas del juego. No sabe nada de red ni de pantallas."""
import copy
import random
import re
import unicodedata
import uuid
from pathlib import Path

TODOS = "todos"
TODOS_ADULTOS = "todos-18"  # la misma mezcla, con las categorías +18
MAX_RESPUESTAS = 8
INTENTOS_AVISO = 3  # toques sin equipo antes de recordar que hay que elegirlo


def slug(texto):
    plano = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plano).strip("-")


def leer_categoria(texto):
    """Convierte el texto de una categoría en datos. Lanza ValueError si algo está mal."""
    nombre, preguntas = None, []
    for n, linea in enumerate(texto.splitlines(), 1):
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith("#"):
            if nombre is None:
                nombre = linea.lstrip("# ").strip()
        elif linea.startswith("-"):
            m = re.match(r"^-\s*(.+?)\s*=\s*(\d{1,3})$", linea)
            if not m:
                raise ValueError("Línea %d: escribe la respuesta así: - Respuesta = 30" % n)
            if not preguntas:
                raise ValueError("Línea %d: hay una respuesta antes de la primera pregunta" % n)
            preguntas[-1]["respuestas"].append({"texto": m.group(1), "puntos": int(m.group(2))})
        else:
            preguntas.append({"texto": linea, "respuestas": []})
    if not nombre or not slug(nombre):
        raise ValueError("Falta el nombre de la categoría en la primera línea: # Nombre")
    if slug(nombre) in (TODOS, TODOS_ADULTOS):
        raise ValueError("Ese nombre está reservado para «Todos los temas»")
    if not preguntas:
        raise ValueError("La categoría no tiene preguntas")
    for p in preguntas:
        total = len(p["respuestas"])
        if not 2 <= total <= MAX_RESPUESTAS:
            raise ValueError("«%s» debe tener de 2 a %d respuestas (tiene %d)" % (p["texto"], MAX_RESPUESTAS, total))
        p["respuestas"].sort(key=lambda r: -r["puntos"])
    # Las categorías con «+18» en el nombre solo salen si alguien las elige.
    return {"id": slug(nombre), "nombre": nombre, "adultos": "+18" in nombre, "preguntas": preguntas}


def cargar_categorias(carpeta):
    categorias, errores = {}, []
    for archivo in sorted(Path(carpeta).glob("*.txt")):
        try:
            cat = leer_categoria(archivo.read_text(encoding="utf-8-sig"))
            cat["archivo"] = archivo.name
            categorias[cat["id"]] = cat
        except (ValueError, UnicodeDecodeError) as e:
            errores.append("%s: %s" % (archivo.name, e))
    return categorias, errores


class Juego:
    def __init__(self, categorias, azar=None):
        self.categorias = categorias
        self.azar = azar or random.Random()
        self.usadas = set()
        self.historia = []
        self.intentos = 0
        self.evento = {"id": 0, "tipo": None}
        self.musica = True
        self.e = self._inicial(["Equipo 1", "Equipo 2"])

    @staticmethod
    def _inicial(nombres):
        return {
            "fase": "menu",
            "equipos": [{"nombre": n, "puntos": 0} for n in nombres],
            "categoria": None,
            "ronda": 0,
            "rondas": 0,
            "cola": [],
            "pregunta": None,
        }

    # ---------- lo que ven las pantallas ----------
    def publico(self):
        e = {k: v for k, v in self.e.items() if k != "cola"}
        e["evento"] = self.evento
        e["musica"] = self.musica
        e["puede_deshacer"] = bool(self.historia)
        e["categorias"] = [
            {"id": c["id"], "nombre": c["nombre"], "total": len(c["preguntas"]), "adultos": c["adultos"]}
            for c in self.categorias.values()
        ]
        return e

    def para_espectador(self):
        """Lo mismo, pero sin lo que todavía está tapado en el tablero."""
        e = self.publico()
        p = e["pregunta"]
        if p:
            e["pregunta"] = dict(
                p,
                texto=p["texto"] if p["visible"] else "",
                respuestas=[r if r["abierta"] else {"abierta": False} for r in p["respuestas"]],
            )
        e["espectador"] = True
        return e

    # ---------- acciones ----------
    def accion(self, tipo, datos):
        metodo = getattr(self, "do_" + tipo, None) if isinstance(tipo, str) else None
        if metodo is None:
            raise ValueError("Acción desconocida")
        antes = copy.deepcopy(self.e)
        try:
            metodo(datos)
        except (KeyError, TypeError, IndexError):
            self.e = antes
            raise ValueError("Datos incompletos")
        except ValueError:
            self.e = antes
            raise
        if tipo != "deshacer" and self.e != antes:
            self.historia = (self.historia + [antes])[-60:]

    def _suena(self, tipo):
        self.evento = {"id": self.evento["id"] + 1, "tipo": tipo}

    def _equipo(self, datos):
        n = datos["equipo"]
        if n not in (0, 1) or isinstance(n, bool):
            raise ValueError("Equipo inválido")
        return n

    def _pregunta(self):
        if self.e["fase"] != "juego":
            raise ValueError("No hay una pregunta en juego")
        return self.e["pregunta"]

    def _falta_equipo(self, p):
        """True si la jugada está bloqueada porque nadie eligió equipo."""
        if p["duelo"] or p["turno"] is not None or p["ganador"] is not None:
            return False
        self.intentos += 1
        if self.intentos >= INTENTOS_AVISO:
            self.intentos = 0
            self._suena("falta_equipo")
        return True

    def do_menu(self, datos):
        self.e = self._inicial([q["nombre"] for q in self.e["equipos"]])
        self._suena("menu")

    def do_elegir(self, datos):
        self.e["fase"] = "categorias"
        self._suena("clic")

    def do_iniciar(self, datos):
        cat, rondas = datos["categoria"], int(datos.get("rondas", 5))
        if cat not in (TODOS, TODOS_ADULTOS) and cat not in self.categorias:
            raise ValueError("Esa categoría no existe")
        ids = [cat]
        if cat == TODOS:
            ids = [c for c, d in self.categorias.items() if not d["adultos"]]
        elif cat == TODOS_ADULTOS:
            ids = list(self.categorias)
        todas = [(c, i) for c in ids for i in range(len(self.categorias[c]["preguntas"]))]
        if not todas:
            raise ValueError("No hay preguntas")
        rondas = max(1, min(rondas, len(todas)))
        clave = lambda x: self.categorias[x[0]]["preguntas"][x[1]]["texto"]
        nuevas = [x for x in todas if clave(x) not in self.usadas]
        repetidas = [x for x in todas if clave(x) in self.usadas]
        self.azar.shuffle(nuevas)
        self.azar.shuffle(repetidas)
        cola = (nuevas + repetidas)[:rondas]
        if len(nuevas) < rondas:  # ya salieron todas: se vuelve a barajar desde cero
            self.usadas -= {clave(x) for x in todas}
        self.usadas |= {clave(x) for x in cola}
        nombres = [q["nombre"] for q in self.e["equipos"]]
        self.e = self._inicial(nombres)
        self.e.update(
            fase="juego",
            categoria={TODOS: "Todos los temas", TODOS_ADULTOS: "Todo, con +18"}.get(cat) or self.categorias[cat]["nombre"],
            rondas=rondas,
            cola=[dict(copy.deepcopy(self.categorias[c]["preguntas"][i]), tema=self.categorias[c]["nombre"]) for c, i in cola],
        )
        self._poner_ronda(1)
        self._suena("entrada")

    def _poner_ronda(self, n):
        self.intentos = 0
        base, total = self.e["cola"][n - 1], self.e["rondas"]
        faltan = total - n
        self.e["ronda"] = n
        self.e["pregunta"] = {
            "id": uuid.uuid4().hex,
            "texto": base["texto"],
            "tema": base["tema"],
            "visible": False,
            "respuestas": [dict(r, abierta=False) for r in base["respuestas"]],
            "mult": 1 if total < 3 else {0: 3, 1: 2}.get(faltan, 1),
            # Duelo inicial: contesta un equipo y, si no dijo la más popular, el otro.
            # "primera" -> "segunda" -> None, y entonces se elige qué equipo inicia.
            "duelo": "primera",
            "turno": None,
            "taches": 0,
            "robo": False,
            "pozo": 0,
            "ganador": None,
        }

    def do_pregunta(self, datos):
        p = self._pregunta()
        p["visible"] = not p["visible"]
        self._suena("pregunta" if p["visible"] else "clic")

    def do_saltar(self, datos):
        p = self._pregunta()
        if not p["duelo"] or p["ganador"] is not None:
            raise ValueError("No hay un duelo en juego")
        p["duelo"] = None
        self._suena("clic")

    def do_turno(self, datos):
        p = self._pregunta()
        if p["ganador"] is not None:
            raise ValueError("La ronda ya terminó")
        if p["duelo"]:
            raise ValueError("Primero juega el duelo, o sáltalo")
        p["turno"] = self._equipo(datos)
        self.intentos = 0
        p["taches"], p["robo"] = 0, False
        if all(r["abierta"] for r in p["respuestas"]):  # el duelo destapó todo
            return self._ganar(p["turno"])
        self._suena("clic")

    def do_abrir(self, datos):
        p = self._pregunta()
        i = datos["i"]
        if not isinstance(i, int) or not 0 <= i < len(p["respuestas"]):
            raise ValueError("Esa respuesta no existe")
        r = p["respuestas"][i]
        if r["abierta"] or self._falta_equipo(p):
            return
        r["abierta"] = True
        p["visible"] = True
        if p["ganador"] is not None:  # solo se está mostrando lo que faltó
            self._suena("revelar")
            return
        p["pozo"] += r["puntos"]
        if p["duelo"]:
            popular = r["puntos"] == max(x["puntos"] for x in p["respuestas"])
            p["duelo"] = "segunda" if p["duelo"] == "primera" and not popular else None
            self._suena("correcto")
            return
        completo = all(x["abierta"] for x in p["respuestas"])
        if p["robo"] or completo:
            self._ganar(p["turno"])
        else:
            self._suena("correcto")

    def do_tache(self, datos):
        p = self._pregunta()
        if p["ganador"] is not None:
            raise ValueError("La ronda ya terminó")
        if self._falta_equipo(p):
            return
        if p["duelo"]:  # en el duelo, fallar no cuenta como tache
            p["duelo"] = "segunda" if p["duelo"] == "primera" else None
            self._suena("tache1")
            return
        if p["robo"]:  # falló el robo: gana el equipo original
            self._ganar(1 - p["turno"], "tache_robo")
        else:
            p["taches"] += 1
            self._suena("tache%d" % p["taches"])
            if p["taches"] == 3:
                p["robo"] = True
                p["turno"] = 1 - p["turno"]

    def do_asignar(self, datos):
        p = self._pregunta()
        if p["ganador"] is not None:
            raise ValueError("Los puntos ya se entregaron")
        self._ganar(self._equipo(datos))

    def _ganar(self, equipo, sonido="ronda"):
        p = self.e["pregunta"]
        self.e["equipos"][equipo]["puntos"] += p["pozo"] * p["mult"]
        p["ganador"], p["duelo"] = equipo, None
        self._suena(sonido)

    def do_mult(self, datos):
        p = self._pregunta()
        if p["ganador"] is not None:
            raise ValueError("Los puntos ya se entregaron")
        if datos["mult"] not in (1, 2, 3):
            raise ValueError("Multiplicador inválido")
        p["mult"] = datos["mult"]
        self._suena("clic")

    def do_siguiente(self, datos):
        if self._pregunta()["ganador"] is None:
            raise ValueError("Primero termina la ronda: destapa todas las respuestas o juega el robo")
        if self.e["ronda"] >= self.e["rondas"]:
            self.do_terminar(datos)
        else:
            self._poner_ronda(self.e["ronda"] + 1)
            self._suena("pregunta")

    def do_terminar(self, datos):
        self._pregunta()
        self.e["fase"] = "final"
        self._suena("gana")

    def do_nombre(self, datos):
        nombre = " ".join(str(datos["nombre"]).split())[:18]
        self.e["equipos"][self._equipo(datos)]["nombre"] = nombre or "Equipo %d" % (datos["equipo"] + 1)

    def do_ajustar(self, datos):
        q = self.e["equipos"][self._equipo(datos)]
        q["puntos"] = max(0, q["puntos"] + max(-500, min(500, int(datos["delta"]))))
        self._suena("clic")

    def do_sonido(self, datos):
        if datos["sonido"] not in ("entrada", "correcto", "tache1", "gana", "aplauso", "silencio"):
            raise ValueError("Sonido desconocido")
        self._suena(datos["sonido"])

    def do_musica(self, datos):
        self.musica = not self.musica

    def do_deshacer(self, datos):
        if not self.historia:
            raise ValueError("No hay nada que deshacer")
        self.e = self.historia.pop()
        self._suena("silencio")
