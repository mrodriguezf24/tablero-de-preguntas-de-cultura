"""Servidor local del tablero. Solo usa la biblioteca estándar de Python (3.8+)."""
import argparse
import hmac
import json
import mimetypes
import queue
import re
import secrets
import socket
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import compartir
from juego import Juego, cargar_categorias, leer_categoria
from mando import Mando

RAIZ = Path(__file__).resolve().parent
WEB, SONIDOS, PREGUNTAS = RAIZ / "web", RAIZ / "sonidos", RAIZ / "preguntas"
ARCHIVO_CLAVE = RAIZ / "datos" / "clave.txt"
CLAVE = ""
ESPECTADOR = "espectador"
MAX_ESPECTADORES = 80
PAGINAS = {"/": "tablero.html", "/control": "control.html", "/preguntas": "preguntas.html"}
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("text/javascript", ".js")

candado = threading.RLock()
clientes = {}  # cola -> id del celular, None si es el tablero, o ESPECTADOR
enlace_publico = None  # https://… mientras Tailscale comparte el juego
mando = Mando()
juego = None
PUERTO = 0


def leer_clave():
    """La clave se conserva entre partidas para que tus enlaces sigan sirviendo."""
    if ARCHIVO_CLAVE.is_file():
        clave = ARCHIVO_CLAVE.read_text(encoding="utf-8").strip()
        if re.fullmatch(r"[\w-]{12,}", clave, re.ASCII):
            return clave
    clave = secrets.token_urlsafe(12)
    ARCHIVO_CLAVE.parent.mkdir(exist_ok=True)
    ARCHIVO_CLAVE.write_text(clave + "\n", encoding="utf-8")
    return clave


