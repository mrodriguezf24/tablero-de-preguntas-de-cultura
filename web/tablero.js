let estado = null;
let ultimoEvento = null;

// ---------- papel picado ----------
const colores = ["#ffab0f", "#12a79d", "#fff3dc", "#7a2a9c", "#ff5a36"];
$("#papel").innerHTML = Array.from({ length: 11 }, (_, i) => {
  const flor = [0, 60, 120, 180, 240, 300].map((g) => `<ellipse cx="50" cy="27" rx="5" ry="9" transform="rotate(${g} 50 40)"/>`).join("");
  const rombos = [14, 32, 68, 86].map((x) => `<path d="M${x} 14l5 7-5 7-5-7zM${x} 54l5 7-5 7-5-7z"/>`).join("");
  const orilla = [10, 30, 50, 70, 90].map((x) => `<circle cx="${x}" cy="82" r="3.6"/>`).join("");
  return `<svg viewBox="0 0 100 100" preserveAspectRatio="none"><mask id="m${i}"><path fill="#fff" d="M2 0H98V84q-8 16-16 0q-8 16-16 0q-8 16-16 0q-8 16-16 0q-8 16-16 0q-8 16-16 0z"/><g fill="#000">${flor}<circle cx="50" cy="40" r="3.5"/>${rombos}${orilla}</g></mask><rect width="100" height="100" fill="${colores[i % 5]}" mask="url(#m${i})"/></svg>`;
}).join("");

// ---------- sonido ----------
const audio = new AudioContext();
const volumen = audio.createGain();
volumen.connect(audio.destination);
const pistas = {};
let efectos = [];
let musicaNodo = null;

async function cargarSonidos() {
  const nombres = ["menu", "entrada", "pregunta", "correcto", "revelar", "tache", "robo", "ronda", "gana", "aplauso", "ovacion", "clic"];
  await Promise.all(nombres.map(async (n) => {
    try {
      const r = await fetch(`/sonidos/${n}`);
      if (r.ok) pistas[n] = await audio.decodeAudioData(await r.arrayBuffer());
    } catch (e) { console.warn("No se pudo cargar el sonido", n, e); }
  }));
  ajustarMusica();
}

const MUSICA = ["entrada", "ronda", "gana"]; // lo que también se calla al quitar la música

function tocar(nombre, retraso = 0, cortar = false) {
  if (!pistas[nombre] || audio.state !== "running") return;
  if (cortar) callar();
  if (MUSICA.includes(nombre) && estado && !estado.musica) return;
  const n = audio.createBufferSource();
  n.buffer = pistas[nombre];
  n.connect(volumen);
  n.start(audio.currentTime + retraso);
  if (cortar || retraso) efectos.push(n);
  if (nombre === "clic") return;
  // La música de fondo se calla mientras suene algo y regresa cuando termina lo último.
  sonando.add(n);
  n.onended = () => { sonando.delete(n); ajustarMusica(); };
  ajustarMusica();
}

function callar() {
  efectos.forEach((n) => { sonando.delete(n); n.stop(); });
  efectos = [];
  ajustarMusica();
}

const sonando = new Set();
const FONDO = { menu: 0.5, categorias: 0.5, juego: 0.14, final: 0.14 };

function ajustarMusica() {
  const nivel = estado && estado.musica && audio.state === "running" && pistas.menu ? FONDO[estado.fase] || 0 : 0;
  if (nivel && !musicaNodo) {
    const g = audio.createGain();
    g.gain.value = 0;
    const n = audio.createBufferSource();
    n.buffer = pistas.menu;
    n.loop = true;
    n.connect(g).connect(volumen);
    n.start();
    musicaNodo = { n, g, meta: 0 };
  }
  if (musicaNodo) {
    const meta = sonando.size ? 0 : nivel;
    if (meta !== musicaNodo.meta) {
      musicaNodo.meta = meta;
      musicaNodo.g.gain.setTargetAtTime(meta, audio.currentTime, meta ? 0.35 : 0.06);
    }
    if (!nivel) {
      musicaNodo.n.stop(audio.currentTime + 0.5);
      musicaNodo = null;
    }
  }
  $("#activar-sonido").hidden = audio.state === "running";
}
audio.onstatechange = ajustarMusica;
for (const ev of ["pointerdown", "keydown"]) addEventListener(ev, () => audio.resume());

