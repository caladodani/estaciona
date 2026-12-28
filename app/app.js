const btn = document.getElementById('btn');
const estado = document.getElementById('estado');
const cartao = document.getElementById('cartao');
const titulo = document.getElementById('titulo');
const detalhe = document.getElementById('detalhe');
const tentar = document.getElementById('tentar');
// escolhas feitas pelo utilizador: um GPS que responda tarde nao as substitui
let escolhas = 0;

if (LINGUA === 'en') {
  tentar.hidden = false;
  document.getElementById('placas').hidden = false;
}

function dizer(msg) { estado.textContent = msg; }

// --- Mapa (Leaflet) — carregar num ponto verifica esse ponto ---
let mapa, marcador, camadaZonas;
const CORES_ZONA = { pago: '#ef4444', residentes: '#f59e0b', outro: '#9aa0a6' };

function iniciarMapa() {
  if (typeof L === 'undefined') {
    // Leaflet nao carregou — avisa em vez de deixar um buraco silencioso
    const div = document.getElementById('mapa');
    div.style.display = 'flex'; div.style.alignItems = 'center'; div.style.justifyContent = 'center';
    div.textContent = T.mapa_falhou;
    return;
  }
  mapa = L.map('mapa', { zoomControl: true }).setView([38.7223, -9.1393], 13); // Lisboa
  // Tiles via proxy nosso (/tiles): ha' redes que bloqueiam o OSM no cliente
  // e o mapa ficava preto; assim o browser so' fala com o nosso dominio.
  L.tileLayer('tiles/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap'
  }).addTo(mapa);
  mapa.on('click', (e) => { escolhas++; escolherPonto(e.latlng.lat, e.latlng.lng); });

  // Camada das zonas desenhadas (poligonos coloridos por categoria)
  camadaZonas = L.geoJSON(null, {
    style: (f) => {
      const c = CORES_ZONA[f.properties && f.properties.categoria] || CORES_ZONA.outro;
      return { color: c, weight: 1, fillColor: c, fillOpacity: 0.25 };
    },
    onEachFeature: (f, layer) => {
      const p = f.properties || {};
      const partes = [];
      if (p.tarifa) partes.push(T.tarifa(p.tarifa));
      if (p.horario) partes.push(p.horario);
      const texto = partes.length
        ? partes.join(' · ') + marcaDados([p.tarifa, p.horario])
        : T['cat_' + p.categoria] || p.categoria || '';
      layer.bindTooltip(esc(texto), { sticky: true });
    }
  }).addTo(mapa);

  // Legenda
  const legenda = L.control({ position: 'bottomright' });
  legenda.onAdd = () => {
    const d = L.DomUtil.create('div', 'legenda-zonas');
    d.innerHTML = '<i class="cor-pago"></i>' + T.legenda_pago + '<br>'
                + '<i class="cor-residentes"></i>' + T.legenda_residentes + '<br>'
                + '<i class="cor-outro"></i>' + T.legenda_outro;
    return d;
  };
  legenda.addTo(mapa);

  // Atualizar as zonas quando o mapa para de se mexer (com debounce)
  let tZonas;
  mapa.on('moveend', () => { clearTimeout(tZonas); tZonas = setTimeout(carregarZonas, 300); });
  carregarZonas();
}

async function carregarZonas() {
  if (!mapa || !camadaZonas) return;
  if (mapa.getZoom() < 14) { camadaZonas.clearLayers(); return; } // longe demais: nao desenha
  const b = mapa.getBounds();
  const bbox = [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()].join(',');
  try {
    const r = await fetch('zonas?bbox=' + bbox + '&z=' + mapa.getZoom());
    if (!r.ok) return;   // erro no servidor: deixa o que estiver desenhado
    const fc = await r.json();
    camadaZonas.clearLayers();
    camadaZonas.addData(fc);
  } catch (e) { /* sem rede / erro: deixa o que estiver */ }
}

function escolherPonto(lat, lon, centrar) {
  if (mapa) {
    if (marcador) marcador.setLatLng([lat, lon]);
    else marcador = L.marker([lat, lon]).addTo(mapa);
    if (centrar) mapa.setView([lat, lon], Math.max(mapa.getZoom(), 16));
  }
  consultar(lat, lon);
}

function mostrar(d) {
  cartao.style.display = 'block';
  cartao.className = d.categoria || 'livre';
  if (d.categoria === 'pago') {
    titulo.textContent = T.pago;
    const partes = [];
    if (d.tarifa) partes.push(T.tarifa(d.tarifa));
    if (d.horario) partes.push(d.horario);
    detalhe.textContent = partes.length
      ? partes.join(' · ') + marcaDados([d.tarifa, d.horario])
      : T.sem_tarifa;
  } else if (d.categoria === 'residentes') {
    titulo.textContent = T.residentes;
    detalhe.textContent = (d.horario || '') + marcaDados([d.horario]);
  } else if (d.categoria === 'nao_mapeado') {
    titulo.textContent = T.nao_mapeado;
    detalhe.textContent = T.nao_mapeado_detalhe(d.concelho);
  } else if (d.categoria === 'outro') {
    titulo.textContent = T.reservado;
    detalhe.textContent = T.reservado_detalhe;
  } else if (LINGUA === 'en' && !d.concelho) {
    // fora de Portugal continental: "Free" seria enganador
    cartao.className = 'nao_mapeado';
    titulo.textContent = T.fora_area;
    detalhe.textContent = T.fora_area_detalhe;
  } else {
    titulo.textContent = T.gratis;
    detalhe.textContent = T.sem_zona(d.concelho);
  }
}

