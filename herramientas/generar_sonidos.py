"""Genera los sonidos y la música originales del tablero.
Uso: python herramientas/generar_sonidos.py   (requiere numpy y ffmpeg)"""
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 32000
SALIDA = Path(__file__).resolve().parent.parent / "sonidos"
azar = np.random.default_rng(100)
NOTAS = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(nota):
    return 440 * 2 ** ((NOTAS[nota[:-1]] + 12 * (int(nota[-1]) + 1) - 69) / 12)


def t(dur):
    return np.arange(int(SR * dur)) / SR


def env(n, ataque=0.01, caida=0.08):
    x = np.arange(n) / SR
    return np.minimum(1, x / ataque) * np.minimum(1, (n / SR - x) / caida)


def metal(f, dur, vol=1.0):
    """Trompeta: armónicos que se abren con el ataque y un poco de vibrato."""
    x = t(dur)
    fase = 2 * np.pi * f * x + 0.045 * f / 100 * np.sin(2 * np.pi * 5.8 * x) * np.minimum(1, x * 4)
    brillo = 0.45 + 0.55 * np.exp(-x * 5)
    s = sum(np.sin(k * fase) * brillo ** (k * 0.55) / k ** 0.75 for k in range(1, 11) if k * f < SR / 2.2)
    return vol * s * env(len(x), 0.018, min(0.09, dur / 3)) / 3


def acordeon(f, dur, vol=1.0):
    x = t(dur)
    s = sum(np.sin(2 * np.pi * f * d * k * x) / k for d in (0.996, 1.004) for k in (1, 2, 3, 5, 7))
    return vol * s * env(len(x), 0.015, 0.05) / 4


def campana(f, dur, vol=1.0):
    x = t(dur)
    return vol * sum(a * np.sin(2 * np.pi * f * k * x) * np.exp(-x * c)
                     for k, a, c in ((1, 1, 4), (2.0, 0.6, 5), (2.76, 0.4, 8), (5.4, 0.2, 13)))


def bajo(f, dur, vol=1.0):
    x = t(dur)
    return vol * (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(4 * np.pi * f * x)) * np.exp(-x * 3) * env(len(x), 0.006, 0.04)


def ruido(dur, caida, vol=1.0, agudo=True):
    r = azar.normal(size=int(SR * dur))
    if agudo:
        r = np.diff(r, prepend=0)
    return vol * r * np.exp(-t(dur)[: len(r)] * caida) * 0.4


def bombo(vol=1.0):
    x = t(0.25)
    return vol * np.sin(2 * np.pi * (48 * x + 5 * (1 - np.exp(-x * 30)))) * np.exp(-x * 14)


def guiro(dur, vol=1.0):
    x = t(dur)
    return ruido(dur, 0, vol) * (np.sin(2 * np.pi * 42 * x) > 0) * env(len(x), 0.01, 0.03)


def poner(pista, inicio, s, vuelta=False):
    i = int(inicio * SR)
    if vuelta:
        np.add.at(pista, (i + np.arange(len(s))) % len(pista), s)
    else:
        n = min(len(s), len(pista) - i)
        pista[i:i + n] += s[:n]


def sala(s, vol=0.25):
    out = s.copy()
    for ms, g in ((31, 0.6), (53, 0.45), (89, 0.3), (137, 0.2)):
        d = int(SR * ms / 1000)
        out[d:] += vol * g * s[:-d]
    return out


def guardar(nombre, s, mp3=True, nivel=0.85):
    s = np.tanh(s / np.max(np.abs(s)) * 1.25)
    s = (s / np.max(np.abs(s)) * nivel * 32767).astype("<i2")
    ruta = SALIDA / (nombre + ".wav")
    with wave.open(str(ruta), "wb") as w:
        w.setparams((1, 2, SR, 0, "NONE", ""))
        w.writeframes(s.tobytes())
    if mp3:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ruta), "-b:a", "128k",
                        str(ruta.with_suffix(".mp3"))], check=True)
        ruta.unlink()


def melodia(notas, paso, total, voces=("",), vol=1.0):
    """notas: [(tiempo, duración, nota, ...voces)] medido en pasos."""
    p = np.zeros(int(SR * total))
    for ini, dur, *ns in notas:
        for n in ns:
            poner(p, ini * paso, metal(hz(n), dur * paso, vol))
    return p


