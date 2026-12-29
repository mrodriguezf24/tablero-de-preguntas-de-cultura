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

let idControl = ""; // solo lo usa el celular

async function pedir(ruta, datos) {
  const r = await fetch(ruta, {
    method: datos ? "POST" : "GET",
    headers: {
      "X-Clave": clave,
      ...(datos && { "Content-Type": "application/json" }),
      ...(idControl && { "X-Control": idControl }),
    },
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

// Las dos mezclas al azar y después cada categoría.
function opcionesDeCategoria(categorias) {
  const suma = (l) => l.reduce((s, c) => s + c.total, 0);
  const mezclas = [{ id: "todos", nombre: "Todos los temas", total: suma(categorias.filter((c) => !c.adultos)) }];
  if (categorias.some((c) => c.adultos)) mezclas.push({ id: "todos-18", nombre: "Todo, con +18", total: suma(categorias) });
  return [...mezclas, ...categorias];
}

// Devuelve una función que cierra la conexión.
function conectar(alCambiar, alConectar = () => {}) {
  const quien = idControl ? `&control=${idControl}` : "";
  let fuente, reloj, cerrada = false;
  const abrir = () => {
    fuente = new EventSource(`/api/eventos?k=${encodeURIComponent(clave)}${quien}`);
    fuente.onmessage = (m) => { alConectar(true); alCambiar(JSON.parse(m.data)); };
    fuente.onerror = () => {
      alConectar(false);
      // El navegador reintenta solo, salvo que el servidor haya rechazado la conexión.
      if (fuente.readyState === EventSource.CLOSED && !cerrada) reloj = setTimeout(abrir, 2500);
    };
  };
  abrir();
  return () => { cerrada = true; clearTimeout(reloj); fuente.close(); };
}
