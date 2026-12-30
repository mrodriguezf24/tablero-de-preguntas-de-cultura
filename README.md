# 100 Mexicanos Dijeron

Tablero para jugar en la tele o el proyector, con control desde el celular.

## Cómo abrirlo

- **Windows:** doble clic en `iniciar.bat`.
- **Mac o Linux:** `./iniciar.sh`

Solo necesita Python 3.8 o más nuevo. No hay que instalar nada más y funciona sin internet.

Para usar el celular, conéctalo a la misma red Wi-Fi y escanea el QR del menú. Si Windows pregunta por el firewall, permite el acceso en redes privadas.

## Compartirlo desde cualquier lado

Doble clic en `arranca servidor/Arranca servidor.bat`. Abre el juego y, con [Tailscale](https://tailscale.com/download), también un enlace que funciona en internet. Tu computadora es el servidor: el enlace sirve mientras esté prendida y esa ventana siga abierta.

La primera vez: instala Tailscale, inicia sesión y abre el archivo. Si Tailscale pide activar Funnel, abre el enlace que muestra la ventana y acepta.

En el menú, **Compartir** copia dos enlaces:

- **Para ver:** cualquiera ve el tablero, sin controlar nada ni ver respuestas tapadas.
- **De control:** es solo tuyo. Quien lo tenga controla el juego y edita las preguntas. El QR del menú también da el control.

Cada sesión tiene sus propios enlaces y no cambian entre partidas. Si el de control se te escapa, borra `datos/clave.txt` y vuelve a abrir el servidor: se crea otro y el anterior deja de servir.

## Cómo se juega

1. Elige una categoría, o **Todos los temas** para revolver preguntas de todas.
2. Muestra la pregunta y juega el **duelo**: destapa lo que diga el primer equipo o marca "No está". Si no fue la más popular, le toca al otro equipo. **Saltar duelo** (tecla `D`) lo omite.
3. Elige qué equipo inicia la ronda. Mientras no haya equipo, las respuestas y las taches están bloqueadas. Lo destapado en el duelo ya suma a los puntos en juego.
4. Destapa las respuestas correctas y marca las taches.
5. Con tres taches, el otro equipo puede robar los puntos con una respuesta.
6. **Siguiente** se desbloquea al terminar la ronda: con todas las respuestas destapadas o después del robo. Para saltarte una pregunta, usa "Dar los puntos en juego a" en "Más opciones" del celular.
7. La penúltima ronda vale doble y la última triple. Se puede cambiar desde el celular.

Para cambiar un nombre, toca el equipo en el menú del celular. **Aplausos** (tecla `A`) los pone cuando quieras.

**Volver al inicio** (tecla `Esc`) deja la partida a medias, por ejemplo si solo estás probando. Antes pregunta si estás seguro.

**Deshacer** corrige cualquier toque equivocado.

## Sesiones

Al abrir el tablero eliges una de cuatro sesiones (teclas `1` a `4`). Cada una lleva su propia partida, equipos y celular.

- Una sesión con un tablero abierto sale como **Ocupada**: nadie más puede entrar, solo verla.
- Se libera con **Cambiar sesión** en el menú (tecla `S`), o unos segundos después de cerrar la pestaña. La partida se queda donde iba.
- **Cerrar** (o **Cerrar todas las sesiones**) libera una sesión olvidada en otro aparato y borra su partida. Solo aparece en esta computadora o con el enlace de control, y pregunta antes.
- Al cerrar y volver a abrir el servidor, todas empiezan libres. Las páginas que quedaron abiertas regresan a la lista de sesiones.
- El QR es de la sesión que está en pantalla. Para pasar el celular a otra, escanea el QR de esa otra.

## Quién tiene el control

- **Con celular:** solo uno a la vez. Todo se maneja desde ahí y el tablero solo se ve.
- **Sin celular:** todo se maneja con el teclado o el ratón. La tecla `H` muestra las teclas y el QR.
- **Si el celular se desconecta**, el teclado vuelve a funcionar en unos segundos y la partida sigue igual. Al regresar, el celular recupera el control, salvo que otro lo haya tomado.
- **Tecla `C`:** le quita el control al celular.

## Agregar preguntas

Usa **Preguntas** en el menú, o edita los archivos de `preguntas/`. Cada archivo es una categoría:

```
# Nombre de la categoría

Menciona algo que...
- Primera respuesta = 40
- Segunda respuesta = 25
```

Si el nombre lleva `+18`, la categoría no sale en **Todos los temas**: solo se juega si la eliges, o con la mezcla **Todo, con +18**.

Los puntos de las preguntas incluidas son inventados, no vienen de una encuesta real.

## Sonidos

La música y los efectos son originales y se generan con `herramientas/generar_sonidos.py`, menos los aplausos, que son una grabación real de uso libre (`licencias/aplausos.txt`). Para usar los tuyos, sigue `sonidos/mios/LEEME.txt`.

La música de fondo suena normal en el menú y bajita durante el juego, y se calla mientras suene otra cosa. La tecla `M`, el botón ♪ del tablero o **Quitar música** en el celular apagan toda la música; la campana, los aplausos y las taches siguen.

## Archivos

- `juego.py`: reglas. `sala.py`: sesiones. `mando.py`: turnos de control. `servidor.py`: servidor local. `compartir.py`: enlace con Tailscale. `web/`: pantallas.
- Pruebas: `python -m unittest discover pruebas`

## Créditos

Ideas de [arojasmx/100-Mexicanos-Dijeron](https://github.com/arojasmx/100-Mexicanos-Dijeron) y [neowelder/cien_alumnos_dijeron](https://github.com/neowelder/cien_alumnos_dijeron), sin copiar su código ni sus audios. Tipografías Bowlby One y Figtree (licencias en `licencias/`). QR: qrcode-generator de Kazuhiko Arase (MIT).