def entrada():
    paso, total = 60 / 132 / 2, 7.2
    p = melodia([(0, 1, "G4", "E4"), (1, 1, "G4", "E4"), (2, 1, "C5", "G4"), (3, 2, "E5", "C5"), (5, 1, "C5", "G4"),
                 (6, 1, "D5", "B4"), (7, 1, "E5", "C5"), (8, 2, "F5", "D5"), (10, 1, "D5", "B4"), (11, 3, "G5", "B4"),
                 (15, 1, "G4", "E4"), (16, 1, "C5", "G4"), (17, 1, "E5", "C5"), (18, 2, "A5", "F5"), (20, 1, "G5", "E5"),
                 (21, 1, "F5", "D5"), (22, 1, "D5", "B4"), (23, 1, "B4", "G4"), (24, 6, "C5", "E5", "G5", "C6")], paso, total)
    for i, n in enumerate(["C2", "G2", "C2", "G2", "F2", "D2", "G2", "G2", "C2", "F2", "G2", "G2", "C2"]):
        poner(p, i * 2 * paso, bajo(hz(n) * 2, 2 * paso, 0.8))
        poner(p, i * 2 * paso, bombo(0.9))
        poner(p, (i * 2 + 1) * paso, ruido(0.12, 32, 0.55))
    poner(p, 24 * paso, ruido(1.8, 2.6, 0.7))
    guardar("entrada", sala(p))


def menu():
    """Cumbia en La menor, 8 compases que se repiten sin corte."""
    neg = 60 / 96
    p = np.zeros(int(SR * neg * 32))
    acordes = [("A", ["A3", "C4", "E4"], "E"), ("A", ["A3", "C4", "E4"], "E"), ("D", ["A3", "D4", "F4"], "A"), ("E", ["G#3", "B3", "E4"], "B"),
               ("A", ["A3", "C4", "E4"], "E"), ("F", ["A3", "C4", "F4"], "C"), ("E", ["G#3", "B3", "E4"], "B"), ("A", ["A3", "C4", "E4"], "E")]
    mel = ["E5:0:.5 A5:.5:.5 G5:1:.5 E5:1.5:1", "C5:0:.5 D5:.5:.5 E5:1:1.5", "F5:0:.5 A5:.5:.5 F5:1:.5 D5:1.5:1", "E5:0:.5 G#5:.5:.5 B5:1:1.5",
           "A5:0:.5 E5:.5:.5 C5:1:.5 E5:1.5:1", "F5:0:.5 E5:.5:.5 C5:1:1.5", "D5:0:.5 C5:.5:.5 B4:1:.5 G#4:1.5:1", "A4:0:1 E5:2.5:.5 D5:3:.5"]
    for c, (raiz, triada, quinta) in enumerate(acordes):
        b = c * 4 * neg
        for tiempo, n in ((0, raiz), (2, raiz), (1, None), (1.5, quinta), (3, None), (3.5, quinta)):
            if n:
                poner(p, b + tiempo * neg, bajo(hz(n + "2"), 0.9 * neg, 0.75), True)
        for tiempo in (0.5, 1.5, 2.5, 3.5):
            for n in triada:
                poner(p, b + tiempo * neg, acordeon(hz(n), 0.22 * neg, 0.13), True)
        for tiempo in range(4):
            poner(p, b + tiempo * neg, guiro(0.42 * neg, 0.16), True)
            poner(p, b + (tiempo + 0.5) * neg, guiro(0.16 * neg, 0.12), True)
            poner(p, b + (tiempo + 0.75) * neg, guiro(0.16 * neg, 0.12), True)
            poner(p, b + tiempo * neg, bombo(0.45), True)
        for x in mel[c].split():
            n, ini, dur = x.split(":")
            poner(p, b + float(ini) * neg, acordeon(hz(n), float(dur) * neg * 0.92, 0.3), True)
    guardar("menu", p, mp3=False, nivel=0.6)