let relojFalta;
function avisarFaltaEquipo() {
  $("#falta-equipo").hidden = false;
  clearTimeout(relojFalta);
  relojFalta = setTimeout(() => { $("#falta-equipo").hidden = true; }, 3500);
}

function reaccionar(tipo) {
  if (tipo === "falta_equipo") { avisarFaltaEquipo(); return tocar("pregunta"); }
  if (tipo.startsWith("tache")) callar();
  if (tipo === "silencio" || tipo === "menu") return callar();
  if (tipo.startsWith("tache")) {
    const n = Number(tipo.slice(5)) || 1;
    tocar("tache");
    $("#equis").replaceChildren(...Array.from({ length: n }, () => crear("span", "", "X")));
    setTimeout(() => $("#equis").replaceChildren(), 1500);
    if (n === 3) tocar("robo", 1.2);
    if (tipo === "tache_robo") { tocar("ronda", 1.2); tocar("aplauso", 2.4); }
    return;
  }
  if (tipo === "ronda") { callar(); tocar("correcto"); tocar("ronda", 0.7); return tocar("aplauso", 1.9); }
  // Los sonidos largos cortan al anterior, y una pregunta nueva corta los aplausos.
  tocar(tipo, 0, ["entrada", "gana", "aplauso", "pregunta"].includes(tipo));
  if (tipo === "gana") tocar(pistas.ovacion ? "ovacion" : "aplauso", 3);
}

// ---------- pintar ----------
const poner = (s, t) => { $(s).textContent = t; };

function pintar(e) {
  const antes = estado;
  estado = e;
  document.body.classList.toggle("solo-ver", e.celular || !!e.espectador);
  document.body.classList.toggle("espectador", !!e.espectador);
  if (e.celular) { ayuda(false); $("#compartir").hidden = true; }
  if (antes && !e.espectador && antes.celular !== e.celular) {
    avisar(e.celular ? "Celular conectado: ahora él tiene el control" : "Sin celular: sigue con el teclado. H muestra las teclas y el QR");
  }
  // El foco no debe quedarse en un botón de la pantalla anterior.
  if (antes && antes.fase !== e.fase) document.activeElement.blur();
  if (e.fase !== "juego") $("#falta-equipo").hidden = true;
  if (e.fase !== "juego" || e.celular) preguntarSalida(false);
  for (const f of ["menu", "categorias", "juego", "final"]) $("#" + f).hidden = e.fase !== f;
  if (e.evento.id !== ultimoEvento) {
    if (ultimoEvento !== null && e.evento.tipo) reaccionar(e.evento.tipo);
    ultimoEvento = e.evento.id;
  }
  poner("#btn-musica", e.musica ? "Música: sí" : "Música: no");
  $("#musica-juego").classList.toggle("apagada", !e.musica);
  if (antes && antes.musica && !e.musica) callar();
  ajustarMusica();
  document.querySelectorAll(".confeti").forEach((c) => e.fase !== "final" && c.remove());
  if (e.fase === "menu") pintarMenu(e);
  const listaVieja = !antes || antes.fase !== e.fase || antes.celular !== e.celular || JSON.stringify(antes.categorias) !== JSON.stringify(e.categorias);
  if (e.fase === "categorias" && listaVieja) pintarCategorias(e);
  if (e.fase === "juego") pintarJuego(e, antes);
  if (e.fase === "final") pintarFinal(e, antes);
}

function pintarMenu(e) {
  poner("#titulo-qr", `Sesión ${e.sala}: control en tu celular`);
  poner("#aviso-celular", e.espectador ? "La partida está por empezar" : "Inicia la partida desde el celular");
  const q = $("#qr-estado");
  q.textContent = enlaces.length ? (enlaces[red].startsWith("https") ? "Escanéalo con la cámara. Funciona con cualquier internet." : "Escanéalo con la cámara. El celular debe estar en la misma red Wi-Fi.") : "Conecta esta computadora a una red Wi-Fi para usar el celular.";
}

function pintarCategorias(e) {
  $("#lista-categorias").replaceChildren(...opcionesDeCategoria(e.categorias).map((c) => {
    const mezcla = c.id.startsWith("todos");
    const b = crear("button", c.id === "todos" ? "todos" : mezcla ? "todos adultos" : "");
    b.append(crear("b", "", c.nombre), crear("span", "", mezcla ? `${c.total} preguntas revueltas al azar` : `${c.total} preguntas`));
    b.onclick = () => accion("iniciar", { categoria: c.id, rondas: Number($("#rondas").value) });
    return b;
  }));
  if (!document.body.classList.contains("solo-ver")) $("#lista-categorias button").focus();
}

