// Conexión con el servidor, compartida por el tablero, el control y el editor.
const $ = (s) => document.querySelector(s);

// El enlace trae #clave, #clave/2 (sesión 2) o #ver/2 (solo mirar la sesión 2).
const [enlaceClave, enlaceSala] = location.hash.slice(1).split("/");
const soloMirar = enlaceClave === "ver";
if (enlaceClave && !soloMirar) sessionStorage.setItem("clave", enlaceClave);
const clave = soloMirar ? "" : sessionStorage.getItem("clave") || "";

let numSala = 0;
let idControl = ""; // lo usa el celular
let idPantalla = ""; // lo usa el tablero

const nuevoId = () => [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, "0")).join("");

function crear(etiqueta, clase, texto) {
  const n = document.createElement(etiqueta);
  if (clase) n.className = clase;
  if (texto !== undefined) n.textContent = texto;
  return n;
}

// ---------- estado más reciente ----------
let alRecibir = () => {};
let ultima = {};
function recibir(e) {
  if (e.version !== undefined) {
    if (e.sala !== numSala || (e.arranque === ultima.arranque && e.version <= ultima.version)) return;
    ultima = { arranque: e.arranque, version: e.version };
  }
  alRecibir(e);
}

async function pedir(ruta, datos) {
  // Sin límite de tiempo, una red que se cae a medias dejaría los botones esperando para siempre.
  const corte = new AbortController();
  const reloj = setTimeout(() => corte.abort(), 8000);
  try {
    const r = await fetch(ruta, {
      method: datos ? "POST" : "GET",
      headers: {
        "X-Clave": clave,
        ...(datos && { "Content-Type": "application/json" }),
        ...(numSala && { "X-Sala": String(numSala) }),
        ...(idControl && { "X-Control": idControl }),
        ...(idPantalla && { "X-Tablero": idPantalla }),
      },
      body: datos && JSON.stringify(datos),
      signal: corte.signal,
    });
    const cuerpo = await r.json().catch(() => ({ error: "El servidor no respondió bien" }));
    if (!r.ok) throw Object.assign(new Error(cuerpo.error), { codigo: r.status });
    if (cuerpo.estado) recibir(cuerpo.estado);
    return cuerpo;
  } finally {
    clearTimeout(reloj);
  }
}

let avisoReloj;
function avisar(texto) {
  const a = $("#aviso");
  a.textContent = texto;
  a.classList.add("visible");
  clearTimeout(avisoReloj);
  avisoReloj = setTimeout(() => a.classList.remove("visible"), 2600);
}

function accion(tipo, datos = {}) {
  return pedir("/api/accion", { ...datos, tipo }).catch((e) => avisar(e.codigo ? e.message : "Sin conexión. Intenta otra vez"));
}

// ---------- doble verificación ----------
const saliendo = () => !$("#salida").hidden;
let alConfirmar = () => {};
function confirmar(titulo, texto, si, no, hacer) {
  $("#salida-titulo").textContent = titulo;
  $("#salida-texto").textContent = texto;
  $("#salida-si").textContent = si;
  $("#salida-no").textContent = no;
  alConfirmar = hacer;
  preguntarSalida();
}
const confirmarInicio = () => confirmar("¿Seguro que quieres volver al inicio?", "La partida actual se pierde. Los nombres de los equipos se quedan.",
  "Sí, volver al inicio", "No, seguir jugando", () => accion("menu"));
function preguntarSalida(ver = true) {
  $("#salida").hidden = !ver;
  if (ver) $("#salida-no").focus({ focusVisible: false }); // Enter por accidente no saca de la partida
}
if ($("#salida")) {
  $("#salida-no").onclick = () => preguntarSalida(false);
  $("#salida-si").onclick = () => { preguntarSalida(false); alConfirmar(); };
}

// Las dos mezclas al azar y después cada categoría.
function opcionesDeCategoria(categorias) {
  const suma = (l) => l.reduce((s, c) => s + c.total, 0);
  const mezclas = [{ id: "todos", nombre: "Todos los temas", total: suma(categorias.filter((c) => !c.adultos)) }];
  if (categorias.some((c) => c.adultos)) mezclas.push({ id: "todos-18", nombre: "Todo, con +18", total: suma(categorias) });
  return [...mezclas, ...categorias];
}

// Escucha los cambios de la sesión. Devuelve una función que cierra la conexión.
function conectar(quien, { alLatir = () => {}, alConectar = () => {} } = {}) {
  let fuente, visto;
  const abrir = () => {
    if (fuente) fuente.close();
    visto = Date.now();
    fuente = new EventSource(`/api/eventos?s=${numSala}&k=${encodeURIComponent(clave)}&${quien}`);
    fuente.onmessage = (m) => {
      visto = Date.now();
      alConectar(true);
      const e = JSON.parse(m.data);
      if (e.latido) alLatir(); else recibir(e);
    };
    fuente.onerror = () => alConectar(false);
  };
  // El servidor manda algo cada 5 s. Si se calla, la conexión murió aunque el navegador no lo note.
  const guardia = setInterval(() => {
    const callada = Date.now() - visto;
    if (callada > 14000 || (fuente.readyState === EventSource.CLOSED && callada > 2500)) { alConectar(false); abrir(); }
  }, 2000);
  abrir();
  return () => { clearInterval(guardia); fuente.close(); };
}
