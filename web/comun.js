// Conexión con el servidor, compartida por el tablero y el control.
const clave = location.hash.slice(1) || sessionStorage.getItem("clave") || "";
if (clave) sessionStorage.setItem("clave", clave);

const $ = (s) => document.querySelector(s);

function crear(etiqueta, clase, texto) {
  const n = document.createElement(etiqueta);
  if (clase) n.className = clase;
  if (texto !== undefined) n.textContent = texto;
  return n;
}

async function pedir(ruta, datos) {
  const r = await fetch(ruta, {
    method: datos ? "POST" : "GET",
    headers: datos ? { "Content-Type": "application/json", "X-Clave": clave } : { "X-Clave": clave },
    body: datos && JSON.stringify(datos),
  });
  const cuerpo = await r.json();
  if (!r.ok) throw new Error(cuerpo.error);
  return cuerpo;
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
  return pedir("/api/accion", { ...datos, tipo }).catch((e) =>
    avisar(e instanceof TypeError ? "Sin conexión con el tablero" : e.message));
}

function conectar(tipo, alCambiar, alConectar = () => {}) {
  const fuente = new EventSource(`/api/eventos?tipo=${tipo}&k=${encodeURIComponent(clave)}`);
  fuente.onmessage = (m) => { alConectar(true); alCambiar(JSON.parse(m.data)); };
  fuente.onerror = () => {
    alConectar(false);
    // El navegador reintenta solo, salvo que el servidor haya rechazado la conexión.
    if (fuente.readyState === EventSource.CLOSED) setTimeout(() => conectar(tipo, alCambiar, alConectar), 2500);
  };
}