function contar(nodo, hasta) {
  const desde = Number(nodo.dataset.v || 0);
  nodo.dataset.v = hasta;
  if (desde === hasta || hasta < desde) { nodo.textContent = hasta; return; }
  const inicio = performance.now();
  const paso = (t) => {
    if (Number(nodo.dataset.v) !== hasta) return;
    const a = Math.min(1, (t - inicio) / 700);
    nodo.textContent = Math.round(desde + (hasta - desde) * a);
    if (a < 1) requestAnimationFrame(paso);
  };
  requestAnimationFrame(paso);
}

let idTablero = "";
function pintarJuego(e) {
  const p = e.pregunta;
  const sinEquipo = p.turno === null && p.ganador === null && !p.duelo;
  $("#juego").classList.toggle("sin-equipo", sinEquipo);
  $("#juego").classList.toggle("en-duelo", !!p.duelo);
  $("#juego").classList.toggle("ronda-abierta", p.ganador === null);
  if (!sinEquipo) $("#falta-equipo").hidden = true;
  document.querySelectorAll(".equipo").forEach((b, i) => {
    b.classList.toggle("turno", p.turno === i && p.ganador === null);
    b.querySelector(".nombre").textContent = e.equipos[i].nombre;
    contar(b.querySelector(".puntos"), e.equipos[i].puntos);
  });
  poner("#ronda", `Ronda ${e.ronda} de ${e.rondas}`);
  poner("#mult", { 1: "Sencilla", 2: "Doble ×2", 3: "Triple ×3" }[p.mult]);
  contar($("#pozo"), p.pozo);
  $("#pregunta").className = p.visible ? "" : "oculta";
  poner("#pregunta", p.visible ? p.texto : document.body.classList.contains("solo-ver") ? p.tema : `${p.tema}. Toca aquí para mostrar la pregunta`);

  if (p.id !== idTablero || !$("#tablero").children.length) {
    idTablero = p.id;
    const n = p.respuestas.length;
    $("#tablero").style.setProperty("--filas", n > 5 ? Math.ceil(n / 2) : n);
    $("#tablero").replaceChildren(...p.respuestas.map((_, i) => {
      const b = crear("button", "ficha"), giro = crear("div"), frente = crear("div", "cara frente"), reverso = crear("div", "cara reverso");
      frente.append(crear("i", "", i + 1));
      reverso.append(crear("b"), crear("em"));
      giro.append(frente, reverso);
      b.append(giro);
      b.onclick = () => accion("abrir", { i });
      return b;
    }));
  }
  [...$("#tablero").children].forEach((b, i) => {
    const r = p.respuestas[i];
    // La respuesta solo entra a la página cuando se destapa.
    if (r.abierta) { b.querySelector("b").textContent = r.texto; b.querySelector("em").textContent = r.puntos; }
    b.classList.toggle("abierta", r.abierta);
    b.setAttribute("aria-label", r.abierta ? `${r.texto}, ${r.puntos} puntos` : `Destapar respuesta ${i + 1}`);
  });

  $("#taches").replaceChildren(...[1, 2, 3].map((n) => crear("i", p.taches >= n ? "on" : "", "X")));
  const nombre = (i) => e.equipos[i].nombre;
  poner("#mensaje", p.ganador !== null ? `${p.pozo * p.mult} puntos para ${nombre(p.ganador)}`
    : p.robo ? `${nombre(p.turno)} puede robar los puntos`
    : p.duelo === "primera" ? "Duelo inicial"
    : p.duelo ? "Le toca al otro equipo"
    : p.turno === null ? "¿Qué equipo inicia la ronda?" : `Juega ${nombre(p.turno)}`);
}

function pintarFinal(e, antes) {
  const [a, b] = e.equipos;
  const empate = a.puntos === b.puntos;
  poner("#final-titulo", empate ? "Tenemos un" : "Y el ganador es");
  poner("#ganador", empate ? "Empate" : (a.puntos > b.puntos ? a : b).nombre);
  $("#final-puntos").replaceChildren(...e.equipos.map((q) => {
    const d = crear("div", "", q.nombre);
    d.append(crear("strong", "", q.puntos));
    return d;
  }));
  if (!document.querySelector(".confeti")) {
    for (let i = 0; i < 60; i++) {
      const c = crear("i", "confeti");
      c.style.cssText = `left:${Math.random() * 100}vw;background:${colores[i % 5]};animation-duration:${3 + Math.random() * 4}s;animation-delay:-${Math.random() * 6}s;--x:${Math.random() * 20 - 10}vw;--r:${Math.random() * 1400 - 700}deg`;
      $("#final").prepend(c);
    }
  }
}

