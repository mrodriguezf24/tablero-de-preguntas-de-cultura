let estado = null;
let masAbierto = false;
let rondas = 5;

function boton(texto, clase, alTocar) {
  const b = crear("button", clase, texto);
  b.onclick = async () => {
    if (navigator.vibrate) navigator.vibrate(18);
    b.disabled = true; // evita el doble toque
    await alTocar();
    setTimeout(() => (b.disabled = b.dataset.fijo === "1"), 350);
  };
  return b;
}
const manda = (texto, clase, tipo, datos) => boton(texto, clase, () => accion(tipo, datos));
const fila = (...n) => { const d = crear("div", "fila"); d.append(...n); return d; };

function nombres(e) {
  return fila(...e.equipos.map((q, i) => {
    const l = crear("label", "", `Equipo ${i + 1}`), c = crear("input");
    c.value = q.nombre; c.maxLength = 18; c.autocomplete = "off"; c.enterKeyHint = "done";
    c.onfocus = () => c.select();
    c.onkeydown = (ev) => ev.key === "Enter" && c.blur();
    c.onchange = () => accion("nombre", { equipo: i, nombre: c.value });
    l.append(c);
    return l;
  }));
}

function escenaMenu(e) {
  return [crear("h1", "", "Control del tablero"), manda("Iniciar partida", "principal", "elegir"), crear("h2", "", "Nombres de los equipos"), nombres(e),
    fila(manda(e.musica ? "Quitar música" : "Poner música", "", "musica"), manda("Tocar entrada", "", "sonido", { tipo: "entrada" }))];
}

function escenaCategorias(e) {
  const lista = crear("div", "categorias");
  for (const c of opcionesDeCategoria(e.categorias)) {
    const b = boton("", c.id === "todos" ? "principal" : c.id === "todos-18" ? "adultos" : "", () => accion("iniciar", { categoria: c.id, rondas }));
    b.append(crear("b", "", c.nombre), crear("span", "", `${c.total}`));
    lista.append(b);
  }
  const l = crear("label", "", "Número de rondas"), s = crear("select");
  for (const n of [3, 5, 7, 10]) s.append(new Option(`${n} rondas`, n, false, n === rondas));
  s.onchange = () => (rondas = Number(s.value));
  l.append(s);
  return [crear("h1", "", "Elige una categoría"), l, lista, manda("Volver", "", "menu")];
}

function escenaJuego(e) {
  const p = e.pregunta, fin = p.ganador !== null, sinEquipo = p.turno === null && !fin;
  const equipos = fila(...e.equipos.map((q, i) => {
    const b = manda("", "equipo" + (p.turno === i && !fin ? " turno" : sinEquipo ? " elegir" : ""), "turno", { equipo: i });
    b.append(crear("span", "", q.nombre), crear("b", "", q.puntos));
    if (fin) { b.disabled = true; b.dataset.fijo = "1"; b.style.opacity = 1; }
    return b;
  }));
  const info = crear("div", "info");
  info.append(crear("span", "", `Ronda ${e.ronda} de ${e.rondas}`), crear("b", "", `En juego: ${p.pozo}${p.mult > 1 ? ` ×${p.mult}` : ""}`));
  const nombre = (i) => e.equipos[i].nombre;
  const mensaje = crear("div", "mensaje", fin ? `${p.pozo * p.mult} puntos para ${nombre(p.ganador)}. Puedes destapar lo que faltó.`
    : p.robo ? `${nombre(p.turno)} intenta robar: destapa su respuesta o marca tache.`
    : sinEquipo ? "Primero selecciona el equipo que va a jugar." : `Juega ${nombre(p.turno)}. Taches: ${p.taches} de 3.`);
  const respuestas = p.respuestas.map((r, i) => {
    const b = manda("", "respuesta" + (r.abierta ? " abierta" : sinEquipo ? " bloqueada" : ""), "abrir", { i });
    b.append(crear("i", "", r.abierta ? "✓" : i + 1), crear("span", "", r.texto), crear("em", "", r.puntos));
    if (r.abierta) { b.disabled = true; b.dataset.fijo = "1"; }
    return b;
  });

  const mas = crear("details");
  mas.open = masAbierto;
  mas.ontoggle = () => (masAbierto = mas.open);
  mas.append(crear("summary", "", "Más opciones"));
  if (!fin) {
    mas.append(crear("h2", "", "Valor de la ronda"), fila(...[1, 2, 3].map((m) => manda(`×${m}`, p.mult === m ? "activo" : "", "mult", { mult: m }))),
      crear("h2", "", "Dar los puntos en juego a"), fila(...e.equipos.map((q, i) => manda(q.nombre, "", "asignar", { equipo: i }))));
  }
  mas.append(crear("h2", "", "Corregir marcador"), ...e.equipos.map((q, i) => fila(crear("b", "", q.nombre), manda("−5", "", "ajustar", { equipo: i, delta: -5 }), manda("+5", "", "ajustar", { equipo: i, delta: 5 }))),
    crear("h2", "", "Sonidos"), fila(...[["Entrada", "entrada"], ["Aplausos", "aplauso"], ["Silencio", "silencio"]].map(([t, tipo]) => manda(t, "", "sonido", { tipo }))),
    crear("h2", "", "Equipos"), nombres(e),
    crear("h2", "", "Partida"), fila(manda("Terminar", "", "terminar"), manda("Ir al menú", "", "menu")));

  const barra = crear("div", "barra"), dentro = crear("div");
  const deshacer = manda("Deshacer", "", "deshacer");
  if (!e.puede_deshacer) { deshacer.disabled = true; deshacer.dataset.fijo = "1"; }
  const ultima = e.ronda === e.rondas;
  const tache = manda("✕ Tache", sinEquipo ? "tache bloqueada" : "tache", "tache");
  const sig = manda(ultima ? "Ver ganador" : "Siguiente", fin ? "" : "bloqueada", "siguiente");
  if (fin) { tache.disabled = true; tache.dataset.fijo = "1"; sig.className = "activo"; }
  dentro.append(deshacer, tache, sig);
  barra.append(dentro);
  return [equipos, info, crear("p", "pregunta", p.texto), manda(p.visible ? "Ocultar pregunta en el tablero" : "Mostrar pregunta en el tablero", p.visible ? "" : "activo", "pregunta"), mensaje, ...respuestas, mas, barra];
}