async function consultar(lat, lon) {
  dizer(T.a_verificar);
  try {
    const r = await fetch(`zona?lat=${lat}&lon=${lon}`);
    if (!r.ok) { dizer(T.erro_servidor); return; }
    const d = await r.json();
    dizer('');
    mostrar(d);
    // Concelho novo entrou na fila -> refresca a lista de pedidos em tempo real
    if (d.categoria === 'nao_mapeado') carregarPedidos();
  } catch (e) {
    dizer(T.erro_ligacao);
  }
}

function verMinhaRua() {
  cartao.style.display = 'none';
  if (!navigator.geolocation) {
    dizer(T.sem_gps);
    return;
  }
  dizer(T.a_localizar);
  const antes = escolhas;
  navigator.geolocation.getCurrentPosition(
    (pos) => { if (antes === escolhas) escolherPonto(pos.coords.latitude, pos.coords.longitude, true); },
    (err) => {
      if (antes !== escolhas) return;
      if (err.code === 1) dizer(T.gps_negado);
      else dizer(T.gps_falhou);
    },
    { enableHighAccuracy: true, timeout: 10000 }
  );
}
btn.onclick = verMinhaRua;

tentar.querySelectorAll('button').forEach((b) => {
  b.onclick = () => {
    escolhas++;
    const [lat, lon] = b.dataset.ponto.split(',').map(Number);
    escolherPonto(lat, lon, true);
  };
});

document.getElementById('exemplo').onclick = (e) => {
  e.preventDefault();
  escolhas++;
  escolherPonto(38.7139, -9.1394, true); // Baixa / Rossio
};

// --- Pesquisa de morada: texto -> coordenadas (Nominatim, via /morada) ---
const formMorada = document.getElementById('form-morada');
const inputMorada = document.getElementById('morada');
const listaResultados = document.getElementById('resultados-morada');

function irParaMorada(m) {
  listaResultados.innerHTML = '';
  escolhas++;
  escolherPonto(m.lat, m.lon, true); // reutiliza: centra o mapa + consulta a zona
}

formMorada.onsubmit = async (e) => {
  e.preventDefault();
  const q = inputMorada.value.trim();
  escolhas++;
  listaResultados.innerHTML = '';
  cartao.style.display = 'none';
  if (q.length < 3) { dizer(T.morada_curta); return; }
  dizer(T.a_procurar);
  try {
    const r = await fetch('morada?q=' + encodeURIComponent(q));
    const { resultados } = await r.json();
    if (!resultados || !resultados.length) { dizer(T.sem_resultados); return; }
    dizer('');
    if (resultados.length === 1) { irParaMorada(resultados[0]); return; }
    // varios candidatos: lista clicavel (texto escapado — defesa XSS)
    listaResultados.innerHTML = resultados
      .map((m, i) => '<li data-i="' + i + '">' + esc(m.nome || T.sem_nome) + '</li>')
      .join('');
    listaResultados.querySelectorAll('li').forEach((li) => {
      li.onclick = () => irParaMorada(resultados[+li.dataset.i]);
    });
  } catch (err) {
    dizer(T.erro_morada);
  }
};

iniciarMapa();
verMinhaRua();   // ao entrar, verifica logo a minha rua (= carregar no botao)

// Escapa texto antes de o meter em innerHTML (defesa, mesmo vindo da nossa API)
function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));
}

// Lista de cidades cobertas (vem da API /cidades — atualiza-se sozinha)
(async () => {
  const el = document.getElementById('cidades');
  try {
    const r = await fetch('cidades');
    const { cidades } = await r.json();
    el.innerHTML = cidades && cidades.length
      ? T.cidades_cobertas + cidades.map((c) => '<b>' + esc(c) + '</b>').join(' · ')
      : '';
  } catch (e) { el.textContent = ''; }
})();

// Lista de cidades pedidas mas ainda nao cobertas (vem da API /pedidos).
// Funcao nomeada para podermos refrescar em tempo real apos um 'nao_mapeado'.
async function carregarPedidos() {
  const el = document.getElementById('pedidos');
  try {
    const r = await fetch('pedidos');
    const { pedidos } = await r.json();
    el.innerHTML = pedidos && pedidos.length
      ? T.cidades_pedidas
        + pedidos.map((p) => '<b>' + esc(p.concelho) + '</b> (' + esc(p.count) + ')').join(' · ')
      : T.sem_pedidos;
  } catch (e) { el.textContent = ''; }
}
carregarPedidos();

// PWA (so funciona em localhost ou HTTPS)
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}