// ---------- QR ----------
let enlaces = [];
let red = 0;
function pintarQR() {
  if (!enlaces.length) return;
  const qr = qrcode(0, "M");
  qr.addData(enlaces[red]);
  qr.make();
  $("#qr").innerHTML = $("#qr-ayuda").innerHTML = qr.createSvgTag({ scalable: true, margin: 3 });
  $("#qr").title = new URL(enlaces[red]).host;
  $("#otra-red").hidden = enlaces.length < 2;
}
$("#otra-red").onclick = () => { red = (red + 1) % enlaces.length; pintarQR(); avisar(`Red ${red + 1} de ${enlaces.length}: ${new URL(enlaces[red]).hostname}`); };

// ---------- controles en pantalla y teclado (solo sin celular) ----------
const conCelular = () => estado && estado.celular;
const pantallaCompleta = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
const ayuda = (ver = $("#ayuda").hidden) => { $("#ayuda").hidden = !ver; };

$("#empezar").onclick = () => accion("elegir");
$("#pregunta").onclick = () => accion("pregunta");
$("#pantalla").onclick = pantallaCompleta;
$("#ver-ayuda").onclick = () => ayuda(true);
$("#volver-inicio").onclick = confirmarInicio;
$("#ayuda").onclick = () => ayuda(false);
document.querySelectorAll("[data-accion]").forEach((b) => (b.onclick = () => accion(b.dataset.accion)));
document.querySelectorAll(".equipo").forEach((b) => (b.onclick = () => accion("turno", { equipo: Number(b.dataset.equipo) })));

function moverCategoria(tecla) {
  const botones = [...$("#lista-categorias").children];
  const actual = botones.indexOf(document.activeElement);
  if (actual < 0) return botones[0].focus();
  if (tecla === "arrowleft" || tecla === "arrowright") {
    return botones[(actual + (tecla === "arrowright" ? 1 : -1) + botones.length) % botones.length].focus();
  }
  // Arriba y abajo: el botón más cercano de la fila vecina, porque los hay de distinto ancho.
  const c = botones[actual].getBoundingClientRect(), signo = tecla === "arrowdown" ? 1 : -1;
  const vecinos = botones.map((b) => ({ b, r: b.getBoundingClientRect() })).filter(({ r }) => (r.top - c.top) * signo > 5);
  vecinos.sort((x, y) => Math.abs(x.r.top - c.top) - Math.abs(y.r.top - c.top) || Math.abs(x.r.left - c.left) - Math.abs(y.r.left - c.left));
  if (vecinos.length) vecinos[0].b.focus();
}

const teclas = {
  menu: { enter: () => accion("elegir"), s: () => salirDeSesion() },
  categorias: {
    escape: () => accion("menu"),
    r: () => { const s = $("#rondas"); s.selectedIndex = (s.selectedIndex + 1) % s.options.length; avisar(`${s.value} rondas`); },
  },
  juego: {
    escape: () => confirmarInicio(),
    x: () => accion("tache"), z: () => accion("deshacer"), n: () => accion("siguiente"), d: () => accion("saltar"), p: () => accion("pregunta"), a: () => accion("sonido", { sonido: "aplauso" }),
    arrowleft: () => accion("turno", { equipo: 0 }), arrowright: () => accion("turno", { equipo: 1 }),
  },
  final: { a: () => accion("sonido", { sonido: "aplauso" }), enter: () => accion("elegir"), escape: () => accion("menu"), z: () => accion("deshacer") },
};