def direcciones():
    """IPs de esta computadora en la red local; primero la que sale a internet."""
    ips = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))  # no envía nada, solo consulta la ruta
            ips.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        ips += [i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
    except OSError:
        pass
    return [ip for ip in dict.fromkeys(ips) if not ip.startswith("127.")]


def estado():
    e = juego.publico()
    e["celular"] = mando.activo
    e["compartido"] = enlace_publico is not None
    return json.dumps(e, ensure_ascii=False)


def difundir():
    with candado:
        texto = estado()
        espectador = json.dumps(juego.para_espectador(), ensure_ascii=False)
        for cola, celular in list(clientes.items()):
            if celular == ESPECTADOR:
                cola.put(espectador)
            else:
                cola.put(texto if celular in (None, mando.id) else json.dumps({"sin_control": True}))


def publicar(enlace):
    """Lo llama compartir.py cuando el enlace de Tailscale empieza o deja de funcionar."""
    global enlace_publico
    with candado:
        enlace_publico = enlace
        difundir()
    if enlace:
        print("\n  ¡Compartido! Funciona desde cualquier lado mientras esta ventana siga abierta.")
        print("  Para que otros vean el tablero:  %s" % enlace)
        print("  Solo para ti (controla todo):    %s/#%s" % (enlace, CLAVE))
        print("  Si es la primera vez, el enlace puede tardar unos 10 minutos en abrir.\n", flush=True)


def vigilar():
    """Devuelve el control al teclado cuando el celular deja de dar señales."""
    while True:
        time.sleep(1)
        with candado:
            if mando.revisar():
                difundir()


class Peticion(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30
    remoto = False

    def log_message(self, *a):
        pass

    # ---------- permisos ----------
    def _es_local(self):
        """El tablero corre en esta misma computadora; ahí no hace falta la clave."""
        if self.remoto:
            return False
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        return self.client_address[0] == "127.0.0.1" and host in ("localhost", "127.0.0.1")

    def _autorizado(self, consulta):
        clave = self.headers.get("X-Clave") or consulta.get("k", [""])[0]
        return self._es_local() or hmac.compare_digest(clave.encode(), CLAVE.encode())

    # ---------- respuestas ----------
    def _enviar(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
        if not isinstance(cuerpo, bytes):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _archivo(self, ruta):
        tipo = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
        if tipo.startswith("text/"):
            tipo += "; charset=utf-8"
        self._enviar(200, ruta.read_bytes(), tipo)

    def do_GET(self):
        url = urlparse(self.path)
        ruta, consulta = url.path, parse_qs(url.query)
        if ruta in PAGINAS:
            return self._archivo(WEB / PAGINAS[ruta])
        m = re.fullmatch(r"/web/([\w-]+\.(?:css|js|woff2|svg))", ruta)
        if m and (WEB / m.group(1)).is_file():
            return self._archivo(WEB / m.group(1))
        m = re.fullmatch(r"/sonidos/([\w-]+)", ruta)
        if m:  # los audios de sonidos/mios tienen prioridad
            for carpeta in (SONIDOS / "mios", SONIDOS):
                for ext in (".mp3", ".wav", ".ogg", ".m4a"):
                    if (carpeta / (m.group(1) + ext)).is_file():
                        return self._archivo(carpeta / (m.group(1) + ext))
            return self._enviar(404, {"error": "No existe"})
        if ruta == "/api/eventos":
            celular = consulta.get("control", [None])[0]
            if self._autorizado(consulta):
                return self._eventos(celular)
            if celular is None:
                return self._eventos(ESPECTADOR)
        if ruta.startswith("/api/"):
            if not self._autorizado(consulta):
                return self._enviar(403, {"error": "Escanea de nuevo el código QR del tablero"})
            if ruta == "/api/enlaces":
                bases = ["http://%s:%d" % (ip, PUERTO) for ip in direcciones()]
                if enlace_publico:
                    bases.insert(0, enlace_publico)
                return self._enviar(200, {
                    "control": ["%s/control#%s" % (b, CLAVE) for b in bases],
                    "ver": enlace_publico,
                    "anfitrion": enlace_publico and "%s/#%s" % (enlace_publico, CLAVE),
                })
            if ruta == "/api/preguntas":
                with candado:
                    archivos = [{"id": c["id"], "nombre": c["nombre"],
                                 "texto": (PREGUNTAS / c["archivo"]).read_text(encoding="utf-8-sig")}
                                for c in juego.categorias.values()]
                return self._enviar(200, archivos)
        self._enviar(404, {"error": "No existe"})

    def _eventos(self, celular):
        if celular == ESPECTADOR and list(clientes.values()).count(ESPECTADOR) >= MAX_ESPECTADORES:
            return self._enviar(503, {"error": "Hay demasiadas personas viendo el tablero"})
        cola = queue.Queue()
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        with candado:
            clientes[cola] = celular
            difundir()
        try:
            while True:
                try:
                    texto = "data: %s\n\n" % cola.get(timeout=5)
                except queue.Empty:
                    texto = ": sigo aquí\n\n"
                self.wfile.write(texto.encode())
                self.wfile.flush()
        except OSError:
            pass
        finally:
            with candado:
                clientes.pop(cola, None)
                difundir()

    def do_POST(self):
        largo = self.headers.get("Content-Length") or ""
        if not largo.isdigit() or int(largo) > 500_000:
            self.close_connection = True
            return self._enviar(413, {"error": "Demasiado grande"})
        cuerpo = self.rfile.read(int(largo))
        # Exigir JSON impide que otra página web mande acciones a este servidor.
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self._enviar(415, {"error": "Se esperaba JSON"})
        url = urlparse(self.path)
        if not self._autorizado(parse_qs(url.query)):
            return self._enviar(403, {"error": "Escanea de nuevo el código QR del tablero"})
        try:
            datos = json.loads(cuerpo)
            if not isinstance(datos, dict):
                raise ValueError("Se esperaba un objeto")
            with candado:
                celular = self.headers.get("X-Control")
                if url.path == "/api/tomar":
                    if not mando.tomar(celular, nuevo=bool(datos.get("nuevo"))):
                        return self._enviar(409, {"error": "Ya hay otro celular controlando el tablero"})
                elif url.path == "/api/latido":
                    antes = mando.activo
                    if not mando.tomar(celular):
                        return self._enviar(409, {"error": "Este celular ya no tiene el control"})
                    if antes:
                        return self._enviar(200, {"ok": True})
                elif url.path == "/api/soltar":
                    mando.soltar()
                elif url.path == "/api/accion":
                    if celular:
                        if not mando.tomar(celular):
                            return self._enviar(409, {"error": "Este celular ya no tiene el control"})
                    elif mando.activo:
                        return self._enviar(409, {"error": "El celular tiene el control. Tecla C para usar el teclado"})
                    juego.accion(datos.get("tipo"), datos)
                elif url.path == "/api/preguntas":
                    self._guardar(str(datos.get("texto", "")))
                else:
                    return self._enviar(404, {"error": "No existe"})
                difundir()
            self._enviar(200, {"ok": True})
        except ValueError as e:
            self._enviar(400, {"error": str(e)})

    @staticmethod
    def _guardar(texto):
        cat = leer_categoria(texto)
        previa = juego.categorias.get(cat["id"])
        nombre = previa["archivo"] if previa else cat["id"] + ".txt"
        (PREGUNTAS / nombre).write_text(texto.strip() + "\n", encoding="utf-8")
        juego.categorias, _ = cargar_categorias(PREGUNTAS)


class PeticionRemota(Peticion):
    """Lo que llega por Tailscale. Tiene su propio puerto porque también parece venir
    de esta computadora y no debe recibir los permisos del tablero local."""

    remoto = True


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    # En Windows, reutilizar la dirección dejaría abrir dos tableros en el mismo puerto.
    allow_reuse_address = sys.platform != "win32"


def main():
    global juego, PUERTO, CLAVE
    ap = argparse.ArgumentParser(description="Tablero 100 Mexicanos Dijeron")
    ap.add_argument("--puerto", type=int, default=8100)
    ap.add_argument("--sin-navegador", action="store_true")
    ap.add_argument("--compartir", action="store_true", help="abre un enlace público con Tailscale")
    op = ap.parse_args()
    CLAVE = leer_clave()
    categorias, errores = cargar_categorias(PREGUNTAS)
    for e in errores:
        print("  Aviso, categoría omitida ->", e)
    juego = Juego(categorias)
    threading.Thread(target=vigilar, daemon=True).start()
    servidor = None
    for PUERTO in range(op.puerto, op.puerto + 10):
        try:
            servidor = Servidor(("0.0.0.0", PUERTO), Peticion)
            break
        except OSError:
            continue
    if servidor is None:
        sys.exit("No encontré un puerto libre. Cierra otros tableros e intenta de nuevo.")
    print("\n  Tablero listo:  http://localhost:%d" % PUERTO)
    print("  Celular: escanea el QR del menú (misma red Wi-Fi).")
    print("  Para cerrar: Ctrl+C o cierra esta ventana.\n", flush=True)
    if op.compartir:
        remoto = Servidor(("127.0.0.1", 0), PeticionRemota)
        threading.Thread(target=remoto.serve_forever, daemon=True).start()
        threading.Thread(target=compartir.compartir, args=(remoto.server_address[1], publicar), daemon=True).start()
    if not op.sin_navegador:
        threading.Timer(0.6, webbrowser.open, ["http://localhost:%d" % PUERTO]).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        compartir.detener()


if __name__ == "__main__":
    main()
