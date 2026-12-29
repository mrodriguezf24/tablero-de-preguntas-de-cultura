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
let efecto = null;
let musicaNodo = null;

async function cargarSonidos() {
  const nombres = ["menu", "entrada", "pregunta", "correcto", "revelar", "tache", "robo", "ronda", "gana", "aplauso", "clic"];
  await Promise.all(nombres.map(async (n) => {
    try {
      const r = await fetch(`/sonidos/${n}`);
      if (r.ok) pistas[n] = await audio.decodeAudioData(await r.arrayBuffer());
    } catch (e) { console.warn("No se pudo cargar el sonido", n, e); }
  }));
  ajustarMusica();
}

function tocar(nombre, retraso = 0, cortar = false) {
  if (!pistas[nombre] || audio.state !== "running") return;
  if (cortar) callar();
  const n = audio.createBufferSource();
  n.buffer = pistas[nombre];
  n.connect(volumen);
  n.start(audio.currentTime + retraso);
  if (cortar || retraso) efecto = n;
}

function callar() {
  if (efecto) { efecto.stop(); efecto = null; }
}

function ajustarMusica() {
  const debe = estado && estado.musica && ["menu", "categorias"].includes(estado.fase) && audio.state === "running" && pistas.menu;
  if (debe && !musicaNodo) {
    const g = audio.createGain();
    g.gain.value = 0.55;
    const n = audio.createBufferSource();
    n.buffer = pistas.menu;
    n.loop = true;
    n.connect(g).connect(volumen);
    n.start();
    musicaNodo = { n, g };
  } else if (!debe && musicaNodo) {
    musicaNodo.g.gain.setTargetAtTime(0, audio.currentTime, 0.15);
    musicaNodo.n.stop(audio.currentTime + 0.8);
    musicaNodo = null;
  }
  $("#activar-sonido").hidden = audio.state === "running";
}
audio.onstatechange = ajustarMusica;
for (const ev of ["pointerdown", "keydown"]) addEventListener(ev, () => audio.resume());

function reaccionar(tipo) {
  if (tipo === "silencio" || tipo === "menu") return callar();
  if (tipo.startsWith("tache")) {
    const n = Number(tipo.slice(5)) || 1;
    tocar("tache");
    $("#equis").replaceChildren(...Array.from({ length: n }, () => crear("span", "", "X")));
    setTimeout(() => $("#equis").replaceChildren(), 1500);
    if (n === 3) tocar("robo", 1.2);
    if (tipo === "tache_robo") tocar("ronda", 1.2);
    return;
  }
  if (tipo === "ronda") { callar(); tocar("correcto"); return tocar("ronda", 0.7); }
  tocar(tipo, 0, ["entrada", "gana", "aplauso"].includes(tipo));
}

// ---------- pintar ----------
const poner = (s, t) => { $(s).textContent = t; };

function pintar(e) {
  const antes = estado;
  estado = e;
  for (const f of ["menu", "categorias", "juego", "final"]) $("#" + f).hidden = e.fase !== f;
  if (e.evento.id !== ultimoEvento) {
    if (ultimoEvento !== null && e.evento.tipo) reaccionar(e.evento.tipo);
    ultimoEvento = e.evento.id;
  }
  ajustarMusica();
  document.querySelectorAll(".confeti").forEach((c) => e.fase !== "final" && c.remove());
  if (e.fase === "menu") pintarMenu(e);
  if (e.fase === "categorias") pintarCategorias(e);
  if (e.fase === "juego") pintarJuego(e, antes);
  if (e.fase === "final") pintarFinal(e, antes);
}

function pintarMenu(e) {
  poner("#btn-musica", e.musica ? "Música: sí" : "Música: no");
  const q = $("#qr-estado");
  q.classList.toggle("listo", e.controles > 0);
  q.textContent = e.controles ? (e.controles === 1 ? "Celular conectado" : `${e.controles} celulares conectados`)
    : enlaces.length ? "Escanéalo con la cámara. El celular debe estar en la misma red Wi-Fi." : "Conecta esta computadora a una red Wi-Fi para usar el celular.";
}

function pintarCategorias(e) {
  const total = e.categorias.reduce((s, c) => s + (c.adultos ? 0 : c.total), 0);
  const todas = [{ id: "todos", nombre: "Todos los temas", total }, ...e.categorias];
  $("#lista-categorias").replaceChildren(...todas.map((c) => {
    const b = crear("button", c.id === "todos" ? "todos" : "");
    b.append(crear("b", "", c.nombre), crear("span", "", c.id === "todos" ? `${c.total} preguntas revueltas al azar` : `${c.total} preguntas${c.adultos ? ", aparte" : ""}`));
    b.onclick = () => accion("iniciar", { categoria: c.id, rondas: Number($("#rondas").value) });
    return b;
  }));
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
  document.querySelectorAll(".equipo").forEach((b, i) => {
    b.classList.toggle("turno", p.turno === i && p.ganador === null);
    b.querySelector(".nombre").textContent = e.equipos[i].nombre;
    contar(b.querySelector(".puntos"), e.equipos[i].puntos);
  });
  poner("#ronda", `Ronda ${e.ronda} de ${e.rondas}`);
  poner("#mult", { 1: "Sencilla", 2: "Doble ×2", 3: "Triple ×3" }[p.mult]);
  contar($("#pozo"), p.pozo);
  $("#pregunta").className = p.visible ? "" : "oculta";
  poner("#pregunta", p.visible ? p.texto : `${p.tema}. Toca aquí para mostrar la pregunta`);

  const id = `${e.ronda}|${p.texto}`;
  if (id !== idTablero || !$("#tablero").children.length) {
    idTablero = id;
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
    : p.turno === null ? "¿Quién responde primero?" : `Juega ${nombre(p.turno)}`);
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
  $("#qr").innerHTML = qr.createSvgTag({ scalable: true, margin: 3 });
  $("#qr").title = new URL(enlaces[red]).host;
  $("#otra-red").hidden = enlaces.length < 2;
}
$("#otra-red").onclick = () => { red = (red + 1) % enlaces.length; pintarQR(); avisar(`Red ${red + 1} de ${enlaces.length}: ${new URL(enlaces[red]).hostname}`); };

// ---------- controles en pantalla y teclado ----------
$("#empezar").onclick = () => accion("elegir");
$("#pregunta").onclick = () => accion("pregunta");
$("#pantalla").onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
document.querySelectorAll("[data-accion]").forEach((b) => (b.onclick = () => accion(b.dataset.accion)));
document.querySelectorAll(".equipo").forEach((b) => (b.onclick = () => accion("turno", { equipo: Number(b.dataset.equipo) })));
addEventListener("keydown", (ev) => {
  if (ev.repeat || ev.ctrlKey || ev.altKey || ev.metaKey || !estado || estado.fase !== "juego") return;
  const t = ev.key.toLowerCase();
  if (/^[1-8]$/.test(t) && estado.pregunta.respuestas[t - 1]) accion("abrir", { i: t - 1 });
  else if (t === "x") accion("tache");
  else if (t === "z") accion("deshacer");
  else if (t === "n") accion("siguiente");
  else if (t === "p") accion("pregunta");
  else if (t === "arrowleft") accion("turno", { equipo: 0 });
  else if (t === "arrowright") accion("turno", { equipo: 1 });
});

pedir("/api/enlaces").then((l) => { enlaces = l; pintarQR(); if (estado && estado.fase === "menu") pintarMenu(estado); }).catch(() => {});
cargarSonidos();
conectar("tablero", pintar, (ok) => ok || avisar("Se perdió la conexión con el servidor"));