def efectos():
    p = np.zeros(int(SR * 1.5))
    poner(p, 0, campana(hz("E6"), 1.4)); poner(p, 0.09, campana(hz("B6"), 1.4, 0.9)); poner(p, 0, ruido(0.03, 90, 0.4))
    guardar("correcto", sala(p))

    def chicharra(dur):
        x = t(dur)
        s = sum(np.sign(np.sin(2 * np.pi * f * x)) for f in (98, 104.5, 147)) + 0.5 * np.sign(np.sin(2 * np.pi * 196 * x))
        s = np.convolve(s, np.ones(5) / 5, "same") * env(len(x), 0.005, 0.05)
        return np.concatenate([s, np.zeros(int(SR * 0.15))])
    guardar("tache", sala(chicharra(0.85)), nivel=0.7)

    p = np.zeros(int(SR * 0.9))
    x = t(0.45)
    r = np.convolve(azar.normal(size=len(x)), np.ones(6) / 6, "same") * np.sin(np.pi * x / 0.45) ** 2
    poner(p, 0, r * 1.2); poner(p, 0.32, campana(hz("A5"), 0.55, 0.7))
    guardar("pregunta", sala(p), nivel=0.6)

    p = np.zeros(int(SR * 0.7))
    poner(p, 0, campana(hz("G5"), 0.65)); guardar("revelar", p, nivel=0.5)
    p = np.zeros(int(SR * 0.12))
    poner(p, 0, campana(hz("D6"), 0.1, 0.8)); guardar("clic", p, nivel=0.3)

    # Tensión para el robo de puntos
    p = np.zeros(int(SR * 4.2))
    for i in range(12):
        poner(p, i * 0.33, bajo(hz("E3") * (1.06 if i % 2 else 1), 0.3, 0.9)); poner(p, i * 0.33, bombo(0.8))
        poner(p, i * 0.33 + 0.165, ruido(0.05, 70, 0.4))
    guardar("robo", sala(p), nivel=0.7)

    q = 0.115
    p = melodia([(0, 1, "C5", "G4"), (1, 1, "E5", "C5"), (2, 1, "G5", "E5"), (3, 2, "A5", "F5"), (5, 1, "G5", "E5"), (6, 7, "C6", "G5", "E5")], q, 2.6)
    poner(p, 0, bombo()); poner(p, 6 * q, bombo()); poner(p, 6 * q, ruido(1.2, 4, 0.6))
    guardar("ronda", sala(p))


def aplauso(dur):
    p = np.zeros(int(SR * dur))
    for _ in range(int(dur * 230)):
        x = ruido(0.03, 130, azar.uniform(0.15, 0.7))
        poner(p, azar.uniform(0, dur - 0.05), np.convolve(x, np.ones(3) / 3, "same"))
    return sala(p, 0.6) * env(len(p), 0.25, dur * 0.45)


def gana():
    q, total = 60 / 144 / 2, 8.0
    base = [(0, 1, "C5", "E5"), (1, 1, "C5", "E5"), (2, 1, "C5", "E5"), (3, 3, "G5", "E5"), (6, 1, "F5", "D5"), (7, 1, "G5", "E5"),
            (8, 3, "A5", "F5"), (11, 1, "G5", "E5"), (12, 1, "F5", "D5"), (13, 1, "E5", "C5"), (14, 2, "D5", "B4"),
            (16, 1, "G5", "E5"), (17, 1, "A5", "F5"), (18, 1, "B5", "G5"), (19, 9, "C6", "G5", "E5", "C5")]
    p = melodia(base, q, total)
    for i, n in enumerate(["C3", "G2", "C3", "G2", "F2", "C3", "G2", "G2", "G2", "C3"]):
        poner(p, i * 2 * q, bajo(hz(n), 2 * q, 0.8)); poner(p, i * 2 * q, bombo(0.9)); poner(p, (i * 2 + 1) * q, ruido(0.1, 35, 0.5))
    poner(p, 19 * q, ruido(2.0, 2.5, 0.8))
    poner(p, 2.8, aplauso(5.2) * 1.3)
    guardar("gana", sala(p))
    guardar("aplauso", aplauso(4.5), nivel=0.7)


if __name__ == "__main__":
    SALIDA.mkdir(exist_ok=True)
    entrada(); menu(); efectos(); gana()
    print("Listo:", ", ".join(sorted(x.name for x in SALIDA.iterdir() if x.is_file())))