addEventListener("keydown", (ev) => {
  if (ev.repeat || ev.ctrlKey || ev.altKey || ev.metaKey) return;
  const t = ev.key.toLowerCase();
  if (saliendo()) {
    if (t === "escape" || t === "n") preguntarSalida(false);
    else if (t === "s") $("#salida-si").click();
    else if (t.startsWith("arrow")) (document.activeElement === $("#salida-no") ? $("#salida-si") : $("#salida-no")).focus();
    return;
  }
  if (!estado) {
    const b = $("#sesiones").hidden ? null : $(`#lista-sesiones [data-sala="${t}"]`);
    return b && !b.disabled ? b.click() : t === "f" && pantallaCompleta();
  }
  if (t === "f") return pantallaCompleta();
  if (estado.espectador) return t === "escape" && salirDeSesion();
  if (conCelular()) {
    if (t === "c") pedir("/api/soltar", {}).then(() => avisar("Ahora controlas con el teclado"));
    else if (t.length === 1 || t === "enter" || t.startsWith("arrow")) avisar("El celular tiene el control. Tecla C para usar el teclado");
    return;
  }
  if (!$("#compartir").hidden) { if (t === "escape") $("#compartir").hidden = true; return; }
  if (t === "h") return ayuda();
  if (!$("#ayuda").hidden) return t === "escape" && ayuda(false);
  if (t === "m") return accion("musica");
  const foco = document.activeElement;
  if (estado.fase === "categorias" && t.startsWith("arrow") && foco !== $("#rondas")) { ev.preventDefault(); return moverCategoria(t); }
  if (estado.fase === "juego" && /^[1-8]$/.test(t)) return estado.pregunta.respuestas[t - 1] && accion("abrir", { i: t - 1 });
  // Enter sobre un botón o enlace enfocado ya hace lo suyo.
  if (t === "enter" && /^(BUTTON|A|SELECT)$/.test(foco.tagName)) return;
  const f = teclas[estado.fase][t];
  if (f) f();
});

// ---------- compartir ----------
let compartidos = {};
let relojEnlaces;
function cargarEnlaces(callado) {
  const de = numSala;
  pedir("/api/enlaces").then((l) => {
    if (de !== numSala) return;
    const cambio = l.control[0] !== enlaces[0];
    enlaces = l.control;
    compartidos = l;
    if (!callado || cambio) { red = 0; pintarQR(); }
    $("#ver-compartir").hidden = !l.ver;
    clearTimeout(relojEnlaces);
    if (!l.ver) relojEnlaces = setTimeout(() => idPantalla && numSala && cargarEnlaces(true), 5000);
    if (estado && estado.fase === "menu") pintarMenu(estado);
  }).catch(() => {});
}
const copiar = (texto) => navigator.clipboard.writeText(texto).then(() => avisar("Enlace copiado"), () => avisar("No se pudo copiar. Está en la ventana negra del servidor"));
$("#ver-compartir").onclick = () => { $("#compartir").hidden = false; };
$("#cerrar-compartir").onclick = () => { $("#compartir").hidden = true; };
$("#copiar-ver").onclick = () => copiar(compartidos.ver);
$("#copiar-anfitrion").onclick = () => copiar(compartidos.anfitrion);

// ---------- sesiones ----------
idPantalla = sessionStorage.getItem("pantalla") || nuevoId();
sessionStorage.setItem("pantalla", idPantalla);
let cerrar = null;
let relojSesiones;

function mostrarSesiones() {
  if (cerrar) cerrar();
  cerrar = null;
  alRecibir = () => {};
  numSala = 0;
  estado = ultimoEvento = null;
  enlaces = [];
  sessionStorage.removeItem("sala");
  callar();
  ajustarMusica();
  ayuda(false);
  $("#compartir").hidden = $("#falta-equipo").hidden = true;
  document.body.classList.remove("solo-ver", "espectador");
  document.querySelectorAll(".escena").forEach((m) => { m.hidden = m.id !== "sesiones"; });
  listarSesiones();
}

let abiertas = [];
function cerrarSesiones(cuales, titulo) {
  confirmar(titulo, "Quien esté jugando ahí sale de la sesión y su partida se pierde.", "Sí, cerrar", "No, dejarla así", async () => {
    try {
      await pedir("/api/cerrar", { salas: cuales });
      avisar(cuales.length > 1 ? "Sesiones cerradas" : "Sesión cerrada");
    } catch (e) { avisar(e.codigo ? e.message : "Sin conexión con el servidor"); }
    listarSesiones();
  });
}
$("#cerrar-todas").onclick = () => cerrarSesiones(abiertas, "¿Cerrar todas las sesiones?");

