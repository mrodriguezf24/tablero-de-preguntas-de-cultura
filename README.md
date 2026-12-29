# 100 Mexicanos Dijeron

Tablero para jugar en la tele o el proyector, con control desde el celular.

## Cómo abrirlo

- **Windows:** doble clic en `iniciar.bat`.
- **Mac o Linux:** `./iniciar.sh`

Solo necesita Python 3.8 o más nuevo. No hay que instalar nada más y funciona sin internet.

Para usar el celular, conéctalo a la misma red Wi-Fi y escanea el QR del menú. Si Windows pregunta por el firewall, permite el acceso en redes privadas.

## Cómo se juega

1. Elige una categoría, o **Todos los temas** para revolver preguntas de todas.
2. Muestra la pregunta. Marca qué equipo contestó primero.
3. Destapa las respuestas correctas y marca las taches.
4. Con tres taches, el otro equipo puede robar los puntos con una respuesta.
5. La penúltima ronda vale doble y la última triple. Se puede cambiar desde el celular.

**Deshacer** corrige cualquier toque equivocado.

Teclado en el tablero: `1` a `8` destapa, `X` tache, `P` pregunta, `N` siguiente, `Z` deshacer, `←` y `→` eligen equipo.

## Agregar preguntas

Usa **Editar preguntas** en el menú, o edita los archivos de `preguntas/`. Cada archivo es una categoría:

```
# Nombre de la categoría

Menciona algo que...
- Primera respuesta = 40
- Segunda respuesta = 25
```

Si el nombre lleva `+18`, la categoría no sale en **Todos los temas**: solo se juega si la eliges.

Los puntos de las preguntas incluidas son inventados, no vienen de una encuesta real.

## Sonidos

La música y los efectos son originales y se generan con `herramientas/generar_sonidos.py`. Para usar los tuyos, sigue `sonidos/mios/LEEME.txt`.

## Archivos

- `juego.py`: reglas. `servidor.py`: servidor local. `web/`: pantallas.
- Pruebas: `python -m unittest discover pruebas`

## Créditos

Ideas de [arojasmx/100-Mexicanos-Dijeron](https://github.com/arojasmx/100-Mexicanos-Dijeron) y [neowelder/cien_alumnos_dijeron](https://github.com/neowelder/cien_alumnos_dijeron), sin copiar su código ni sus audios. Tipografías Bowlby One y Figtree (licencias en `licencias/`). QR: qrcode-generator de Kazuhiko Arase (MIT).
