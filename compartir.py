"""Publica el juego en internet con Tailscale Funnel mientras el servidor esté abierto."""
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

PUERTOS = (443, 8443, 10000)  # los únicos que permite Funnel
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
proceso = None


def buscar_programa():
    rutas = [shutil.which("tailscale")]
    for variable in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        if os.environ.get(variable):
            rutas.append(str(Path(os.environ[variable]) / "Tailscale" / "tailscale.exe"))
    rutas.append("/Applications/Tailscale.app/Contents/MacOS/Tailscale")
    return next((r for r in rutas if r and Path(r).is_file()), None)


def consultar(programa, *args):
    """Ejecuta una consulta y devuelve su JSON, o None si Tailscale no contesta."""
    try:
        r = subprocess.run([programa, *args], capture_output=True, timeout=15, creationflags=SIN_VENTANA)
        return json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def secciones(config):
    """La configuración permanente y la de cada `tailscale funnel` abierto en primer plano."""
    config = config or {}
    return [config] + list((config.get("Foreground") or {}).values())


def puerto_libre(config):
    """No pisa otros servicios que ya estén publicados con Tailscale en esta computadora."""
    usados = {int(p) for s in secciones(config) for p in (s.get("TCP") or {})}
    return next((p for p in PUERTOS if p not in usados), None)


def esta_publicado(config, host, puerto):
    return any((s.get("AllowFunnel") or {}).get("%s:%d" % (host, puerto)) for s in secciones(config))


def aviso(*lineas):
    print("\n  " + "\n  ".join(lineas) + "\n  Mientras tanto, el juego funciona en tu red Wi-Fi.\n", flush=True)


def _mostrar(salida):
    """Deja ver los mensajes útiles de Tailscale, como el enlace para activar Funnel."""
    for linea in salida:
        linea = linea.strip()
        if linea and not linea.startswith(("Available", "|--", "Press", "https://")) or "login.tailscale.com" in linea:
            print("  Tailscale: " + linea, flush=True)


def compartir(puerto_local, publicar):
    global proceso
    programa = buscar_programa()
    if not programa:
        return aviso("Para compartir el juego falta instalar Tailscale:", "https://tailscale.com/download",
                     "Instálalo, inicia sesión y vuelve a abrir este archivo.")
    datos = consultar(programa, "status", "--json")
    if not datos or datos.get("BackendState") != "Running":
        return aviso("Tailscale está instalado, pero no está conectado.", "Ábrelo, inicia sesión y vuelve a abrir este archivo.")
    host = ((datos.get("Self") or {}).get("DNSName") or "").rstrip(".")
    if not host:
        return aviso("Tu Tailscale no tiene nombre de red. Activa MagicDNS aquí:", "https://login.tailscale.com/admin/dns")
    puerto = puerto_libre(consultar(programa, "funnel", "status", "--json"))
    if puerto is None:
        return aviso("Los tres puertos públicos de Tailscale ya están ocupados.", "Míralos con: tailscale funnel status")
    print("  Abriendo el enlace para compartir...", flush=True)
    # En primer plano: al cerrarse el juego, el enlace deja de existir.
    proceso = subprocess.Popen(
        [programa, "funnel", "--https=%d" % puerto, "http://127.0.0.1:%d" % puerto_local],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        encoding="utf-8", errors="replace", creationflags=SIN_VENTANA)
    lector = threading.Thread(target=_mostrar, args=(proceso.stdout,), daemon=True)
    lector.start()
    enlace = "https://" + host + ("" if puerto == 443 else ":%d" % puerto)
    while proceso.poll() is None:
        if esta_publicado(consultar(programa, "funnel", "status", "--json"), host, puerto):
            publicar(enlace)
            proceso.wait()
            publicar(None)
            break
        time.sleep(2)
    lector.join(2)
    aviso("Tailscale dejó de compartir el juego. Para volver a intentarlo, cierra y abre este archivo.")


def detener():
    if proceso and proceso.poll() is None:
        proceso.terminate()