function escenaFinal(e) {
  const [a, b] = e.equipos;
  return [crear("h1", "", a.puntos === b.puntos ? "Empate" : `Ganó ${(a.puntos > b.puntos ? a : b).nombre}`),
    ...e.equipos.map((q) => { const d = crear("div", "info", q.nombre); d.append(crear("b", "", q.puntos)); return d; }),
    manda("Otra partida", "principal", "elegir"), fila(manda("Aplausos", "", "sonido", { tipo: "aplauso" }), manda("Ir al menú", "", "menu")), manda("Deshacer", "", "deshacer")];
}

let pendiente = false;
let ultimoEvento = null;
function pintar(e) {
  const cambioEscena = !estado || estado.fase !== e.fase || estado.ronda !== e.ronda;
  estado = e;
  if (ultimoEvento !== null && e.evento.id !== ultimoEvento && e.evento.tipo === "falta_equipo") {
    avisar("No se te olvide seleccionar equipo");
    if (navigator.vibrate) navigator.vibrate([60, 60, 60]);
  }
  ultimoEvento = e.evento.id;
  // No redibujar mientras alguien escribe el nombre de un equipo.
  if (document.activeElement && document.activeElement.tagName === "INPUT" && !cambioEscena) { pendiente = true; return; }
  pendiente = false;
  $("#app").replaceChildren(...{ menu: escenaMenu, categorias: escenaCategorias, juego: escenaJuego, final: escenaFinal }[e.fase](e));
  if (cambioEscena) scrollTo(0, 0);
}
addEventListener("focusout", () => setTimeout(() => pendiente && pintar(estado), 50));

// ---------- un solo celular a la vez ----------
idControl = localStorage.getItem("control");
if (!/^[0-9a-f]{32}$/.test(idControl || "")) {
  idControl = [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, "0")).join("");
  localStorage.setItem("control", idControl);
}
let cerrar = null;
let latidos = null;

function sinControl(titulo, texto) {
  if (cerrar) cerrar();
  cerrar = null;
  clearInterval(latidos);
  estado = null;
  $("#desconectado").hidden = true;
  $("#app").replaceChildren(crear("h1", "", titulo), crear("p", "", texto), boton("Tomar el control", "principal", tomar));
}

async function latir() {
  if (!cerrar || document.hidden) return;
  try { await pedir("/api/latido", {}); } catch (e) {
    if (!(e instanceof TypeError)) perdido();
  }
}
const perdido = () => sinControl("Este celular ya no tiene el control", "El tablero se está manejando desde otro celular o con el teclado.");

async function tomar() {
  try {
    await pedir("/api/tomar", { nuevo: true });
  } catch (e) {
    return sinControl("No se pudo tomar el control", e instanceof TypeError ? "Revisa que el tablero esté abierto y que uses la misma red Wi-Fi." : `${e.message}.`);
  }
  if (cerrar) cerrar();
  clearInterval(latidos);
  cerrar = conectar((e) => (e.sin_control ? perdido() : pintar(e)), (ok) => ($("#desconectado").hidden = ok));
  latidos = setInterval(latir, 2500);
}
document.addEventListener("visibilitychange", latir);

if (!clave && !["localhost", "127.0.0.1"].includes(location.hostname)) {
  $("#app").append(crear("h1", "", "Escanea el código QR"), crear("p", "", "Abre este control con el QR que aparece en el menú del tablero."));
} else {
  tomar();
}