async function listarSesiones() {
  clearTimeout(relojSesiones);
  if ($("#sesiones").hidden) return;
  try {
    const { salas, anfitrion } = await pedir("/api/salas");
    const texto = JSON.stringify([salas, anfitrion]);
    abiertas = salas.filter((s) => s.ocupada || s.jugando).map((s) => s.n);
    $("#cerrar-todas").hidden = !anfitrion || !abiertas.length;
    if (!$("#sesiones").hidden && $("#lista-sesiones").dataset.v !== texto) {
      $("#lista-sesiones").dataset.v = texto;
      $("#lista-sesiones").replaceChildren(...salas.map((s) => tarjetaDeSesion(s, anfitrion)));
    }
  } catch (e) { avisar("Sin conexión con el servidor"); }
  relojSesiones = setTimeout(listarSesiones, 2000);
}

function tarjetaDeSesion(s, anfitrion) {
  const d = crear("div", s.ocupada ? "sesion ocupada" : "sesion");
  const ronda = s.jugando ? `ronda ${s.ronda} de ${s.rondas}` : "";
  const b = crear("button", "");
  b.dataset.sala = s.n;
  b.append(crear("b", "", `Sesión ${s.n}`), crear("span", "",
    s.ocupada ? `Ocupada${ronda && `, ${ronda}`}` : !anfitrion ? "Sin partida" : ronda ? `Partida a medias, ${ronda}` : "Libre"));
  b.disabled = s.ocupada || !anfitrion;
  b.onclick = () => entrar(s.n);
  d.append(b);
  const pie = crear("div", "pie");
  if (s.ocupada) {
    const v = crear("button", "mirar", "Solo ver");
    v.onclick = () => mirar(s.n);
    pie.append(v);
  }
  if (anfitrion && (s.ocupada || s.jugando)) {
    const c = crear("button", "mirar", "Cerrar");
    c.setAttribute("aria-label", `Cerrar la sesión ${s.n}`);
    c.onclick = () => cerrarSesiones([s.n], `¿Cerrar la sesión ${s.n}?`);
    pie.append(c);
  }
  if (pie.children.length) d.append(pie);
  return d;
}

function abrirSesion(n) {
  numSala = n;
  ultima = {};
  $("#sesiones").hidden = true;
  $("#lista-sesiones").dataset.v = "";
}

async function entrar(n, volver = false) {
  abrirSesion(n);
  alRecibir = (e) => {
    if (!e.sin_sala) return pintar(e);
    mostrarSesiones();
    preguntarSalida(false);
    avisar("Esta sesión se cerró. Elige una para jugar");
  };
  try {
    await pedir("/api/entrar", { volver });
  } catch (e) {
    mostrarSesiones();
    return avisar(e.codigo ? e.message : "Sin conexión con el servidor");
  }
  sessionStorage.setItem("sala", n);
  cargarEnlaces();
  cerrar = conectar(`tablero=${idPantalla}`, {
    alLatir: () => pedir("/api/presente", {}).catch((e) => e.codigo === 409 && alRecibir({ sin_sala: true })),
    alConectar: (ok) => ok || avisar("Se perdió la conexión con el servidor"),
  });
}

function mirar(n) {
  abrirSesion(n);
  alRecibir = pintar;
  cerrar = conectar("ver=1", { alConectar: (ok) => ok || avisar("Se perdió la conexión con el servidor") });
}

async function salirDeSesion() {
  const espectador = estado.espectador;
  alRecibir = () => {};
  if (cerrar) cerrar();
  if (!espectador) await pedir("/api/salir", {}).catch(() => {});
  mostrarSesiones();
}
$("#cambiar-sesion").onclick = $("#otra-sesion").onclick = salirDeSesion;

// Al cerrar la pestaña, la sesión queda libre en unos segundos.
addEventListener("pagehide", () => {
  if (!numSala || !cerrar || (estado && estado.espectador)) return;
  fetch("/api/irse", { method: "POST", keepalive: true, body: "{}", headers: { "Content-Type": "application/json", "X-Clave": clave, "X-Sala": String(numSala), "X-Tablero": idPantalla } }).catch(() => {});
});
addEventListener("pageshow", (ev) => ev.persisted && location.reload());

// La clave no debe quedar a la vista en la barra de direcciones si se proyecta el tablero.
if (location.hash) history.replaceState(null, "", location.pathname);
cargarSonidos();
const salaPrevia = Number(enlaceSala || sessionStorage.getItem("sala"));
if (soloMirar && salaPrevia) mirar(salaPrevia);
else if (salaPrevia) entrar(salaPrevia, !enlaceSala); // al recargar solo se vuelve si la sesión sigue siendo de esta pestaña
else mostrarSesiones();
